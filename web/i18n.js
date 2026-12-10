'use strict';

const languages = { de: 'Deutsch', en: 'English', fr: 'Français', es: 'Español', it: 'Italiano', pt: 'Português' };
const translatedLanguages = ['en', 'fr', 'es', 'it', 'pt'];
const messages = new Map(`
Ansicht|View|Vue|Vista|Vista|Vista
Programme|Apps|Applications|Aplicaciones|Applicazioni|Aplicativos
Starter-Kit|Starter kit|Kit de démarrage|Kit inicial|Kit iniziale|Kit inicial
Quellen|Sources|Sources|Fuentes|Fonti|Fontes
Einstellungen|Settings|Réglages|Ajustes|Impostazioni|Configurações
Programm oder Preset suchen|Search apps or presets|Rechercher une application ou un profil|Buscar apps o preajustes|Cerca app o preset|Buscar apps ou predefinições
Tastaturlayout wird gelesen|Detecting keyboard layout|Détection de la disposition du clavier|Detectando la distribución del teclado|Rilevamento del layout della tastiera|Detectando o layout do teclado
Updates prüfen|Check for updates|Rechercher des mises à jour|Buscar actualizaciones|Cerca aggiornamenti|Buscar atualizações
Updates werden geprüft …|Checking for updates…|Recherche de mises à jour…|Buscando actualizaciones…|Ricerca aggiornamenti…|Buscando atualizações…
Darstellung wechseln|Switch appearance|Changer l’apparence|Cambiar apariencia|Cambia aspetto|Mudar aparência
Helle Darstellung|Light appearance|Mode clair|Modo claro|Tema chiaro|Modo claro
Dunkle Darstellung|Dark appearance|Mode sombre|Modo oscuro|Tema scuro|Modo escuro
Preset-Bibliothek wird geöffnet …|Opening preset library…|Ouverture de la bibliothèque de profils…|Abriendo la biblioteca de preajustes…|Apertura della libreria dei preset…|Abrindo a biblioteca de predefinições…
Preset bearbeiten|Edit preset|Modifier le profil|Editar preajuste|Modifica preset|Editar predefinição
Die lokale App ist nicht erreichbar.|The local app is unavailable.|L’application locale est indisponible.|La aplicación local no está disponible.|L’app locale non è disponibile.|O aplicativo local está indisponível.
Aktion fehlgeschlagen.|The action failed.|L’action a échoué.|La acción falló.|Operazione non riuscita.|A ação falhou.
Deutsch · QWERTZ|German · QWERTZ|Allemand · QWERTZ|Alemán · QWERTZ|Tedesco · QWERTZ|Alemão · QWERTZ
Französisch · AZERTY|French · AZERTY|Français · AZERTY|Francés · AZERTY|Francese · AZERTY|Francês · AZERTY
Japanisch · JIS|Japanese · JIS|Japonais · JIS|Japonés · JIS|Giapponese · JIS|Japonês · JIS
Unbekannt|Unknown|Inconnu|Desconocido|Sconosciuto|Desconhecido
Eigene Datei|Local file|Fichier local|Archivo local|File locale|Arquivo local
Lokale Datei|Local file|Fichier local|Archivo local|File locale|Arquivo local
TourBox-Galerie|TourBox Gallery|Galerie TourBox|Galería de TourBox|Galleria TourBox|Galeria do TourBox
manuell|manual|manuel|manual|manuale|manual
Installiert|Installed|Installés|Instalados|Installati|Instalados
Programme ohne Presets anzeigen|Show apps with no presets|Afficher les applications sans profil|Mostrar apps sin preajustes|Mostra le app senza preset|Mostrar apps sem predefinições
Weniger anzeigen|Show less|Afficher moins|Mostrar menos|Mostra meno|Mostrar menos
Installiert und aktiv|Installed and active|Installé et actif|Instalado y activo|Installato e attivo|Instalado e ativo
Wird installiert …|Installing…|Installation…|Instalando…|Installazione…|Instalando…
Aktivieren|Activate|Activer|Activar|Attiva|Ativar
Installieren|Install|Installer|Instalar|Installa|Instalar
Anpassen & installieren|Adapt & install|Adapter et installer|Adaptar e instalar|Adatta e installa|Adaptar e instalar
laut Titel|as listed in the title|selon le titre|según el título|come indicato nel titolo|conforme o título
Modell nicht angegeben|Model unspecified|Modèle non précisé|Modelo sin especificar|Modello non indicato|Modelo não especificado
Photoshop-Sprache|Photoshop language|Langue de Photoshop|Idioma de Photoshop|Lingua di Photoshop|Idioma do Photoshop
Englisch|English|Anglais|Inglés|Inglese|Inglês
Deutsch|German|Allemand|Alemán|Tedesco|Alemão
Französisch|French|Français|Francés|Francese|Francês
Japanisch|Japanese|Japonais|Japonés|Giapponese|Japonês
1 verfügbares Preset|1 available preset|1 profil disponible|1 preajuste disponible|1 preset disponibile|1 predefinição disponível
{count} verfügbare Presets|{count} available presets|{count} profils disponibles|{count} preajustes disponibles|{count} preset disponibili|{count} predefinições disponíveis
{count} Presets|{count} presets|{count} profils|{count} preajustes|{count} preset|{count} predefinições
Pinsel-Fix verfügbar|Brush fix available|Correctif de pinceau disponible|Corrección del pincel disponible|Correzione pennello disponibile|Correção do pincel disponível
Update geladen|Update downloaded|Mise à jour téléchargée|Actualización descargada|Aggiornamento scaricato|Atualização baixada
Belegung ansehen|View assignments|Voir les commandes|Ver asignaciones|Vedi assegnazioni|Ver atribuições
Programme neu erkennen|Rescan apps|Rechercher les applications|Volver a buscar apps|Cerca di nuovo le app|Buscar apps novamente
TourBox-Galerie gerade nicht erreichbar. Gespeicherte Liste wird angezeigt.|The TourBox Gallery is unavailable. Showing the saved list.|La galerie TourBox est indisponible. La liste enregistrée s’affiche.|La galería de TourBox no está disponible. Se muestra la lista guardada.|La galleria TourBox non è disponibile. È mostrato l’elenco salvato.|A galeria do TourBox está indisponível. Exibindo a lista salva.
Keine passenden Presets.|No matching presets.|Aucun profil correspondant.|No hay preajustes coincidentes.|Nessun preset corrispondente.|Nenhuma predefinição correspondente.
Für dieses Programm sind in deinen Quellen keine Presets verfügbar.|Your sources have no presets for this app.|Vos sources ne proposent aucun profil pour cette application.|Tus fuentes no tienen preajustes para esta aplicación.|Le tue fonti non contengono preset per questa app.|Suas fontes não têm predefinições para este aplicativo.
Keine installierten Programme gefunden.|No installed apps found.|Aucune application installée détectée.|No se encontraron aplicaciones instaladas.|Nessuna app installata rilevata.|Nenhum aplicativo instalado encontrado.
Mausaktion|Mouse action|Action de la souris|Acción del ratón|Azione del mouse|Ação do mouse
In Console prüfen|Check in Console|Vérifier dans Console|Verificar en Console|Verifica in Console|Verificar no Console
App-Funktion|App function|Fonction de l’application|Función de la aplicación|Funzione dell’app|Função do aplicativo
Makro|Macro|Macro|Macro|Macro|Macro
Andere Plattform oder Modell|Different platform or model|Plateforme ou modèle différent|Otra plataforma o modelo|Altra piattaforma o modello|Outra plataforma ou modelo
Quelle derzeit nicht erreichbar|Source unavailable|Source indisponible|Fuente no disponible|Fonte non disponibile|Fonte indisponível
Wartet auf Download|Awaiting download|En attente de téléchargement|Pendiente de descarga|In attesa del download|Aguardando download
Verfügbar|Available|Disponible|Disponible|Disponibile|Disponível
Systemlayout nicht erkannt. Du kannst es in den Einstellungen auswählen.|Keyboard layout not detected. Select it in Settings.|Disposition du clavier non détectée. Sélectionnez-la dans les réglages.|No se detectó la distribución del teclado. Elígela en Ajustes.|Layout della tastiera non rilevato. Selezionalo nelle impostazioni.|Layout do teclado não detectado. Selecione-o nas configurações.
Englisches Preset. Prüfe Sonderzeichen sowie Y und Z.|English preset. Check special characters and the Y and Z keys.|Profil anglais. Vérifiez les caractères spéciaux et les touches Y et Z.|Preajuste en inglés. Revisa los caracteres especiales y las teclas Y y Z.|Preset inglese. Verifica i caratteri speciali e i tasti Y e Z.|Predefinição em inglês. Confira os caracteres especiais e as teclas Y e Z.
Für japanisches JIS belegt. Prüfe die Tastenkürzel vor dem Einsatz.|Designed for Japanese JIS. Check shortcuts before use.|Prévu pour un clavier japonais JIS. Vérifiez les raccourcis avant utilisation.|Diseñado para JIS japonés. Revisa los atajos antes de usarlo.|Per tastiere giapponesi JIS. Verifica le scorciatoie prima dell’uso.|Criado para o teclado japonês JIS. Confira os atalhos antes de usar.
Tastaturlayout der Quelle unbekannt. Prüfe die Kürzel vor dem Import.|Source keyboard layout unknown. Check shortcuts before importing.|Disposition du clavier non précisée. Vérifiez les raccourcis avant l’importation.|La fuente no indica la distribución. Revisa los atajos antes de importar.|Layout della fonte sconosciuto. Verifica le scorciatoie prima dell’importazione.|A fonte não informa o layout do teclado. Confira os atalhos antes de importar.
Drehbewegung oder Klick|Turn or press|Tourner ou appuyer|Girar o pulsar|Ruota o premi|Girar ou pressionar
Drehen|Turn|Tourner|Girar|Ruota|Girar
Drücken|Press|Appuyer|Pulsar|Premi|Pressionar
Nicht belegt|Unassigned|Non attribué|Sin asignar|Non assegnato|Não atribuído
Taste testen|Test button|Tester le bouton|Probar botón|Prova il tasto|Testar botão
Belegung|Assignment|Commande|Asignación|Assegnazione|Atribuição
In Blender-Standardbelegung gefunden|Found in Blender defaults|Trouvé dans les raccourcis Blender par défaut|Encontrado en los atajos predeterminados de Blender|Trovato nelle scorciatoie predefinite di Blender|Encontrado nos atalhos padrão do Blender
In Blender manuell prüfen|Check manually in Blender|Vérifier manuellement dans Blender|Verificar manualmente en Blender|Verifica manualmente in Blender|Verificar manualmente no Blender
Von dir bestätigt|Confirmed by you|Confirmé par vous|Confirmado por ti|Confermato da te|Confirmado por você
Funktion prüfen|Check function|Vérifier la fonction|Comprobar función|Verifica la funzione|Verificar função
Blender-Befehle|Blender commands|Commandes Blender|Comandos de Blender|Comandi di Blender|Comandos do Blender
Füge unter Quellen ein Preset für diese App hinzu.|Add a preset for this app in Sources.|Ajoutez un profil pour cette application dans Sources.|Añade un preajuste para esta app en Fuentes.|Aggiungi un preset per questa app in Fonti.|Adicione uma predefinição para este app em Fontes.
Tablet-Datei speichern|Save tablet file|Enregistrer le fichier pour tablette|Guardar archivo para tableta|Salva file per tablet|Salvar arquivo para tablet
Original speichern|Save original|Enregistrer l’original|Guardar original|Salva originale|Salvar original
Import vorbereiten|Prepare import|Préparer l’importation|Preparar importación|Prepara importazione|Preparar importação
Blender prüft …|Checking Blender…|Vérification dans Blender…|Verificando Blender…|Verifica in Blender…|Verificando o Blender…
Mit Blender prüfen|Check with Blender|Vérifier dans Blender|Verificar con Blender|Verifica con Blender|Verificar com o Blender
Wird geprüft …|Checking…|Vérification…|Verificando…|Verifica in corso…|Verificando…
Belegung prüfen|Check assignments|Vérifier les commandes|Verificar asignaciones|Verifica le assegnazioni|Verificar atribuições
Preset|Preset|Profil|Preajuste|Preset|Predefinição
Datei|File|Fichier|Archivo|File|Arquivo
Der Launcher ersetzt diese Kürzel durch die Photoshop-Mausgeste. Halte den Zeiger beim Drehen über der Leinwand.|The launcher replaces these shortcuts with the Photoshop mouse gesture. Keep the pointer over the canvas while turning the knob.|Le lanceur remplace ces raccourcis par le geste de la souris de Photoshop. Gardez le pointeur sur la zone de travail en tournant la molette.|El iniciador sustituye estos atajos por el gesto del ratón de Photoshop. Mantén el puntero sobre el lienzo al girar el dial.|Il launcher sostituisce queste scorciatoie con il gesto del mouse di Photoshop. Tieni il puntatore sulla tela mentre giri la manopola.|O inicializador substitui estes atalhos pelo gesto do mouse do Photoshop. Mantenha o ponteiro sobre a tela ao girar o botão.
Tastenkombination am Drehknopf|Knob combination|Combinaison avec la molette|Combinación del dial|Combinazione con la manopola|Combinação com o botão giratório
Weitere Reglereinstellung|Other dial assignment|Autre commande de molette|Otra asignación del dial|Altra assegnazione della manopola|Outra atribuição do botão giratório
Pinselgröße|Brush size|Taille du pinceau|Tamaño del pincel|Dimensione del pennello|Tamanho do pincel
Pinselhärte|Brush hardness|Dureté du pinceau|Dureza del pincel|Durezza del pennello|Dureza do pincel
Mit Pinsel-Fix speichern|Save with brush fix|Enregistrer avec le correctif de pinceau|Guardar con la corrección del pincel|Salva con la correzione del pennello|Salvar com a correção do pincel
Download fehlgeschlagen. Gespeicherte Dateien bleiben verfügbar.|Download failed. Saved files are still available.|Le téléchargement a échoué. Les fichiers enregistrés restent disponibles.|Falló la descarga. Los archivos guardados siguen disponibles.|Download non riuscito. I file salvati restano disponibili.|Falha no download. Os arquivos salvos continuam disponíveis.
Alle Presets für {app}|All presets for {app}|Tous les profils pour {app}|Todos los preajustes de {app}|Tutti i preset per {app}|Todas as predefinições para {app}
Angabe von {source}|Reported by {source}|Indiqué par {source}|Indicado por {source}|Indicato da {source}|Informado por {source}
Preset-Sprache|Preset language|Langue du profil|Idioma del preajuste|Lingua del preset|Idioma da predefinição
Original öffnen ↗|Open original ↗|Ouvrir l’original ↗|Abrir original ↗|Apri originale ↗|Abrir original ↗
Geprüft {date}|Checked {date}|Vérifié le {date}|Verificado el {date}|Verificato il {date}|Verificado em {date}
Versionen|Versions|Versions|Versiones|Versioni|Versões
Update bereit|Update ready|Mise à jour disponible|Actualización lista|Aggiornamento pronto|Atualização pronta
{count} erkannte Änderungen|{count} changes found|{count} modifications détectées|{count} cambios detectados|{count} modifiche rilevate|{count} alterações encontradas
Datei geändert|File changed|Fichier modifié|Archivo modificado|File modificato|Arquivo alterado
Belegungen in TourBox Console prüfen.|Check assignments in TourBox Console.|Vérifiez les commandes dans TourBox Console.|Verifica las asignaciones en TourBox Console.|Verifica le assegnazioni in TourBox Console.|Verifique as atribuições no TourBox Console.
Neue Version auswählen|Select new version|Sélectionner la nouvelle version|Elegir nueva versión|Seleziona la nuova versione|Selecionar nova versão
Dieses Original wird aus einer lokal installierten TourBox Console geladen.|The original comes from a local installation of TourBox Console.|L’original provient d’une installation locale de TourBox Console.|El original se obtiene de una instalación local de TourBox Console.|L’originale proviene da un’installazione locale di TourBox Console.|O original vem de uma instalação local do TourBox Console.
Für dieses Preset liegt noch keine lokale Datei vor.|There is no local file for this preset yet.|Ce profil n’a pas encore de fichier local.|Aún no hay un archivo local para este preajuste.|Non c’è ancora un file locale per questo preset.|Ainda não há um arquivo local para esta predefinição.
Das Preset passt zu einer anderen Plattform oder einem anderen Modell.|The preset is for another platform or model.|Ce profil est prévu pour une autre plateforme ou un autre modèle.|El preajuste corresponde a otra plataforma o modelo.|Il preset è per un’altra piattaforma o un altro modello.|A predefinição é para outra plataforma ou outro modelo.
Preset laden|Download preset|Télécharger le profil|Descargar preajuste|Scarica preset|Baixar predefinição
Diese .tbx-Datei ist für die TourBox-App auf dem Tablet vorgesehen.|This .tbx file is for the TourBox app on tablets.|Ce fichier .tbx est destiné à l’application TourBox sur tablette.|Este archivo .tbx es para la app TourBox en tabletas.|Questo file .tbx è per l’app TourBox su tablet.|Este arquivo .tbx é para o app TourBox em tablets.
Blender-Version geändert. Kürzel erneut prüfen.|The Blender version changed. Check shortcuts again.|La version de Blender a changé. Vérifiez de nouveau les raccourcis.|La versión de Blender cambió. Vuelve a verificar los atajos.|La versione di Blender è cambiata. Verifica di nuovo le scorciatoie.|A versão do Blender mudou. Verifique os atalhos novamente.
Blender {version} · {found} von {total} lesbaren Tastenkürzeln in der Standardbelegung gefunden.|Blender {version} · Found {found} of {total} readable shortcuts in the defaults.|Blender {version} · {found} raccourcis lisibles sur {total} trouvés dans la configuration par défaut.|Blender {version} · {found} de {total} atajos legibles encontrados en la configuración predeterminada.|Blender {version} · {found} di {total} scorciatoie leggibili trovate nelle impostazioni predefinite.|Blender {version} · {found} de {total} atalhos legíveis encontrados nas configurações padrão.
Die Preset-Datei ist verfügbar. Dieses Tabellenformat lässt sich in TourBox Console einsehen.|The preset file is available. View this format in TourBox Console.|Le fichier du profil est disponible. Consultez ce format dans TourBox Console.|El archivo está disponible. Consulta este formato en TourBox Console.|Il file del preset è disponibile. Visualizza questo formato in TourBox Console.|O arquivo está disponível. Veja este formato no TourBox Console.
TourBox-Bedienelemente|TourBox controls|Commandes TourBox|Controles de TourBox|Comandi TourBox|Controles do TourBox
Weitere Belegungen ({count})|More assignments ({count})|Autres commandes ({count})|Más asignaciones ({count})|Altre assegnazioni ({count})|Mais atribuições ({count})
Belegungsprüfung|Assignment check|Vérification des commandes|Verificación de asignaciones|Verifica delle assegnazioni|Verificação de atribuições
Adobe-Standardbelegung fehlt|Adobe defaults unavailable|Configuration Adobe par défaut indisponible|Configuración predeterminada de Adobe no disponible|Impostazioni Adobe predefinite non disponibili|Configuração padrão da Adobe indisponível
Am Gerät bestätigt|Confirmed on device|Confirmé sur l’appareil|Confirmado en el dispositivo|Confermato sul dispositivo|Confirmado no dispositivo
Am Gerät fehlgeschlagen|Failed on device|Échec sur l’appareil|Falló en el dispositivo|Non riuscito sul dispositivo|Falhou no dispositivo
In TourBox aktiv|Active in TourBox|Actif dans TourBox|Activo en TourBox|Attivo in TourBox|Ativo no TourBox
Aktives Preset weicht ab|Active preset differs|Le profil actif diffère|El preajuste activo es distinto|Il preset attivo è diverso|A predefinição ativa é diferente
Aktive Belegung unbekannt|Active assignment unknown|Commande active inconnue|Asignación activa desconocida|Assegnazione attiva sconosciuta|Atribuição ativa desconhecida
Adobe-Standard|Adobe default|Raccourci Adobe par défaut|Atajo predeterminado de Adobe|Scorciatoia Adobe predefinita|Atalho padrão da Adobe
Adobe-Standardkürzel unbekannt|Adobe default shortcut unknown|Raccourci Adobe par défaut inconnu|Atajo predeterminado de Adobe desconocido|Scorciatoia Adobe predefinita sconosciuta|Atalho padrão da Adobe desconhecido
Mausgeste vorbereitet|Mouse gesture ready|Geste de la souris prêt|Gesto del ratón preparado|Gesto del mouse pronto|Gesto do mouse pronto
Am Gerät testen|Test on device|Tester sur l’appareil|Probar en el dispositivo|Prova sul dispositivo|Testar no dispositivo
Dieses Preset enthält keine erkennbaren englischen Pinselpaare.|No known English brush shortcut pairs in this preset.|Aucune paire de raccourcis de pinceau anglais reconnue dans ce profil.|Este preajuste no contiene pares de atajos de pincel en inglés reconocibles.|Il preset non contiene coppie di scorciatoie inglesi riconosciute per il pennello.|Esta predefinição não contém pares de atalhos de pincel em inglês reconhecidos.
Ansehen|View|Voir|Ver|Visualizza|Ver
Auswählen|Select|Sélectionner|Elegir|Seleziona|Selecionar
Ausgewählt|Selected|Sélectionné|Seleccionado|Selezionato|Selecionado
Vorschläge für deine installierten Programme.|Suggestions for your installed apps.|Suggestions pour vos applications installées.|Sugerencias para tus aplicaciones instaladas.|Suggerimenti per le app installate.|Sugestões para seus aplicativos instalados.
Starter-Kit aktualisieren|Update starter kit|Mettre à jour le kit de démarrage|Actualizar kit inicial|Aggiorna kit iniziale|Atualizar kit inicial
Für dieses Modell wurden keine passenden Starter-Presets gefunden.|No matching starter presets found for this model.|Aucun profil de démarrage trouvé pour ce modèle.|No se encontraron preajustes iniciales para este modelo.|Nessun preset iniziale trovato per questo modello.|Nenhuma predefinição inicial encontrada para este modelo.
Plattform prüfen|Check platform|Vérifier la plateforme|Verificar plataforma|Verifica piattaforma|Verificar plataforma
Öffnen|Open|Ouvrir|Abrir|Apri|Abrir
Abonniert|Subscribed|Suivi|Suscrito|Seguito|Inscrito
Original ↗|Original ↗|Original ↗|Original ↗|Originale ↗|Original ↗
Abonnierte Downloads werden automatisch geprüft.|Subscribed downloads are checked automatically.|Les mises à jour des sources suivies sont vérifiées automatiquement.|Las descargas suscritas se verifican automáticamente.|I download seguiti vengono verificati automaticamente.|Os downloads acompanhados são verificados automaticamente.
Datei hinzufügen|Add file|Ajouter un fichier|Añadir archivo|Aggiungi file|Adicionar arquivo
Quelle hinzufügen|Add source|Ajouter une source|Añadir fuente|Aggiungi fonte|Adicionar fonte
Offizielle Presets|Official presets|Profils officiels|Preajustes oficiales|Preset ufficiali|Predefinições oficiais
Galerie öffnen ↗|Open gallery ↗|Ouvrir la galerie ↗|Abrir galería ↗|Apri galleria ↗|Abrir galeria ↗
Community und eigene Dateien|Community and local files|Communauté et fichiers locaux|Comunidad y archivos locales|Community e file locali|Comunidade e arquivos locais
Community öffnen ↗|Open community ↗|Ouvrir la communauté ↗|Abrir comunidad ↗|Apri community ↗|Abrir comunidade ↗
Vom System übernehmen|Use system setting|Utiliser le réglage système|Usar ajuste del sistema|Usa impostazione di sistema|Usar configuração do sistema
Tastaturlayout|Keyboard layout|Disposition du clavier|Distribución del teclado|Layout della tastiera|Layout do teclado
System|System|Système|Sistema|Sistema|Sistema
TourBox-Modell|TourBox model|Modèle TourBox|Modelo TourBox|Modello TourBox|Modelo TourBox
Bestimmt, welche Starter-Presets vorgeschlagen werden.|Determines which starter presets are suggested.|Détermine les profils de démarrage proposés.|Determina qué preajustes iniciales se sugieren.|Determina quali preset iniziali vengono suggeriti.|Define quais predefinições iniciais são sugeridas.
App-Sprache|App language|Langue de l’application|Idioma de la aplicación|Lingua dell’app|Idioma do aplicativo
Darstellung|Appearance|Apparence|Apariencia|Aspetto|Aparência
Wie System|Match system|Suivre le système|Igual que el sistema|Come il sistema|Igual ao sistema
Hell|Light|Clair|Claro|Chiaro|Claro
Dunkel|Dark|Sombre|Oscuro|Scuro|Escuro
Automatische Downloads|Automatic downloads|Téléchargements automatiques|Descargas automáticas|Download automatici|Downloads automáticos
Beim Start und alle {hours} Stunden, solange die App läuft.|At launch and every {hours} hours while the app is running.|Au démarrage, puis toutes les {hours} heures tant que l’application est ouverte.|Al iniciar y cada {hours} horas mientras la aplicación esté abierta.|All’avvio e ogni {hours} ore mentre l’app è aperta.|Ao iniciar e a cada {hours} horas enquanto o aplicativo estiver aberto.
Preset-Datei hinzufügen|Add preset file|Ajouter un fichier de profil|Añadir archivo de preajuste|Aggiungi file del preset|Adicionar arquivo de predefinição
Datei auswählen|Choose file|Choisir un fichier|Elegir archivo|Scegli file|Escolher arquivo
Link|Link|Lien|Enlace|Link|Link
GitHub-Dateiname (optional)|GitHub filename (optional)|Nom du fichier GitHub (facultatif)|Nombre de archivo de GitHub (opcional)|Nome del file GitHub (facoltativo)|Nome do arquivo no GitHub (opcional)
Öffnet eine vorhandene TourBox-Preset-Datei.|Open an existing TourBox preset file.|Ouvrez un fichier de profil TourBox existant.|Abre un archivo de preajuste de TourBox existente.|Apri un file di preset TourBox esistente.|Abra um arquivo de predefinição do TourBox existente.
TourBox-Teil-Link, direkter Preset-Download oder GitHub-Releases-Seite.|TourBox share link, direct preset download or GitHub Releases page.|Lien de partage TourBox, téléchargement direct ou page GitHub Releases.|Enlace compartido de TourBox, descarga directa o página de versiones de GitHub.|Link di condivisione TourBox, download diretto o pagina GitHub Releases.|Link compartilhado do TourBox, download direto ou página do GitHub Releases.
Ziel-App|Target app|Application cible|Aplicación de destino|App di destinazione|Aplicativo de destino
z. B. Blender|e.g. Blender|p. ex. Blender|p. ej. Blender|ad es. Blender|ex.: Blender
Abbrechen|Cancel|Annuler|Cancelar|Annulla|Cancelar
Hinzufügen|Add|Ajouter|Añadir|Aggiungi|Adicionar
Preset mit Pinsel-Fix für {app} aktiv.|Preset with brush fix active for {app}.|Profil avec correctif de pinceau actif pour {app}.|Preajuste con corrección del pincel activo para {app}.|Preset con correzione del pennello attivo per {app}.|Predefinição com correção do pincel ativa para {app}.
Preset in TourBox installiert und für {app} aktiv.|Preset installed in TourBox and active for {app}.|Profil installé dans TourBox et actif pour {app}.|Preajuste instalado en TourBox y activo para {app}.|Preset installato in TourBox e attivo per {app}.|Predefinição instalada no TourBox e ativa para {app}.
Gespeicherte Versionen|Saved versions|Versions enregistrées|Versiones guardadas|Versioni salvate|Versões salvas
Schließen|Close|Fermer|Cerrar|Chiudi|Fechar
TourBox-Import vorbereitet|TourBox import ready|Importation TourBox prête|Importación de TourBox preparada|Importazione TourBox pronta|Importação do TourBox pronta
TourBox Console wurde geöffnet.|TourBox Console was opened.|TourBox Console a été ouvert.|Se abrió TourBox Console.|TourBox Console è stata aperta.|O TourBox Console foi aberto.
Öffne TourBox Console.|Open TourBox Console.|Ouvrez TourBox Console.|Abre TourBox Console.|Apri TourBox Console.|Abra o TourBox Console.
Klicke über der Preset-Liste auf Importieren. Öffne im Dateidialog mit {keys} die Pfadeingabe und füge diesen Pfad ein. Verknüpfe danach das Preset mit {app}.|Click Import above the preset list. In the file dialog, press {keys} and paste the path. Then link the preset to {app}.|Cliquez sur Importer au-dessus de la liste des profils. Dans la boîte de dialogue, appuyez sur {keys} et collez le chemin. Associez ensuite le profil à {app}.|Haz clic en Importar sobre la lista de preajustes. En el selector de archivos, pulsa {keys} y pega la ruta. Después vincula el preajuste a {app}.|Fai clic su Importa sopra l’elenco dei preset. Nella finestra dei file premi {keys} e incolla il percorso. Collega quindi il preset a {app}.|Clique em Importar acima da lista de predefinições. Na caixa de diálogo, pressione {keys} e cole o caminho. Depois vincule a predefinição ao {app}.
Dateipfad kopiert|File path copied|Chemin du fichier copié|Ruta copiada|Percorso copiato|Caminho do arquivo copiado
Dateipfad|File path|Chemin du fichier|Ruta del archivo|Percorso del file|Caminho do arquivo
Preset-Datei speichern|Save preset file|Enregistrer le fichier du profil|Guardar archivo de preajuste|Salva file del preset|Salvar arquivo de predefinição
{control} testen|Test {control}|Tester {control}|Probar {control}|Prova {control}|Testar {control}
Öffne {app} mit dem importierten Preset und drücke die Taste.|Open {app} with the imported preset and press the button.|Ouvrez {app} avec le profil importé et appuyez sur le bouton.|Abre {app} con el preajuste importado y pulsa el botón.|Apri {app} con il preset importato e premi il tasto.|Abra {app} com a predefinição importada e pressione o botão.
Erwartete Belegung|Expected assignment|Commande attendue|Asignación esperada|Assegnazione prevista|Atribuição esperada
Teste im 3D-Viewport an einem Beispielobjekt. Für Mesh-Befehle wechsle in Edit Mode.|Test on a sample object in the 3D viewport. Switch to Edit Mode for mesh commands.|Testez sur un objet dans la vue 3D. Passez en mode Édition pour les commandes de maillage.|Prueba con un objeto en la vista 3D. Cambia al modo Edición para los comandos de malla.|Prova su un oggetto nella vista 3D. Passa alla modalità Modifica per i comandi della mesh.|Teste em um objeto na vista 3D. Mude para o modo de edição para comandos de malha.
Hat nicht geklappt|Didn’t work|Échec|No funcionó|Non ha funzionato|Não funcionou
Funktioniert|Works|Fonctionne|Funciona|Funziona|Funciona
Photoshop-Belegung geprüft.|Photoshop assignments checked.|Commandes Photoshop vérifiées.|Asignaciones de Photoshop verificadas.|Assegnazioni di Photoshop verificate.|Atribuições do Photoshop verificadas.
Drehe den Drehknopf in beide Richtungen.|Turn the knob in both directions.|Tournez la molette dans les deux sens.|Gira el dial en ambas direcciones.|Gira la manopola in entrambe le direzioni.|Gire o botão nas duas direções.
Halte die im Preset belegte Zusatztaste und drehe den Regler in beide Richtungen.|Hold the modifier button assigned in the preset and turn the dial both ways.|Maintenez le bouton associé dans le profil et tournez la molette dans les deux sens.|Mantén pulsado el botón adicional asignado y gira el dial en ambas direcciones.|Tieni premuto il tasto associato nel preset e gira la manopola in entrambe le direzioni.|Segure o botão auxiliar atribuído na predefinição e gire o controle nas duas direções.
Öffne in Photoshop eine Testleinwand und wähle einen runden Pinsel. Halte den Mauszeiger über die Leinwand.|Open a test canvas in Photoshop and select a round brush. Keep the pointer over the canvas.|Ouvrez une zone de test dans Photoshop et sélectionnez un pinceau rond. Gardez le pointeur sur la zone de travail.|Abre un lienzo de prueba en Photoshop y elige un pincel redondo. Mantén el puntero sobre el lienzo.|Apri una tela di prova in Photoshop e scegli un pennello tondo. Tieni il puntatore sulla tela.|Abra uma tela de teste no Photoshop e escolha um pincel redondo. Mantenha o ponteiro sobre a tela.
Prüfe, ob sich die Größe sichtbar verändert.|Check whether the brush size changes visibly.|Vérifiez que la taille du pinceau change visiblement.|Comprueba si cambia el tamaño del pincel.|Verifica se la dimensione del pennello cambia visibilmente.|Confira se o tamanho do pincel muda visivelmente.
Prüfe, ob sich die Härte sichtbar verändert.|Check whether the brush hardness changes visibly.|Vérifiez que la dureté du pinceau change visiblement.|Comprueba si cambia la dureza del pincel.|Verifica se la durezza del pennello cambia visibilmente.|Confira se a dureza do pincel muda visivelmente.
Keine Änderung|No change|Aucun changement|Sin cambios|Nessuna variazione|Sem alteração
Blender {version} geprüft.|Blender {version} checked.|Blender {version} vérifié.|Blender {version} verificado.|Blender {version} verificato.|Blender {version} verificado.
Quellen werden geprüft.|Checking sources.|Vérification des sources.|Verificando fuentes.|Verifica delle fonti.|Verificando fontes.
Keine weitere Prüfung gestartet.|No new check started.|Aucune nouvelle vérification lancée.|No se inició otra verificación.|Nessuna nuova verifica avviata.|Nenhuma nova verificação iniciada.
Version ausgewählt. Die Datei ist bereit für TourBox Console.|Version selected. The file is ready for TourBox Console.|Version sélectionnée. Le fichier est prêt pour TourBox Console.|Versión seleccionada. El archivo está listo para TourBox Console.|Versione selezionata. Il file è pronto per TourBox Console.|Versão selecionada. O arquivo está pronto para o TourBox Console.
Testergebnis gespeichert.|Test result saved.|Résultat du test enregistré.|Resultado guardado.|Risultato del test salvato.|Resultado do teste salvo.
Offizielles Photoshop-Preset · {language}|Official Photoshop preset · {language}|Profil Photoshop officiel · {language}|Preajuste oficial de Photoshop · {language}|Preset ufficiale di Photoshop · {language}|Predefinição oficial do Photoshop · {language}
Modellierung|Modeling|Modélisation|Modelado|Modellazione|Modelagem
Pinsel & Werkzeuge|Brushes & tools|Pinceaux et outils|Pinceles y herramientas|Pennelli e strumenti|Pincéis e ferramentas
Schnitt & Wiedergabe|Editing & playback|Montage et lecture|Edición y reproducción|Montaggio e riproduzione|Edição e reprodução
Allgemeine Shortcuts|General shortcuts|Raccourcis généraux|Atajos generales|Scorciatoie generali|Atalhos gerais
Zeichnen & Pinsel|Drawing & brushes|Dessin et pinceaux|Dibujo y pinceles|Disegno e pennelli|Desenho e pincéis
Schnitt|Editing|Montage|Edición|Montaggio|Edição
Schnitt & Farbkorrektur|Editing & color grading|Montage et étalonnage|Edición y corrección de color|Montaggio e correzione colore|Edição e correção de cor
Sichten & Entwickeln|Review & develop|Tri et développement|Revisión y revelado|Selezione e sviluppo|Seleção e revelação
Pfade & Ansichten|Paths & views|Tracés et vues|Trazados y vistas|Tracciati e viste|Caminhos e vistas
Audiobearbeitung|Audio editing|Montage audio|Edición de audio|Montaggio audio|Edição de áudio
Dateien sichten|Review files|Examiner les fichiers|Revisar archivos|Esamina file|Revisar arquivos
Browsersteuerung|Browser controls|Commandes du navigateur|Controles del navegador|Comandi del browser|Controles do navegador
Präsentieren|Present|Présenter|Presentar|Presenta|Apresentar
Wiedergabe|Playback|Lecture|Reproducción|Riproduzione|Reprodução
Entwickeln|Develop|Développement|Revelar|Sviluppa|Revelar
Quer|Top button|Bouton supérieur|Botón superior|Tasto superiore|Botão superior
Seite|Side button|Bouton latéral|Botón lateral|Tasto laterale|Botão lateral
Lang|Tall button|Bouton allongé|Botón alargado|Tasto lungo|Botão longo
Kurz|Short button|Bouton court|Botón corto|Tasto corto|Botão curto
Drehknopf|Knob|Molette centrale|Dial central|Manopola|Botão giratório
Drehknopf drücken|Press knob|Appuyer sur la molette centrale|Pulsar el dial central|Premi la manopola|Pressionar o botão giratório
Scrollrad|Scroll wheel|Molette de défilement|Rueda de desplazamiento|Rotella di scorrimento|Roda de rolagem
Scrollrad drücken|Press scroll wheel|Appuyer sur la molette de défilement|Pulsar la rueda de desplazamiento|Premi la rotella|Pressionar a roda de rolagem
Einstellrad|Dial|Molette de réglage|Dial de ajuste|Ghiera di regolazione|Disco de ajuste
Einstellrad drücken|Press dial|Appuyer sur la molette de réglage|Pulsar el dial de ajuste|Premi la ghiera|Pressionar o disco de ajuste
Oben|Up|Haut|Arriba|Su|Para cima
Unten|Down|Bas|Abajo|Giù|Para baixo
Links|Left|Gauche|Izquierda|Sinistra|Esquerda
Rechts|Right|Droite|Derecha|Destra|Direita
Verschieben|Move|Déplacer|Mover|Sposta|Mover
Skalieren|Scale|Mettre à l’échelle|Escalar|Scala|Redimensionar
Extrudieren|Extrude|Extruder|Extruir|Estrudi|Extrudar
Bearbeitungsmodus umschalten|Toggle Edit Mode|Basculer en mode Édition|Alternar modo Edición|Alterna modalità Modifica|Alternar modo de edição
Kante oder Fläche erstellen|Make edge or face|Créer une arête ou une face|Crear arista o cara|Crea spigolo o faccia|Criar aresta ou face
Löschen|Delete|Supprimer|Eliminar|Elimina|Excluir
Bewegt die Auswahl im 3D-Viewport.|Moves the selection in the 3D viewport.|Déplace la sélection dans la vue 3D.|Mueve la selección en la vista 3D.|Sposta la selezione nella vista 3D.|Move a seleção na vista 3D.
Dreht das ausgewählte Objekt oder Mesh-Element.|Rotates the selected object or mesh element.|Fait pivoter l’objet ou l’élément de maillage sélectionné.|Gira el objeto o elemento de malla seleccionado.|Ruota l’oggetto o l’elemento della mesh selezionato.|Gira o objeto ou elemento de malha selecionado.
Ändert die Größe der Auswahl.|Changes the size of the selection.|Modifie la taille de la sélection.|Cambia el tamaño de la selección.|Ridimensiona la selezione.|Altera o tamanho da seleção.
Extrudiert die Auswahl im Mesh-Bearbeitungsmodus.|Extrudes the selection in mesh Edit Mode.|Extrude la sélection en mode Édition de maillage.|Extruye la selección en modo Edición de malla.|Estrude la selezione in modalità Modifica della mesh.|Extruda a seleção no modo de edição de malha.
Wechselt zwischen Objekt- und Bearbeitungsmodus.|Switches between Object Mode and Edit Mode.|Bascule entre le mode Objet et le mode Édition.|Cambia entre los modos Objeto y Edición.|Passa tra le modalità Oggetto e Modifica.|Alterna entre os modos de objeto e edição.
Verbindet ausgewählte Punkte im Mesh-Bearbeitungsmodus.|Connects selected vertices in mesh Edit Mode.|Relie les sommets sélectionnés en mode Édition de maillage.|Une los vértices seleccionados en el modo Edición de malla.|Collega i vertici selezionati in modalità Modifica della mesh.|Conecta os vértices selecionados no modo de edição de malha.
Öffnet die Löschoptionen für die aktuelle Auswahl.|Opens delete options for the current selection.|Ouvre les options de suppression pour la sélection.|Abre las opciones para eliminar la selección actual.|Apre le opzioni per eliminare la selezione attuale.|Abre as opções de exclusão para a seleção atual.
Pinsel|Brush|Pinceau|Pincel|Pennello|Pincel
Radiergummi|Eraser|Gomme|Borrador|Gomma|Borracha
Pipette|Eyedropper|Pipette|Cuentagotas|Contagocce|Conta-gotas
Hand-Werkzeug|Hand tool|Main|Herramienta Mano|Strumento Mano|Ferramenta Mão
Text|Text|Texte|Texto|Testo|Texto
Wiedergabe starten oder stoppen|Start or stop playback|Lancer ou arrêter la lecture|Iniciar o detener la reproducción|Avvia o ferma la riproduzione|Iniciar ou parar a reprodução
Rückwärts abspielen|Play backward|Lire en sens inverse|Reproducir hacia atrás|Riproduci al contrario|Reproduzir para trás
Wiedergabe stoppen|Stop playback|Arrêter la lecture|Detener reproducción|Ferma la riproduzione|Parar reprodução
Vorwärts abspielen|Play forward|Lire en avant|Reproducir hacia delante|Riproduci in avanti|Reproduzir para frente
In-Punkt setzen|Set In point|Définir le point d’entrée|Marcar punto de entrada|Imposta punto di attacco|Marcar ponto de entrada
Out-Punkt setzen|Set Out point|Définir le point de sortie|Marcar punto de salida|Imposta punto di stacco|Marcar ponto de saída
Rasierklinge|Razor tool|Outil Cutter|Herramienta Cuchilla|Strumento Lametta|Ferramenta Lâmina
Auswahlwerkzeug|Selection tool|Outil Sélection|Herramienta Selección|Strumento Selezione|Ferramenta Seleção
Klingenmodus|Blade mode|Mode Lame|Modo Cuchilla|Modalità Lametta|Modo Lâmina
Das Preset wurde nicht gefunden.|Preset not found.|Profil introuvable.|No se encontró el preajuste.|Preset non trovato.|Predefinição não encontrada.
Wähle eine .tb-, .tbx- oder ZIP-Datei.|Choose a .tb, .tbx, or ZIP file.|Sélectionnez un fichier .tb, .tbx ou ZIP.|Elige un archivo .tb, .tbx o ZIP.|Seleziona un file .tb, .tbx o ZIP.|Escolha um arquivo .tb, .tbx ou ZIP.
Diese Preset-Version ist nicht gespeichert.|This preset version is not saved.|Cette version du profil n’est pas enregistrée.|Esta versión del preajuste no está guardada.|Questa versione del preset non è salvata.|Esta versão da predefinição não está salva.
Die Preset-Datei wurde nicht gefunden.|Preset file not found.|Fichier du profil introuvable.|No se encontró el archivo del preajuste.|File del preset non trovato.|Arquivo da predefinição não encontrado.
Für dieses Tastaturlayout gibt es keine angepasste Datei.|No adapted file for this layout.|Aucun fichier adapté à cette disposition du clavier.|No hay un archivo adaptado para esta distribución.|Nessun file adattato per questo layout.|Não há arquivo adaptado para este layout.
Das Preset passt zu einem anderen System oder Modell.|This preset is for another system or model.|Ce profil est prévu pour un autre système ou modèle.|Este preajuste es para otro sistema o modelo.|Questo preset è per un altro sistema o modello.|Esta predefinição é para outro sistema ou modelo.
Ein TourBox-Import läuft bereits.|A TourBox import is already running.|Une importation TourBox est déjà en cours.|Ya hay una importación de TourBox en curso.|È già in corso un’importazione in TourBox.|Já há uma importação do TourBox em andamento.
Direktinstallation benötigt eine unterstützte, eingerichtete TourBox Console.|Direct installation requires a supported, configured TourBox Console.|L’installation directe nécessite une version compatible et configurée de TourBox Console.|La instalación directa requiere una versión compatible y configurada de TourBox Console.|L’installazione diretta richiede una versione compatibile e configurata di TourBox Console.|A instalação direta requer uma versão compatível e configurada do TourBox Console.
Das Preset ist derzeit nicht verfügbar.|This preset is currently unavailable.|Ce profil est indisponible pour le moment.|Este preajuste no está disponible en este momento.|Il preset non è disponibile al momento.|A predefinição está indisponível no momento.
Die ausgewählte Preset-Version hat sich geändert. Wähle sie erneut aus.|The selected preset version changed. Select it again.|La version sélectionnée du profil a changé. Sélectionnez-la de nouveau.|La versión seleccionada del preajuste cambió. Vuelve a elegirla.|La versione del preset è cambiata. Selezionala di nuovo.|A versão selecionada da predefinição mudou. Selecione-a novamente.
Die Quelle nennt ein anderes TourBox-Modell.|The source specifies a different TourBox model.|La source indique un autre modèle TourBox.|La fuente indica otro modelo de TourBox.|La fonte indica un altro modello TourBox.|A fonte indica outro modelo do TourBox.
Die installierte Ziel-App konnte für die Verknüpfung nicht aufgelöst werden.|Could not locate the installed app for linking.|Impossible de localiser l’application installée pour l’associer.|No se pudo localizar la aplicación instalada para vincularla.|Impossibile trovare l’app installata da collegare.|Não foi possível localizar o aplicativo instalado para vinculá-lo.
Wähle eine passende Datei unter Belegung ansehen.|Choose a matching file under View assignments.|Choisissez un fichier adapté dans Voir les commandes.|Elige un archivo adecuado en Ver asignaciones.|Scegli un file adatto in Vedi assegnazioni.|Escolha um arquivo compatível em Ver atribuições.
Blender wird bereits geprüft.|A Blender check is already running.|Une vérification Blender est déjà en cours.|Ya se está verificando Blender.|È già in corso una verifica di Blender.|Já há uma verificação do Blender em andamento.
Prüfe das Photoshop-Preset erneut.|Check the Photoshop preset again.|Vérifiez de nouveau le profil Photoshop.|Vuelve a verificar el preajuste de Photoshop.|Verifica di nuovo il preset di Photoshop.|Verifique novamente a predefinição do Photoshop.
TourBox Console hat keinen freien Profilplatz.|TourBox Console has no free preset slots.|TourBox Console n’a aucun emplacement de profil libre.|TourBox Console no tiene espacios libres para preajustes.|TourBox Console non ha spazi liberi per i preset.|O TourBox Console não tem espaços livres para predefinições.
Bitte einen öffentlichen HTTPS-Link verwenden.|Use a public HTTPS link.|Utilisez un lien HTTPS public.|Usa un enlace HTTPS público.|Usa un link HTTPS pubblico.|Use um link HTTPS público.
Die TourBox-Galerie liefert derzeit keine Daten.|The TourBox Gallery is not returning data.|La galerie TourBox ne renvoie aucune donnée pour le moment.|La galería de TourBox no devuelve datos en este momento.|La galleria TourBox non restituisce dati al momento.|A galeria do TourBox não está retornando dados no momento.
Für dieses Preset ist kein Download verfügbar.|This preset has no download.|Ce profil n’est pas téléchargeable.|Este preajuste no se puede descargar.|Il preset non è scaricabile.|Esta predefinição não está disponível para download.
Verwende einen TourBox-Teil-Link, einen .tb/.tbx/.zip-Download oder eine GitHub-Releases-Seite.|Use a TourBox share link, a .tb/.tbx/.zip download, or a GitHub Releases page.|Utilisez un lien de partage TourBox, un téléchargement .tb/.tbx/.zip ou une page GitHub Releases.|Usa un enlace compartido de TourBox, una descarga .tb/.tbx/.zip o una página de versiones de GitHub.|Usa un link di condivisione TourBox, un download .tb/.tbx/.zip o una pagina GitHub Releases.|Use um link compartilhado do TourBox, um download .tb/.tbx/.zip ou uma página do GitHub Releases.
Die Aktion konnte nicht abgeschlossen werden.|The action could not be completed.|L’action n’a pas pu aboutir.|No se pudo completar la acción.|Impossibile completare l’operazione.|Não foi possível concluir a ação.
Lokale Sitzung ungültig.|Invalid local session.|Session locale non valide.|Sesión local no válida.|Sessione locale non valida.|Sessão local inválida.
`.trim().split('\n').map(row => {
  const [source, ...translations] = row.split('|');
  return [source, Object.fromEntries(translatedLanguages.map((language, index) => [language, translations[index]]))];
}));

