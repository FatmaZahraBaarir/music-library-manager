from pathlib import Path

from library.services.file.filter.file_filter import FileFilter


class FileService:
	"""
	@brief Explore les dossiers et sélectionne les fichiers audio valides.

	La validation de l'extension et du type MIME est déléguée à FileFilter.
	"""

	@staticmethod
	def find_audio_files(directory_path):
		"""
		@brief Explore récursivement un dossier et filtre ses fichiers audio.

		@param directory_path Chemin du dossier à explorer.
		@type directory_path str ou pathlib.Path
		@return Liste triée des fichiers MP3 et FLAC valides.
		@rtype list de pathlib.Path
		@raise ValueError Si le chemin n'existe pas, n'est pas un dossier ou
		       si l'exploration échoue.
		"""
		directory = Path(directory_path)

		# L'existence est verifiee avant le type pour produire une erreur precise.
		if not directory.exists():
			raise ValueError("Le dossier à explorer n'existe pas.")

		if not directory.is_dir():
			raise ValueError("Le chemin à explorer n'est pas un dossier.")

		audio_files = []

		try:
			# rglob parcourt aussi les sous-dossiers de la bibliotheque.
			for file_path in directory.rglob("*"):
				if not file_path.is_file():
					continue

				# Le filtre confirme a la fois l'extension et le contenu du fichier.
				if (
					FileFilter.is_mp3_file(file_path)
					or FileFilter.is_flac_file(file_path)
				):
					audio_files.append(file_path)
		except OSError as error:
			# Une erreur d'acces a un sous-dossier devient une erreur metier lisible.
			raise ValueError(
				"Impossible d'explorer complètement le dossier."
			) from error

		# Le tri rend l'ordre stable entre la CLI, la GUI et les tests.
		return sorted(audio_files, key=lambda path: str(path).lower())
