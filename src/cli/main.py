"""Point d'entrée de l'interface en ligne de commande."""

import argparse
import select
import sys
import time
from copy import copy
from pathlib import Path


SRC_DIRECTORY = Path(__file__).resolve().parents[1]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))


def create_parser():
	"""
	@brief Crée le parseur des options du programme en ligne de commande.

	@return Parseur configuré avec les options du sujet.
	@rtype argparse.ArgumentParser
	"""
	parser = argparse.ArgumentParser(
		description="Analyse des fichiers audio et gestion des playlists XSPF.",
		add_help=False,
	)
	parser.add_argument(
		"-h",
		"--help",
		action="help",
		help="affiche cette aide et quitte",
	)

	input_group = parser.add_mutually_exclusive_group()
	input_group.add_argument(
		"-f",
		"--file",
		metavar="FICHIER",
		help="analyse un fichier MP3 ou FLAC",
	)
	input_group.add_argument(
		"-d",
		"--directory",
		metavar="DOSSIER",
		help="explore un dossier et ses sous-dossiers",
	)
	input_group.add_argument(
		"-p",
		"--play",
		metavar="FICHIER",
		help="lit un fichier MP3, FLAC ou une playlist XSPF",
	)

	parser.add_argument(
		"-o",
		"--output",
		metavar="FICHIER.xspf",
		help="choisit le fichier XSPF produit avec -d",
	)
	parser.add_argument("--title", metavar="TITRE", help="modifie le titre avec -f")
	parser.add_argument("--artist", metavar="ARTISTE", help="modifie l'artiste avec -f")
	parser.add_argument("--album", metavar="ALBUM", help="modifie l'album avec -f")
	parser.add_argument("--track-number", metavar="NUMÉRO", help="modifie le numéro de piste avec -f")
	parser.add_argument("--year", metavar="ANNÉE", help="modifie l'année avec -f")
	parser.add_argument("--duration", nargs="?", const="", help=argparse.SUPPRESS)
	parser.add_argument("-ai", "--album-info", action="store_true", help="recherche et affiche l'album et ses pistes avec -f")
	parser.add_argument("-l", "--lyrics", action="store_true", help="affiche les paroles ; avec -ai, permet de choisir les pistes")
	return parser


def has_metadata_update(args):
	"""Indique si l'utilisateur demande une modification de métadonnées."""
	metadata_values = (
		args.title,
		args.artist,
		args.album,
		args.track_number,
		args.year,
	)

	for value in metadata_values:
		if value is not None:
			return True

	return False


def parse_arguments(arguments=None):
	"""
	@brief Lit les arguments et refuse les combinaisons incorrectes.
	@param arguments Arguments à analyser, ou None pour utiliser ceux du terminal.
	@type arguments list de str ou None
	@return Arguments reconnus par le parseur.
	@rtype argparse.Namespace
	@raise SystemExit Si les arguments sont absents ou incompatibles.
	"""
	parser = create_parser()
	args = parser.parse_args(arguments)
	if args.duration is not None:
		parser.error("La durée ne peut pas être modifiée : elle dépend du contenu audio.")

	if not args.file and not args.directory and not args.play:
		parser.error("aucun argument fourni ; utilisez -h pour afficher l'aide")

	if args.output and not args.directory:
		parser.error("-o/--output doit être utilisé avec -d/--directory")

	if args.output and Path(args.output).suffix.lower() != ".xspf":
		parser.error("Le fichier de sortie doit avoir l'extension .xspf")

	if has_metadata_update(args) and not args.file:
		parser.error("les options de métadonnées doivent être utilisées avec -f/--file")
	if (args.album_info or args.lyrics) and not args.file:
		parser.error("--album-info et --lyrics doivent être utilisés avec -f/--file")

	return args


def process_directory(args, library_service):
	"""
	@brief Explore un dossier et sauvegarde la playlist XSPF obtenue.

	Sans -o, la playlist est écrite dans default_playlist.xspf
	dans le dosier depuis lequel la commande est lancée.

	@param args Arguments contenant le dossier et le chemin de sortie éventuel.
	@type args argparse.Namespace
	@param library_service Service principal de la bibliothèque musicale.
	@type library_service LibraryInterface
	@return Code de succès du traitement.
	@rtype int
	"""
	if args.output:
		output_path = Path(args.output)
	else:
		output_path = Path("default_playlist.xspf")

	playlist = library_service.create_playlist_from_directory(
		args.directory,
		output_path,
	)

	print(f"Playlist créée : {playlist.file_path}")
	print(f"{len(playlist.tracks)} morceau(x) trouvé(s) :")
	for track in playlist.tracks:
		print(f"- {track.file_path}")

	return 0