function localeFor(preference) {
  if (preference in languages) return preference;
  return (navigator.languages || [navigator.language])
    .map(language => language?.split('-')[0].toLowerCase())
    .find(language => language in languages) || 'en';
}

let uiLanguage = localeFor('system');

function t(source, values = {}) {
  if (typeof source !== 'string') return '';
  const pattern = messages.get(source)?.[uiLanguage] || source;
  return pattern.replace(/\{(\w+)\}/g, (field, name) => Object.prototype.hasOwnProperty.call(values, name) ? values[name] : field);
}

let renderedLocale;

function localizePage(preference) {
  uiLanguage = localeFor(preference);
  if (uiLanguage === renderedLocale) return;
  renderedLocale = uiLanguage;
  document.documentElement.lang = uiLanguage;
  window.webkit?.messageHandlers?.language?.postMessage(uiLanguage);
  for (const element of document.querySelectorAll('[data-i18n]')) {
    element.textContent = t(element.dataset.i18n);
  }
  for (const element of document.querySelectorAll('[data-i18n-aria]')) {
    element.setAttribute('aria-label', t(element.dataset.i18nAria));
  }
  for (const element of document.querySelectorAll('[data-i18n-placeholder]')) {
    element.setAttribute('placeholder', t(element.dataset.i18nPlaceholder));
  }
}
