from pathlib import Path

import magic


class FileFilter:
	"""@brief Vérifie l'extension et le type MIME des fichiers MP3 et FLAC."""

	MP3_EXTENSION = ".mp3"
	FLAC_EXTENSION = ".flac"
	MP3_MIME_TYPES = ("audio/mpeg",)
	FLAC_MIME_TYPES = ("audio/flac", "audio/x-flac")

	@staticmethod
	def has_mp3_extension(extension):
		"""@brief Vérifie une extension MP3 sans distinguer les majuscules."""
		# lower accepte aussi des extensions comme .MP3.
		return extension.lower() == FileFilter.MP3_EXTENSION

	@staticmethod
	def has_flac_extension(extension):
		"""@brief Vérifie une extension FLAC sans distinguer les majuscules."""
		# La comparaison reste centralisee avec la constante du format.
		return extension.lower() == FileFilter.FLAC_EXTENSION

	@staticmethod
	def _is_audio_file(file_path, expected_extension, accepted_mime_types):
		"""@brief Vérifie une extension facultative et le type MIME réel."""
		path = Path(file_path)
		try:
			# Un dossier ou un chemin absent ne peut pas etre un fichier audio.
			if not path.is_file():
				return False
			extension = path.suffix.lower()
			# Une extension absente reste acceptee si le contenu MIME est valide.
			if extension and extension != expected_extension:
				return False
			# Le type MIME confirme le contenu reel au lieu de croire le nom du fichier.
			mime_type = magic.from_file(str(path), mime=True)
			return mime_type in accepted_mime_types
		except (OSError, magic.MagicException):
			# Un fichier inaccessible ou non analysable est simplement refuse.
			return False

	@staticmethod
	def is_mp3_file(file_path):
		"""@brief Vérifie le MIME MP3 et accepte une extension MP3 ou absente."""
		return FileFilter._is_audio_file(
			file_path,
			FileFilter.MP3_EXTENSION,
			FileFilter.MP3_MIME_TYPES,
		)

	@staticmethod
	def is_flac_file(file_path):
		"""@brief Vérifie le MIME FLAC et accepte une extension FLAC ou absente."""
		return FileFilter._is_audio_file(
			file_path,
			FileFilter.FLAC_EXTENSION,
			FileFilter.FLAC_MIME_TYPES,
		)
