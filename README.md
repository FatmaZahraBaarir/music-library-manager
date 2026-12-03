# Music Library Manager

Projet de L3 Informatique réalisé en Python.

L'application permet de gérer une bibliothèque musicale composée de fichiers MP3 et FLAC. Elle doit fonctionner dans un terminal avec un CLI et avec une interface graphique.

## Membres du groupe

> Les noms complets et le numéro du groupe doivent être ajoutés avant le rendu final.

| Membre | Partie principale prévue |
|---|---|
| Enzo | Playlists XSPF, CLI et logique des playlists |
| Fatma-Zahra | Métadonnées et services externes |
| Sanaa | Interface graphique |

**Groupe de projet :** à compléter.

## Fonctionnalités actuellement disponibles

- exploration récursive d'un dossier ;
- détection des fichiers MP3 et FLAC par extension et type MIME ;
- reconnaissance des MP3 et FLAC sans extension grâce au type MIME ; une extension présente doit correspondre au format ;
- lecture et modification des métadonnées ;
- création des objets `Track`, `Playlist`, `Metadata` et `Cover` ;
- sauvegarde d'une playlist au format XSPF ;
- ouverture d'une playlist XSPF ;
- récupération des morceaux MP3 et FLAC d'une playlist ;
- refus d'un fichier XSPF inexistant ;
- refus d'un fichier qui ne possède pas l'extension `.xspf` ;
- refus d'un fichier contenant un XML invalide ;
- refus d'un XML qui ne contient pas une playlist XSPF valide ;
- accès à la sauvegarde et à l'ouverture XSPF depuis `LibraryService` ;
- génération automatique de `default_playlist.xspf` depuis un dossier exploré ;
- affichage et modification des métadonnées d'un fichier MP3 ou FLAC avec l'option CLI `-f` ;
- lecture d'un fichier MP3 ou FLAC avec l'option CLI `-p` ;
- création d'une playlist vide, ajout et retrait de morceaux ;
- lecture audio des morceaux MP3 et FLAC via `AudioService` ;
- pause, reprise et arrêt de la lecture ;
- progression ordonnée d'une playlist via le thread principal du CLI ou de la GUI ;
- recherche d'une édition officielle d'album avec MusicBrainz ;
- récupération des paroles de chaque piste avec LRCLIB ;
- cache mémoire des albums et accès commun via `LibraryService` ;
- affichage des informations d'album et consultation des paroles depuis le CLI avec `--album-info` et `--lyrics` ;
- recherche d'une pochette dans le dossier ou dans les tags MP3/FLAC ;
- téléchargement d'une candidate avec Cover Art Archive ;
- validation JPEG/PNG, cache et sauvegarde avec un nom propre à chaque album via `LibraryService` ;
- première structure de l'interface graphique ;
- tests automatiques.

## Fonctionnalités encore en cours

- CLI complet avec les options demandées ;
- validation complète des fichiers XSPF ;
- ajout de morceaux par glisser-déposer ;
- branchement des boutons de l'interface graphique ;
- branchement de la lecture audio au CLI et à la GUI ;
- branchement des informations d'album et des paroles à la GUI ;
- affichage et confirmation des pochettes téléchargées dans la GUI.

## Dépendances

Le projet utilise :

- Python 3 ;
- `mutagen` pour les métadonnées MP3 et FLAC ;
- `python-magic` pour vérifier le type MIME des fichiers ;
- `pygame-ce` pour lire, mettre en pause et arrêter les fichiers audio ;
- `requests` pour interroger MusicBrainz et LRCLIB ;
- Cover Art Archive est interrogé avec `requests` pour les pochettes ;
- `tkinter` pour l'interface graphique ;
- `xml.etree.ElementTree`, fourni avec Python, pour créer et lire les fichiers XML/XSPF.

### Installation simple

Il est conseillé d'utiliser un environnement virtuel :

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

Sur macOS avec Homebrew, la bibliothèque système utilisée par `python-magic` s'installe avec :

```bash
brew install libmagic
```

Si Python ne trouve pas cette bibliothèque, ajouter son dossier avant l'exécution :

```bash
export DYLD_LIBRARY_PATH="/opt/homebrew/opt/libmagic/lib"
```

Selon le système, `tkinter` peut aussi être nécessaire.

## Lancer l'interface graphique

Depuis la racine du projet :

```bash
PYTHONPATH=src python3 src/gui/main.py
```

Au lancement, la page d’accueil affiche le message de bienvenue, le menu « Ouvrir » et la liste des musiques en dessous. Le menu permet de choisir un dossier, plusieurs morceaux ou une playlist. La liste est vide au démarrage et conserve les morceaux ouverts lors des retours à l’accueil. Le bouton « Afficher les métadonnées » ouvre le panneau d’informations du morceau sélectionné.

Les boutons audio ne sont pas encore reliés à la GUI.

## Lancer le CLI

Le CLI lit ou modifie les métadonnées d'un fichier et crée une playlist depuis un dossier :

```bash
python3 src/cli/main.py -h
python3 src/cli/main.py -f ./music/song.mp3
python3 src/cli/main.py -f ./music/song.mp3 --title "Nouveau titre" --artist "Nouvel artiste"
python3 src/cli/main.py -f ./music/song.flac --album "Nouvel album" --track-number 3 --year 2026
python3 src/cli/main.py -f ./music/song.mp3 --album-info
python3 src/cli/main.py -f ./music/song.mp3 --lyrics
python3 src/cli/main.py -f ./music/song.mp3 --album-info --lyrics
python3 src/cli/main.py -p ./music/song.mp3
python3 src/cli/main.py -d ./music/
python3 src/cli/main.py -d ./music/ -o playlist.xspf
```

