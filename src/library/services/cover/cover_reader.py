from pathlib import Path

from mutagen import MutagenError
from mutagen.flac import FLAC
from mutagen.id3 import ID3, ID3NoHeaderError

from library.models.track import AudioFormat


class CoverReader:
	"""@brief Recherche les pochettes locales et intégrées aux fichiers audio."""

	def __init__(self, cover_writer, cover_factory):
		"""
		@brief Initialise le lecteur de pochettes.

		@param cover_writer Writer fournissant les noms de fichiers acceptés.
		@type cover_writer CoverWriter
		@param cover_factory Fonction validant et construisant une pochette locale.
		@type cover_factory callable
		"""
		self.cover_writer = cover_writer
		self.cover_factory = cover_factory

	def _find_saved_cover(self, track, directory_path):
		"""@brief Cherche d'abord la pochette propre à l'album dans un dossier."""
		# Les noms propres a l'album passent avant les noms generiques.
		for file_name in self.cover_writer.saved_cover_names(track):
			cover_path = Path(directory_path) / file_name
			if not cover_path.is_file():
				continue
			try:
				return self.cover_factory(cover_path.read_bytes(), cover_path)
			except (OSError, ValueError):
				# Une image illisible est ignoree pour essayer le nom suivant.
				continue
		return None

	def _extract_mp3_cover(self, file_path):
		"""@brief Extrait en priorité le cadre ID3 APIC de couverture avant."""
		try:
			frames = ID3(file_path).getall("APIC")
		except (ID3NoHeaderError, MutagenError, OSError):
			return None

		# Le type 3 represente la couverture avant et passe en premier.
		ordered_frames = sorted(frames, key=lambda frame: 0 if frame.type == 3 else 1)
		for frame in ordered_frames:
			try:
				return self.cover_factory(frame.data, "embedded:mp3")
			except ValueError:
				continue
		return None

	def _extract_flac_cover(self, file_path):
		"""@brief Extrait en priorité l'image FLAC de couverture avant."""
		try:
			pictures = FLAC(file_path).pictures
		except (MutagenError, OSError):
			return None

		# Comme pour MP3, le type 3 represente la couverture avant.
		ordered_pictures = sorted(
			pictures,
			key=lambda picture: 0 if picture.type == 3 else 1,
		)
		for picture in ordered_pictures:
			try:
				return self.cover_factory(picture.data, "embedded:flac")
			except ValueError:
				continue
		return None

	def find_cover(self, track, file_path):
		"""@brief Cherche une image séparée puis une image intégrée au morceau."""
		# Une image separee est prioritaire sur une image integree au fichier audio.
		cover = self._find_saved_cover(track, Path(file_path).parent)
		if cover is None and track.format == AudioFormat.MP3:
			cover = self._extract_mp3_cover(file_path)
		if cover is None and track.format == AudioFormat.FLAC:
			cover = self._extract_flac_cover(file_path)
		return cover
