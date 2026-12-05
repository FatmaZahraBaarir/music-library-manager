import re
import unicodedata
from pathlib import Path


class CoverWriter:
	"""@brief Construit les noms et sauvegarde les pochettes confirmées."""

	MAX_FILE_NAME_PART_LENGTH = 60
	COVER_FILE_EXTENSIONS = (".jpg", ".jpeg", ".png")
	LOCAL_COVER_NAMES = (
		"cover.jpg",
		"cover.jpeg",
		"cover.png",
		"folder.jpg",
		"folder.jpeg",
		"folder.png",
		"front.jpg",
		"front.jpeg",
		"front.png",
	)

	@staticmethod
	def _safe_file_name_part(value):
		"""@brief Transforme un texte en partie de nom de fichier sûre."""
		if not isinstance(value, str) or not value.strip():
			return None
		# NFKC uniformise les caracteres avant de remplacer la ponctuation.
		normalized_value = unicodedata.normalize("NFKC", value).casefold()
		safe_value = re.sub(r"[^\w-]+", "_", normalized_value).strip("_")
		safe_value = safe_value[
			:CoverWriter.MAX_FILE_NAME_PART_LENGTH
		].rstrip("_")
		return safe_value or None

	@staticmethod
	def _album_cover_stem(track):
		"""@brief Construit le nom commun des pochettes d'un album."""
		metadata = track.metadata
		artist = metadata.artist
		album_title = metadata.album_title

		if track.album is not None:
			# L'album complet remplace seulement les metadonnees locales absentes.
			if not isinstance(artist, str) or not artist.strip():
				artist = track.album.artist
			if not isinstance(album_title, str) or not album_title.strip():
				album_title = track.album.title

		safe_artist = CoverWriter._safe_file_name_part(artist)
		safe_album_title = CoverWriter._safe_file_name_part(album_title)
		if safe_artist is None or safe_album_title is None:
			return None
		return f"cover_{safe_artist}_{safe_album_title}"

	def saved_cover_names(self, track):
		"""@brief Retourne les noms spécifiques puis les noms génériques acceptés."""
		cover_stem = self._album_cover_stem(track)
		album_cover_names = ()
		if cover_stem is not None:
			album_cover_names = tuple(
				f"{cover_stem}{extension}"
				for extension in self.COVER_FILE_EXTENSIONS
			)
		return album_cover_names + self.LOCAL_COVER_NAMES

	@staticmethod
	def _cover_extension(mime_type):
		"""@brief Retourne l'extension correspondant au MIME réel validé."""
		return ".jpg" if mime_type == "image/jpeg" else ".png"

	def save_cover(self, track, file_path, cover, mime_type):
		"""@brief Écrit une pochette déjà validée dans le dossier du morceau."""
		cover_stem = self._album_cover_stem(track)
		if cover_stem is None:
			raise ValueError(
				"L'artiste et le titre de l'album sont nécessaires pour "
				"nommer la pochette."
			)

		# L'extension du fichier depend du type MIME reellement detecte.
		output_path = (
			Path(file_path).parent
			/ f"{cover_stem}{self._cover_extension(mime_type)}"
		)
		data = bytes(cover.data)
		if output_path.exists():
			# Un fichier identique est reutilise au lieu de provoquer une erreur.
			if output_path.is_file() and output_path.read_bytes() == data:
				cover.mime_type = mime_type
				cover.source = str(output_path)
				return output_path
			raise FileExistsError(
				f"Une autre pochette existe déjà : {output_path}"
			)

		# La nouvelle image est ecrite seulement apres toutes les validations.
		output_path.write_bytes(data)
		cover.mime_type = mime_type
		cover.source = str(output_path)
		return output_path