def format_duration(duration_seconds):
	"""Formate une durée en MM:SS ou HH:MM:SS."""
	if duration_seconds is None:
		return "Non renseignée"

	total_seconds = int(duration_seconds)
	hours = total_seconds // 3600
	remaining_seconds = total_seconds % 3600
	minutes = remaining_seconds // 60
	seconds = remaining_seconds % 60

	if hours > 0:
		return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

	return f"{minutes:02d}:{seconds:02d}"


def display_metadata(heading, metadata, duration_seconds):
	"""Affiche un bloc de métadonnées avec les valeurs absentes explicitées."""
	if heading:
		print(f"{heading} :")

	title = metadata.title or "Non renseigné"
	artist = metadata.artist or "Non renseigné"
	album_title = metadata.album_title or "Non renseigné"
	track_number = metadata.track_number or "Non renseigné"
	year = metadata.year or "Non renseigné"

	print(f"Titre : {title}")
	print(f"Artiste : {artist}")
	print(f"Album : {album_title}")
	print(f"Piste : {track_number}")
	print(f"Année : {year}")
	print(f"Durée : {format_duration(duration_seconds)} (non modifiable)")


def display_album(album):
	"""Affiche l'édition trouvée et numérote toutes ses pistes pour le menu."""
	print("\nInformations de l'album (MusicBrainz) :")
	for label, value in (
		("Album", album.title), ("Artiste", album.artist),
		("Date de publication", album.release_date), ("Pays de publication", album.country),
		("Statut", album.status), ("Code-barres", album.barcode),
		("Identifiant MusicBrainz", album.musicbrainz_id),
	):
		print(f"{label} : {value or 'Non renseigné'}")
	print("Pistes de l'album :")
	for number, track in enumerate(album.tracks, start=1):
		disc = track.disc_number if track.disc_number is not None else "?"
		position = track.position if track.position is not None else "?"
		print(f"{number}. {track.title} — {track.artist or album.artist} "
			f"(disque {disc}, piste {position}, {format_duration(track.duration_seconds)})")


def display_lyrics(title, lyrics):
	"""Affiche les paroles ou un message si elles sont indisponibles."""
	print(f"\nParoles de « {title} » :")
	print(lyrics if lyrics and lyrics.strip() else "Paroles indisponibles pour ce morceau.")


def choose_album_lyrics(album):
	"""Permet de consulter plusieurs pistes ou toutes les paroles de l'album."""
	if not album.tracks:
		print("Aucune piste disponible pour cet album.")
		return
	while True:
		try:
			choice = input("\nParoles : numéro de piste, « toutes » ou Entrée pour quitter : ").strip().casefold()
		except (EOFError, KeyboardInterrupt):
			print()
			return
		if not choice:
			return
		if choice == "toutes":
			for track in album.tracks:
				display_lyrics(track.title, track.lyrics)
			continue
		try:
			number = int(choice)
		except ValueError:
			number = 0
		if 1 <= number <= len(album.tracks):
			track = album.tracks[number - 1]
			display_lyrics(track.title, track.lyrics)
		else:
			print(f"Choix invalide : indiquez un numéro de 1 à {len(album.tracks)}, « toutes » ou Entrée.")


def confirm_metadata_update():
	"""Accepte « o » ou « oui » avant l'écriture. Entrée seule annule."""
	try:
		answer = input(
			"Confirmer l'écriture des métadonnées (Entrée = non) ? (o/n) "
		)
	except EOFError:
		return False

	return answer.strip().lower() in ("o", "oui")