Les champs modifiables sont `--title`, `--artist`, `--album`, `--track-number` et `--year`. Les champs absents restent inchangés. L'option `-p` lit le fichier jusqu'à sa fin ; `Ctrl+C` arrête proprement la lecture.

Les raccourcis `-ai` et `-l` remplacent respectivement `--album-info` et `--lyrics`. Par exemple : `python3 src/cli/main.py -f ./music/song.mp3 -ai -l`.

Avec `-f`, `--album-info` recherche l'édition officielle sur MusicBrainz et affiche ses informations (dont le pays et la date de publication) ainsi que toutes ses pistes. L'artiste et le nom de l'album doivent être renseignés dans le fichier. `--lyrics` seul recherche directement les paroles du fichier choisi sur LRCLIB, avec ses tags titre, artiste et album ainsi que sa durée. Il ne consulte pas MusicBrainz et ne demande pas de choisir une piste.

Avec `--album-info --lyrics`, un menu permet de saisir le numéro affiché d'une piste, `toutes` pour consulter toutes les paroles, ou Entrée pour quitter. Il reste ouvert après chaque choix. Les autres fichiers audio de l'album ne sont pas nécessaires. Le message « Paroles indisponibles pour ce morceau » signale des paroles absentes ou un échec de leur récupération. La recherche d'album charge actuellement les paroles de toutes les pistes, même avec `--album-info` seul, et peut prendre du temps. Ces options n'enregistrent pas les informations distantes dans les tags audio.

## Lancer les tests

### Tests des playlists XSPF

```bash
python3 src/tests-auto/playlist/test_xspf_service.py
```

Ces tests vérifient actuellement :

- la sauvegarde d'une playlist vide ;
- la sauvegarde d'une playlist avec un morceau ;
- l'ouverture d'une playlist vide ;
- la récupération d'un morceau MP3 ;
- le refus d'un fichier inexistant ;
- le refus d'un fichier non-XSPF ;
- le refus d'un XML invalide ;
- le refus d'un contenu qui n'est pas une playlist XSPF valide.
- la connexion entre `LibraryService` et `XspfService`.
- l'exploration d'un dossier suivie de la création de la playlist par défaut.

### Tests des arguments du CLI

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover \
-s src/tests-auto/cli_tests -p "test_*.py" -v
```

### Tests des informations d'album et des paroles

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover \
-s src/tests-auto/api -p "test_*.py" -v
```

Ces tests simulent les réponses HTTP afin de rester reproductibles sans
connexion Internet.

### Tests des pochettes

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover \
-s src/tests-auto/cover -p "test_*.py" -v
```

Ces tests travaillent sur des copies temporaires des fichiers MP3 et FLAC.

### Tous les tests

```bash
PYTHONDONTWRITEBYTECODE=1 PYGAME_HIDE_SUPPORT_PROMPT=1 SDL_AUDIODRIVER=dummy \
python3 -B -m unittest discover -s src/tests-auto -p "test_*.py" -v
```

La commande unique découvre les tests classés dans `api`, `audio`, `cli_tests`, `cover`, `file`, `library_tests`, `metadata` et `playlist`.

Deux fichiers audio de test sont disponibles dans `src/tests-auto/fixtures/audio/` : `sample.mp3` et `sample.flac`. Ils servent à tester les formats MP3 et FLAC ainsi que la lecture et la modification des métadonnées.

## Organisation du projet

```
music-library-manager/
├── src/
│   ├── library/       # Modèles et services
│   ├── cli/           # Interface en ligne de commande
│   ├── gui/           # Interface graphique
│   └── tests-auto/    # Tests automatiques
├── doc/               # Documents du projet
├── requirements.txt   # Dépendances Python
└── README.md
```

## Gestion des playlists XSPF

Le service `XspfService` se trouve dans :

```
src/library/services/playlist/xspf_service.py
```

Il permet de :

- sauvegarder une `Playlist` dans un fichier `.xspf` ;
- enregistrer les chemins des morceaux au format `file:///...` ;
- ouvrir un fichier `.xspf` ;
- recréer les objets `Track` correspondant aux morceaux.

## Gestion des playlists personnalisées

`LibraryService` fournit trois méthodes utilisables par l'interface graphique :

- `create_empty_playlist` pour créer une playlist vide ;
- `add_track_to_playlist` pour vérifier puis ajouter un MP3 ou un FLAC ;
- `remove_track_from_playlist` pour retirer un morceau selon sa position.

L'ordre d'ajout est conservé. Un fichier déjà présent dans la playlist ne peut pas être ajouté une deuxième fois.

## Choses à améliorer dans le futur

La pause et la reprise dans le CLI se font actuellement avec la touche `k`, suivie d'Entrée. Une amélioration serait de permettre une action immédiate avec la barre d'espace, sans appuyer sur Entrée, pour rendre le contrôle de la lecture plus intuitif.

## État du projet

Le projet est en cours de développement. Ce README doit être mis à jour après chaque fonctionnalité importante afin que les commandes et la répartition du travail restent correctes.
