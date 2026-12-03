from abc import ABC, abstractmethod


class LibraryInterface(ABC):
	"""
	@brief Définit le point d'entrée commun du CLI et de la GUI.

	Cette interface masque les services techniques utilisés pour explorer les
	dossiers et gérer les métadonnées.
	"""

	@abstractmethod
	def find_audio_files(self, directory_path):
		"""
		@brief Explore récursivement un dossier et trouve ses fichiers audio.

		@param directory_path Chemin du dossier à explorer.
		@type directory_path str ou pathlib.Path
		@return Liste triée des fichiers MP3 et FLAC valides.
		@rtype list de pathlib.Path
		"""
		raise NotImplementedError

	@abstractmethod
	def read_metadata(self, file_path):
		"""
		@brief Lit les métadonnées d'un fichier audio valide.

		@param file_path Chemin du fichier MP3 ou FLAC.
		@type file_path str ou pathlib.Path
		@return Métadonnées extraites du fichier.
		@rtype Metadata
		"""
		raise NotImplementedError

	@abstractmethod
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
		raise NotImplementedError

	@abstractmethod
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
		"""
		raise NotImplementedError

	@abstractmethod
	def read_track(self, file_path):
		"""
		@brief Construit un morceau depuis un fichier audio.

		@param file_path Chemin du fichier MP3 ou FLAC.
		@type file_path str ou pathlib.Path
		@return Morceau contenant son format, sa durée et ses métadonnées.
		@rtype Track
		"""
		raise NotImplementedError

	@abstractmethod
	def fetch_lyrics_for_track(self, track):
		"""Recherche et associe les paroles du morceau local, ou None si absentes."""
		raise NotImplementedError

	@abstractmethod
	def fetch_album_for_track(self, track):
		"""
		@brief Recherche et associe les informations d'album d'un morceau.

		@param track Morceau dont les métadonnées identifient l'album.
		@type track Track
		@return Album trouvé et associé au morceau.
		@rtype Album
		@raise ValueError Si le morceau ou ses métadonnées sont invalides.
		"""
		raise NotImplementedError

	@abstractmethod
	def find_cover_for_track(self, track):
		"""
		@brief Recherche une pochette locale puis distante pour un morceau.

		@param track Morceau dont la pochette doit être trouvée.
		@type track Track
		@return Pochette locale validée, candidate distante, ou None.
		@rtype Cover ou None
		@raise ValueError Si le morceau ou ses informations sont invalides.
		"""
		raise NotImplementedError

	@abstractmethod
	def save_cover_for_track(self, track, cover):
		"""
		@brief Confirme et sauvegarde une pochette pour un morceau.

		@param track Morceau déterminant le dossier de destination.
		@type track Track
		@param cover Pochette confirmée par l'utilisateur.
		@type cover Cover
		@return Chemin de l'image sauvegardée.
		@rtype pathlib.Path
		@raise ValueError Si le morceau ou la pochette sont invalides.
		"""
		raise NotImplementedError

	@abstractmethod
	def scan_library(self, directory_path):
		"""
		@brief Explore un dossier et construit tous les morceaux reconnus.

		@param directory_path Chemin du dossier à explorer.
		@type directory_path str ou pathlib.Path
		@return Liste triée des morceaux trouvés.
		@rtype list de Track
		"""
		raise NotImplementedError

	@abstractmethod
	def create_empty_playlist(self, name):
		"""Crée une playlist personnalisée sans morceau."""
		raise NotImplementedError

	@abstractmethod
	def add_track_to_playlist(self, playlist, file_path):
		"""Valide un fichier audio puis l'ajoute à la fin d'une playlist."""
		raise NotImplementedError

	@abstractmethod
	def remove_track_from_playlist(self, playlist, position):
		"""Retire et retourne le morceau situé à la position demandée."""
		raise NotImplementedError

	@abstractmethod
	def create_playlist_from_directory(
		self,
		directory_path,
		output_path="default_playlist.xspf",
	):
		"""Explore un dossier et sauvegarde la playlist XSPF obtenue."""
		raise NotImplementedError

	@abstractmethod
	def save_playlist(self, playlist, output_path):
		"""Sauvegarde une playlist dans un fichier XSPF."""
		raise NotImplementedError

	@abstractmethod
	def load_playlist(self, file_path):
		"""Ouvre une playlist depuis un fichier XSPF."""
		raise NotImplementedError

	@abstractmethod
	def play_track(self, file_path):
		"""Valide puis démarre la lecture d'un fichier audio."""
		raise NotImplementedError

	@abstractmethod
	def play_playlist(self, playlist):
		"""Valide puis démarre la lecture d'une playlist."""
		raise NotImplementedError

	@abstractmethod
	def update_playlist_playback(self):
		"""Met à jour la lecture d'une playlist depuis le thread principal."""
		raise NotImplementedError

	@abstractmethod
	def pause_playback(self):
		"""Met la lecture audio en pause."""
		raise NotImplementedError

	@abstractmethod
	def resume_playback(self):
		"""Reprend la lecture audio mise en pause."""
		raise NotImplementedError

	@abstractmethod
	def stop_playback(self):
		"""Arrête la lecture audio en cours."""
		raise NotImplementedError

	@abstractmethod
	def is_playing(self):
		"""Indique si une lecture audio est active."""
		raise NotImplementedError