def process_file(args, library_service):
	"""
	@brief Affiche les tags, propose leur modification et lance les recherches demandées.

	L'aperçu précède la confirmaton et la recherche utilise les tags du morceau
	après modification si l'utilisateur accepte.

	@param args Chemin du fichier et options de modification ou de recherche.
	@type args argparse.Namespace
	@param library_service Service principal de la bibliothèque musicale.
	@type library_service LibraryInterface
	@return Code de succès du traitement.
	@rtype int
	"""
	track = library_service.read_track(args.file)
	print(f"Fichier : {args.file}")

	if has_metadata_update(args):
		from library.services.metadata.metadata_input_service import MetadataInputService

		changes = MetadataInputService().create_metadata(
			title_text=args.title,
			artist_text=args.artist,
			album_title_text=args.album,
			track_number_text=args.track_number,
			year_text=args.year,
		)
		# L'aperçu utilise une copie pour conserver les valeurs d'orgine en cas de refus
		preview = copy(track.metadata)
		for field, value in vars(changes).items():
			if value is not None:
				setattr(preview, field, value)

		print()
		display_metadata("Avant modification", track.metadata, track.duration_seconds)
		print()
		display_metadata("Après modification (aperçu)", preview, track.duration_seconds)
		print()
		if not confirm_metadata_update():
			print("Modification annulée. Aucun changement effectué.")
		else:
			track.metadata = library_service.update_metadata_from_text(
				file_path=args.file,
				title_text=args.title,
				artist_text=args.artist,
				album_title_text=args.album,
				track_number_text=args.track_number,
				year_text=args.year,
			)
			print("Métadonnées modifiées et relues avec succès.")
	else:
		display_metadata(None, track.metadata, track.duration_seconds)

	if args.album_info:
		print("\nRecherche des informations de l'album et des paroles...")
		album = library_service.fetch_album_for_track(track)
		display_album(album)
		if args.lyrics:
			choose_album_lyrics(album)
	elif args.lyrics:
		print("\nRecherche des paroles du morceau...")
		lyrics = library_service.fetch_lyrics_for_track(track)
		display_lyrics(track.metadata.title, lyrics)

	return 0


def read_command():
	"""Lit une commande validée par Entrée, ou renvoie None en l'absence de saisie."""
	if not sys.stdin.isatty():
		return None

	# Le délai nul permet de continuer à surveiler la lecture sans attendre de saisie
	ready_streams = select.select([sys.stdin], [], [], 0)[0]
	if not ready_streams:
		return None

	return sys.stdin.readline().strip().lower()


def process_play(args, library_service):
	"""
	@brief Lit un morceau ou une playlist et traite les commandes du terminal.

	La touche k suivie d'Entrée met en pause ou reprend la lecture.
	La touche q suivie d'Entrée ou Ctrl+C arrête la lecture.

	@param args Arguments contenant le chemin à lire.
	@param library_service Service qui contrôle le lecteur.
	@return 0 à la fin de la lecture ou après un arrêt demandé.
	"""
	file_path = args.play
	is_playlist = Path(file_path).suffix.lower() == ".xspf"
	is_paused = False

	try:
		if is_playlist:
			playlist = library_service.load_playlist(file_path)
			library_service.play_playlist(playlist)
			print(f"Lecture de la playlist : {file_path}")
		else:
			library_service.play_track(file_path)
			print(f"Lecture en cours : {file_path}")
		print("Tapez q puis Entrée pour arrêter, k puis Entrée pour pause/reprise.")

		# La boucle reste active en pause et entre deux pistes de la playlist
		while is_paused or is_playlist or library_service.is_playing():
			command = read_command()
			if command == "q":
				library_service.stop_playback()
				print("Lecture arrêtée.")
				return 0
			if command == "k":
				if is_paused:
					library_service.resume_playback()
					is_paused = False
					print("Lecture reprise.")
				else:
					library_service.pause_playback()
					is_paused = True
					print("Lecture en pause.")
			if is_playlist and not is_paused:
				current_track = library_service.update_playlist_playback()
				if current_track is None:
					break
			time.sleep(0.1)

	except KeyboardInterrupt:
		library_service.stop_playback()
		print("Lecture arrêtée.")
		return 0

	if is_playlist:
		print("Lecture de la playlist terminée.")
	else:
		print("Lecture terminée.")
	return 0


def main(arguments=None, library_service=None):
	"""
	@brief Lance le programme en ligne de commande.

	@param arguments Arguments à analyser, ou None pour utiliser ceux du terminal.
	@type arguments list de str ou None
	@param library_service Service fourni, ou None pour utiliser le service réel.
	@type library_service LibraryInterface ou None
	@return 0 si l'action se termine normalement, 1 si elle échoue.
	@rtype int
	@raise SystemExit Code 0 pour l'aide ou 2 si les arguements sont invalides.
	"""
	args = parse_arguments(arguments)

	try:
		if library_service is None:
			from library.services.library_service import LibraryService
			library_service = LibraryService()
		if args.directory:
			return process_directory(args, library_service)

		if args.file:
			return process_file(args, library_service)

		if args.play:
			return process_play(args, library_service)
	except ImportError as error:
		print(f"Erreur : dépendance Python absente ({error}).", file=sys.stderr)
		return 1
	except (OSError, ValueError) as error:
		print(f"Erreur : {error}", file=sys.stderr)
		return 1


if __name__ == "__main__":
	raise SystemExit(main())
