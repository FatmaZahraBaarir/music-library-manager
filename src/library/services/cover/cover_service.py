from pathlib import Path

import magic

from library.models.album import Album
from library.models.cover import Cover
from library.models.track import AudioFormat, Track
from library.services.cover.cover_reader import CoverReader
from library.services.cover.cover_writer import CoverWriter


class CoverService:
	"""
	@brief Orchestre la recherche, la validation et la sauvegarde des pochettes.

	La lecture locale est déléguée à CoverReader, l'écriture à CoverWriter et
	le téléchargement HTTP à CoverArtArchiveClient.
	"""

	ACCEPTED_MIME_TYPES = ("image/jpeg", "image/png")
	MAX_COVER_SIZE = 10 * 1024 * 1024

	def __init__(
		self,
		cover_art_archive_client=None,
		magic_function=None,
		cover_reader=None,
		cover_writer=None,
	):
		"""
		@brief Initialise le service et ses collaborateurs.

		@param cover_art_archive_client Client HTTP, ou None pour le client réel.
		@type cover_art_archive_client CoverArtArchiveClient ou None
		@param magic_function Fonction de détection MIME injectée pour les tests.
		@type magic_function callable ou None
		@param cover_reader Lecteur local injecté, ou None pour le lecteur réel.
		@type cover_reader CoverReader ou None
		@param cover_writer Writer injecté, ou None pour le writer réel.
		@type cover_writer CoverWriter ou None
		"""
		if cover_art_archive_client is None:
			from library.services.cover.cover_art_archive_client import (
				CoverArtArchiveClient,
			)
			cover_art_archive_client = CoverArtArchiveClient()

		self.cover_art_archive_client = cover_art_archive_client
		if magic_function is None:
			# mime=True demande un type comme image/jpeg au lieu d'une description.
			self.magic_function = lambda data: magic.from_buffer(data, mime=True)
		else:
			self.magic_function = magic_function

		if cover_writer is None:
			cover_writer = CoverWriter()
		self.cover_writer = cover_writer

		if cover_reader is None:
			cover_reader = CoverReader(
				cover_writer=self.cover_writer,
				cover_factory=self._create_local_cover,
			)
		self.cover_reader = cover_reader
		self.local_cover_cache = {}
		self.remote_cover_cache = {}

	@staticmethod
	def _validate_track(track):
		"""@brief Vérifie qu'un morceau local exploitable est fourni."""
		if not isinstance(track, Track):
			raise ValueError("La recherche de pochette attend un objet Track.")
		file_path = Path(track.file_path)
		if not file_path.is_file():
			raise ValueError("Le fichier audio du morceau est introuvable.")
		if track.format not in (AudioFormat.MP3, AudioFormat.FLAC):
			raise ValueError("Le format audio du morceau n'est pas pris en charge.")
		return file_path

	@staticmethod
	def _cache_key(file_path):
		"""@brief Produit une clé stable pour un chemin de fichier."""
		return str(Path(file_path).resolve())

	def _validate_cover_data(self, data):
		"""
		@brief Vérifie le contenu, la taille et le type MIME réel d'une image.

		@param data Données binaires à contrôler.
		@type data bytes
		@return Type MIME réel normalisé.
		@rtype str
		@raise ValueError Si les données ne décrivent pas un JPEG ou un PNG valide.
		"""
		if not isinstance(data, (bytes, bytearray)) or not data:
			raise ValueError("La pochette ne contient aucune donnée binaire valide.")
		if len(data) > self.MAX_COVER_SIZE:
			raise ValueError("La pochette dépasse la taille maximale de 10 Mio.")

		# Le type est detecte depuis le contenu et non depuis une extension.
		mime_type = self.magic_function(bytes(data))
		if isinstance(mime_type, bytes):
			mime_type = mime_type.decode("utf-8", errors="replace")
		mime_type = str(mime_type).split(";", 1)[0].strip().lower()
		if mime_type not in self.ACCEPTED_MIME_TYPES:
			raise ValueError("La pochette doit être une image JPEG ou PNG valide.")
		return mime_type

	def _create_local_cover(self, data, source):
		"""@brief Valide et construit une pochette locale."""
		mime_type = self._validate_cover_data(data)
		return Cover(
			data=bytes(data),
			mime_type=mime_type,
			source=str(source),
			is_validated=True,
		)

	def find_local_cover(self, track):
		"""
		@brief Cherche une pochette dans le cache, le dossier puis le fichier audio.

		@param track Morceau local à inspecter.
		@type track Track
		@return Pochette locale validée, ou None.
		@rtype Cover ou None
		"""
		file_path = self._validate_track(track)
		cache_key = self._cache_key(file_path)
		if cache_key in self.local_cover_cache:
			return self.local_cover_cache[cache_key]

		# CoverReader gere les images separees et les images integrees.
		cover = self.cover_reader.find_cover(track, file_path)
		if cover is not None:
			self.local_cover_cache[cache_key] = cover
		return cover

	def download_cover(self, album):
		"""
		@brief Télécharge puis valide une candidate pour un album MusicBrainz.

		@param album Album possédant un identifiant MusicBrainz.
		@type album Album
		@return Pochette distante non confirmée, ou None.
		@rtype Cover ou None
		"""
		if not isinstance(album, Album):
			raise ValueError("Le téléchargement de pochette attend un objet Album.")
		musicbrainz_id = album.musicbrainz_id
		if not isinstance(musicbrainz_id, str) or not musicbrainz_id.strip():
			raise ValueError("L'album ne possède aucun identifiant MusicBrainz.")
		cache_key = musicbrainz_id.strip()
		if cache_key in self.remote_cover_cache:
			return self.remote_cover_cache[cache_key]

		candidate = self.cover_art_archive_client.download_front_cover(cache_key)
		if candidate is None:
			return None
		if not isinstance(candidate, Cover):
			raise ValueError("Cover Art Archive a renvoyé une pochette invalide.")

		# Le contenu telecharge est valide sans faire confiance aux en-tetes HTTP.
		mime_type = self._validate_cover_data(candidate.data)
		validated_candidate = Cover(
			data=bytes(candidate.data),
			mime_type=mime_type,
			source=candidate.source,
			is_validated=False,
		)
		self.remote_cover_cache[cache_key] = validated_candidate
		return validated_candidate

	def save_cover(self, track, cover):
		"""
		@brief Enregistre une pochette confirmée dans le dossier du morceau.

		@param track Morceau déterminant le dossier de destination.
		@type track Track
		@param cover Pochette déjà confirmée par l'interface.
		@type cover Cover
		@return Chemin de l'image enregistrée.
		@rtype pathlib.Path
		"""
		file_path = self._validate_track(track)
		if not isinstance(cover, Cover):
			raise ValueError("La sauvegarde attend un objet Cover.")
		if not cover.is_validated:
			raise ValueError("La pochette doit être confirmée avant sa sauvegarde.")

		mime_type = self._validate_cover_data(cover.data)
		# CoverWriter construit le nom, controle les collisions et ecrit l'image.
		output_path = self.cover_writer.save_cover(
			track=track,
			file_path=file_path,
			cover=cover,
			mime_type=mime_type,
		)
		self.local_cover_cache[self._cache_key(file_path)] = cover
		return output_path
