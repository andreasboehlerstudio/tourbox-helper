"""Close the verified Windows Console instance through Windows Restart Manager."""
from __future__ import annotations

import ctypes as C
import os
from ctypes import wintypes as W
from pathlib import Path


class Process(C.Structure):
    _fields_ = [("pid", W.DWORD), ("created", W.FILETIME)]


class ProcessInfo(C.Structure):
    _fields_ = [("process", Process), ("name", W.WCHAR * 256), ("service", W.WCHAR * 64),
                ("application_type", C.c_int), ("status", W.DWORD), ("session", W.DWORD),
                ("restartable", W.BOOL)]


class WindowsConsole:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.kernel = C.WinDLL("kernel32", use_last_error=True)
        self.manager = C.WinDLL("rstrtmgr")
        self.enum = self.kernel.K32EnumProcesses
        self.enum.argtypes = [C.POINTER(W.DWORD), W.DWORD, C.POINTER(W.DWORD)]
        self.enum.restype = W.BOOL
        self.kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        self.kernel.OpenProcess.restype = W.HANDLE
        self.kernel.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)]
        self.kernel.GetProcessTimes.argtypes = [W.HANDLE] + [C.POINTER(W.FILETIME)] * 4
        self.kernel.CloseHandle.argtypes = [W.HANDLE]
        self.manager.RmStartSession.argtypes = [C.POINTER(W.DWORD), W.DWORD, W.LPWSTR]
        self.manager.RmRegisterResources.argtypes = [W.DWORD, W.UINT, C.c_void_p, W.UINT,
                                                    C.POINTER(Process), W.UINT, C.c_void_p]
        self.manager.RmGetList.argtypes = [W.DWORD, C.POINTER(W.UINT), C.POINTER(W.UINT),
                                          C.POINTER(ProcessInfo), C.POINTER(W.DWORD)]
        self.manager.RmShutdown.argtypes = [W.DWORD, W.ULONG, C.c_void_p]
        self.manager.RmEndSession.argtypes = [W.DWORD]

    def processes(self):
        size = 1024
        used = W.DWORD()
        while True:
            pids = (W.DWORD * size)()
            if not self.enum(pids, C.sizeof(pids), C.byref(used)):
                raise C.WinError(C.get_last_error())
            if used.value < C.sizeof(pids):
                break
            size *= 2
        expected = os.path.normcase(str(self.path))
        matches = []
        for pid in pids[:used.value // C.sizeof(W.DWORD)]:
            handle = self.kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not handle:
                continue
            try:
                buffer = C.create_unicode_buffer(32768)
                length = W.DWORD(len(buffer))
                if not self.kernel.QueryFullProcessImageNameW(handle, 0, buffer, C.byref(length)):
                    continue
                if os.path.normcase(buffer.value) != expected:
                    continue
                created, exited, kernel, user = (W.FILETIME() for _ in range(4))
                if self.kernel.GetProcessTimes(handle, C.byref(created), C.byref(exited), C.byref(kernel), C.byref(user)):
                    matches.append(Process(pid, created))
            finally:
                self.kernel.CloseHandle(handle)
        return matches

    def running(self):
        return bool(self.processes())

    def start(self):
        os.startfile(str(self.path))

    def stop(self):
        processes = self.processes()
        if not processes:
            return
        session = W.DWORD()
        session_key = C.create_unicode_buffer(33)
        self.check(self.manager.RmStartSession(C.byref(session), 0, session_key))
        try:
            requested = (Process * len(processes))(*processes)
            self.check(self.manager.RmRegisterResources(session, 0, None, len(processes), requested, 0, None))
            expected = {process.pid for process in processes}
            needed, count, reason = W.UINT(), W.UINT(), W.DWORD()
            result = self.manager.RmGetList(session, C.byref(needed), C.byref(count), None, C.byref(reason))
            if result == 234:  # ERROR_MORE_DATA
                count.value = needed.value
                listed = (ProcessInfo * count.value)()
                self.check(self.manager.RmGetList(session, C.byref(needed), C.byref(count), listed, C.byref(reason)))
                if any(info.process.pid not in expected for info in listed[:count.value]):
                    raise ValueError("Windows meldet weitere von der TourBox abhängige Programme.")
            else:
                self.check(result)
            self.check(self.manager.RmShutdown(session, 0, None))
        finally:
            self.manager.RmEndSession(session)

    @staticmethod
    def check(code):
        if code:
            raise OSError(f"Windows konnte TourBox Console nicht regulär schließen (Fehler {code}).")
