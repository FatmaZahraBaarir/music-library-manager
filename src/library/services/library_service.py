from pathlib import Path

from library.interfaces.library_interface import LibraryInterface
from library.models.album import Album
from library.models.cover import Cover
from library.models.playlist import Playlist
from library.models.track import Track
from library.services.common.text_utils import TextUtils


class LibraryService(LibraryInterface):
	"""
	@brief Centralise les fonctionnalités utilisées par le CLI et la GUI.

	Cette façade utilise les services de fichiers, de métadonnées et de playlists.
	"""

	def __init__(
		self,
		file_service=None,
		metadata_service=None,
		metadata_input_service=None,
		xspf_service=None,
		audio_service=None,
		album_service=None,
		cover_service=None,
	):
		"""
		@brief Initialise la façade avec ses services techniques.

		@param file_service Service d'exploration, ou None pour le service réel.
		@type file_service FileService ou None
		@param metadata_service Service de métadonnées, ou None pour le service réel.
		@type metadata_service MetadataService ou None
		@param metadata_input_service Service de conversion des saisies, ou None.
		@type metadata_input_service MetadataInputService ou None
		@param xspf_service Service de playlists, ou None pour le service réel.
		@type xspf_service XspfService ou None
		@param audio_service Service de lecture, ou None pour le service réel.
		@type audio_service AudioService ou None
		@param album_service Service d'informations d'album, ou None.
		@type album_service AlbumService ou None
		@param cover_service Service de pochettes, ou None pour le service réel.
		@type cover_service CoverService ou None
		"""
		# Les imports locaux retardent la creation des services techniques.
		# L'injection reste possible pour remplacer ces services dans les tests.
		if file_service is None:
			from library.services.file.file_service import FileService
			file_service = FileService()
		if metadata_service is None:
			from library.services.metadata.metadata_service import MetadataService
			metadata_service = MetadataService()
		if metadata_input_service is None:
			from library.services.metadata.metadata_input_service import MetadataInputService
			metadata_input_service = MetadataInputService()
		if xspf_service is None:
			from library.services.playlist.xspf_service import XspfService
			xspf_service = XspfService()
		if audio_service is None:
			from library.services.audio.audio_service import AudioService
			audio_service = AudioService()
		if album_service is None:
			from library.services.api.album_service import AlbumService
			album_service = AlbumService()
		if cover_service is None:
			from library.services.cover.cover_service import CoverService
			cover_service = CoverService()

		self.file_service = file_service
		self.metadata_service = metadata_service
		self.metadata_input_service = metadata_input_service
		self.xspf_service = xspf_service
		self.audio_service = audio_service
		self.album_service = album_service
		self.cover_service = cover_service
		# La facade conserve les services pour deleguer chaque responsabilite.

	def find_audio_files(self, directory_path):
		"""
		@brief Explore récursivement un dossier et trouve ses fichiers audio.

		@param directory_path Chemin du dossier à explorer.
		@type directory_path str ou pathlib.Path
		@return Liste triée des fichiers MP3 et FLAC valides.
		@rtype list de pathlib.Path
		"""
		return self.file_service.find_audio_files(directory_path)

	def read_metadata(self, file_path):
		"""
		@brief Lit les métadonnées d'un fichier audio valide.

		@param file_path Chemin du fichier MP3 ou FLAC.
		@type file_path str ou pathlib.Path
		@return Métadonnées extraites du fichier.
		@rtype Metadata
		"""
		return self.metadata_service.read_metadata(file_path)

	def update_metadata(self, file_path, metadata):
		"""
		@brief Modifie puis relit les métadonnées d'un fichier audio.

		@param file_path Chemin du fichier MP3 ou FLAC.
		@type file_path str ou pathlib.Path
		@param metadata Métadonnées à appliquer.
		@type metadata Metadata
		@return Métadonnées sauvegardées et relues.
		@rtype Metadata
		"""
		return self.metadata_service.update_metadata(file_path, metadata)

	def update_metadata_from_text(
		self,
		file_path,
		title_text=None,
		artist_text=None,
		album_title_text=None,
		track_number_text=None,
		year_text=None,
	):
		"""
		@brief Convertit les saisies textuelles puis modifie les métadonnées.

		@param file_path Chemin du fichier MP3 ou FLAC.
		@type file_path str ou pathlib.Path
		@param title_text Titre saisi, ou None.
		@type title_text str ou None
		@param artist_text Artiste saisi, ou None.
		@type artist_text str ou None
		@param album_title_text Album saisi, ou None.
		@type album_title_text str ou None
		@param track_number_text Numéro de piste saisi, ou None.
		@type track_number_text str ou None
		@param year_text Année saisie, ou None.
		@type year_text str ou None
		@return Métadonnées sauvegardées et relues.
		@rtype Metadata
		@raise ValueError Si une saisie est invalide ou le fichier non modifiable.
		"""
		metadata = self.metadata_input_service.create_metadata(
			title_text=title_text,
			artist_text=artist_text,
			album_title_text=album_title_text,
			track_number_text=track_number_text,
			year_text=year_text,
		)
		# La meme methode de sauvegarde est partagee par la CLI et la GUI.
		return self.update_metadata(file_path, metadata)

	def read_track(self, file_path):
		"""
		@brief Construit un morceau depuis un fichier audio.

		@param file_path Chemin du fichier MP3 ou FLAC.
		@type file_path str ou pathlib.Path
		@return Morceau contenant son format, sa durée et ses métadonnées.
		@rtype Track
		"""
		return self.metadata_service.read_track(file_path)

	def fetch_lyrics_for_track(self, track):
		"""Recherche les paroles du fichier local sans charger son album."""
		if not isinstance(track, Track):
			raise ValueError("La recherche de paroles attend un objet Track.")
		# Les metadonnees locales suffisent pour interroger directement LRCLIB.
		track.lyrics = self.album_service.lyrics_service.get_lyrics(
			title=track.metadata.title,
			artist=track.metadata.artist,
			album_title=track.metadata.album_title,
			duration_seconds=track.duration_seconds,
		)
		return track.lyrics

	def fetch_album_for_track(self, track):
		"""
		@brief Recherche un album depuis les métadonnées d'un morceau.

		@param track Morceau local à enrichir.
		@type track Track
		@return Album trouvé et associé au morceau.
		@rtype Album
		@raise ValueError Si le morceau, l'artiste ou l'album sont invalides.
		"""
		if not isinstance(track, Track):
			raise ValueError("La recherche d'album attend un objet Track.")

		artist = TextUtils.clean_optional_text(track.metadata.artist)
		album_title = TextUtils.clean_optional_text(track.metadata.album_title)
		if artist is None:
			raise ValueError(
				"Impossible de rechercher l'album : l'artiste est absent."
			)
		if album_title is None:
			raise ValueError(
				"Impossible de rechercher l'album : le titre est absent."
			)

		album = self.album_service.get_album(
			artist=artist,
			album_title=album_title,
		)
		# L'album trouve est conserve directement dans le morceau local.
		track.album = album
		return album

	@staticmethod
	def _create_partial_album_for_track(track):
		"""@brief Crée un album local si les métadonnées nécessaires existent."""
		# Cet album minimal permet d'associer une pochette sans appel distant.
		artist = TextUtils.clean_optional_text(track.metadata.artist)
		album_title = TextUtils.clean_optional_text(track.metadata.album_title)
		if artist is None:
			return None
		if album_title is None:
			return None
		year = track.metadata.year
		return Album(
			title=album_title,
			artist=artist,
			release_date=str(year) if year is not None else None,
		)

	def find_cover_for_track(self, track):
		"""
		@brief Recherche une pochette locale avant de consulter les APIs.

		@param track Morceau dont la pochette doit être trouvée.
		@type track Track
		@return Pochette locale validée, candidate distante, ou None.
		@rtype Cover ou None
		@raise ValueError Si le morceau ou ses informations sont invalides.
		"""
		if not isinstance(track, Track):
			raise ValueError("La recherche de pochette attend un objet Track.")
		if track.album is not None and track.album.cover is not None:
			# Une pochette deja associee est renvoyee sans nouvelle recherche.
			return track.album.cover

		cover = self.cover_service.find_local_cover(track)
		# Une pochette locale est prioritaire et evite un appel distant inutile.
		if cover is not None:
			if track.album is None:
				track.album = self._create_partial_album_for_track(track)
			if track.album is not None:
				track.album.cover = cover
			return cover

		if track.album is None or not track.album.musicbrainz_id:
			# Une pochette distante exige d'abord l'identifiant MusicBrainz.
			self.fetch_album_for_track(track)
		return self.cover_service.download_cover(track.album)

	def save_cover_for_track(self, track, cover):
		"""
		@brief Confirme, sauvegarde et associe une pochette à son album.

		@param track Morceau déterminant le dossier de destination.
		@type track Track
		@param cover Pochette confirmée par l'utilisateur.
		@type cover Cover
		@return Chemin de l'image sauvegardée.
		@rtype pathlib.Path
		@raise ValueError Si le morceau ou la pochette sont invalides.
		"""
		if not isinstance(track, Track):
			raise ValueError("La sauvegarde de pochette attend un objet Track.")
		if not isinstance(cover, Cover):
			raise ValueError("La sauvegarde attend un objet Cover.")

		previous_validation = cover.is_validated
		# La confirmation est temporaire tant que l'ecriture n'a pas reussi.
		cover.is_validated = True
		try:
			output_path = self.cover_service.save_cover(track, cover)
		except Exception:
			# Restaure l'etat initial si la sauvegarde ne peut pas aboutir.
			cover.is_validated = previous_validation
			raise

		if track.album is None:
			# Une pochette sauvegardee reste rattachee a un album local minimal.
			track.album = self._create_partial_album_for_track(track)
		if track.album is not None:
			track.album.cover = cover
		return output_path

	def scan_library(self, directory_path):
		"""
		@brief Explore un dossier et construit tous les morceaux reconnus.

		@param directory_path Chemin du dossier à explorer.
		@type directory_path str ou pathlib.Path
		@return Liste triée des morceaux trouvés.
		@rtype list de Track
		"""
		audio_files = self.find_audio_files(directory_path)
		# Chaque chemin valide devient un Track avec ses metadonnees et sa duree.
		return [self.read_track(file_path) for file_path in audio_files]

	def create_empty_playlist(self, name):
		"""
		@brief Crée une playlist personnalisée sans morceau.

		@param name Nom de la nouvelle playlist.
		@type name str
		@return Playlist vide portant le nom demandé.
		@rtype Playlist
		"""
		return Playlist(name)

	def add_track_to_playlist(self, playlist, file_path):
		"""
		@brief Valide un fichier audio puis l'ajoute à la fin d'une playlist.

		Les fichiers déjà présents sont refusés et l'ordre d'ajout est conservé.

		@param playlist Playlist à modifier.
		@type playlist Playlist
		@param file_path Chemin du fichier MP3 ou FLAC à ajouter.
		@type file_path str ou pathlib.Path
		@return Morceau ajouté à la playlist.
		@rtype Track
		@raise ValueError Si le fichier est déjà présent ou n'est pas un MP3 ou FLAC valide.
		"""
		chemin = Path(file_path).resolve()
		for morceau in playlist.tracks:
			if Path(morceau.file_path).resolve() == chemin:
				raise ValueError("Ce morceau est déjà dans la playlist.")

		# read_track vérifie le format avant de construire le morceau
		track = self.read_track(file_path)
		playlist.tracks.append(track)

		return track

	def remove_track_from_playlist(self, playlist, position):
		"""
		@brief Retire un morceau d'une playlist selon sa position.

		@param playlist Playlist à modifier.
		@type playlist Playlist
		@param position Position du morceau dans la playlist.
		@type position int
		@return Morceau retiré de la playlist.
		@rtype Track
		@raise IndexError Si la position n'existe pas.
		"""
		return playlist.tracks.pop(position)

	def create_playlist_from_directory(
		self,
		directory_path,
		output_path="default_playlist.xspf",
	):
		"""Explore un dossier puis sauvegarde les morceaux dans une playlist XSPF."""
		# Le nom du fichier devient le nom initial de la playlist.
		output_path = Path(output_path)
		tracks = self.scan_library(directory_path)
		playlist = Playlist(output_path.stem, tracks=tracks)
		self.save_playlist(playlist, output_path)
		return playlist

	def save_playlist(self, playlist, output_path):
		"""Sauvegarde une playlist dans un fichier XSPF."""
		return self.xspf_service.save_playlist(playlist, output_path)

	def load_playlist(self, file_path):
		"""Ouvre une playlist depuis un fichier XSPF."""
		return self.xspf_service.load_playlist(file_path)

	def play_track(self, file_path):
		"""
		@brief Valide un fichier puis démarre sa lecture audio.

		@param file_path Chemin du fichier MP3 ou FLAC.
		@type file_path str ou pathlib.Path
		@return Morceau validé dont la lecture a démarré.
		@rtype Track
		"""
		# La lecture des metadonnees valide aussi le fichier avant de le jouer.
		track = self.read_track(file_path)
		self.audio_service.play_track(track)
		return track

	def play_playlist(self, playlist):
		"""
		@brief Valide puis démarre les morceaux d'une playlist dans l'ordre.

		@param playlist Playlist à lire.
		@type playlist Playlist
		@return Playlist contenant les morceaux validés.
		@rtype Playlist
		"""
		if not isinstance(playlist, Playlist):
			raise ValueError("La lecture attend un objet Playlist.")

		validated_tracks = [
			self.read_track(track.file_path)
			for track in playlist.tracks
		]
		# La copie validee protege le lecteur contre des pistes devenues invalides.
		validated_playlist = Playlist(
			playlist.name,
			file_path=playlist.file_path,
			tracks=validated_tracks,
		)
		self.audio_service.play_playlist(validated_playlist)
		return validated_playlist

	def update_playlist_playback(self):
		"""Met à jour la playlist depuis le thread principal de l'interface."""
		return self.audio_service.update_playlist_playback()

	def pause_playback(self):
		"""Met la lecture audio en pause."""
		return self.audio_service.pause_playback()

	def resume_playback(self):
		"""Reprend la lecture audio mise en pause."""
		return self.audio_service.resume_playback()

	def stop_playback(self):
		"""Arrête la lecture audio en cours."""
		return self.audio_service.stop_playback()

	def is_playing(self):
		"""Indique si une lecture audio est active."""
		return self.audio_service.is_playing()
