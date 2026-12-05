from library.services.api.lrclib.lyrics_service import LyricsService
from library.services.api.musicbrainz.musicbrainz_service import MusicBrainzService
from library.services.common.text_utils import TextUtils


class AlbumService:
	"""
	@brief Orchestre la recherche d'un album et des paroles de ses pistes.
	"""

	def __init__(self, musicbrainz_service=None, lyrics_service=None):
		"""
		@brief Initialise le service et son cache mémoire.

		@param musicbrainz_service Service MusicBrainz injecté, ou None.
		@type musicbrainz_service MusicBrainzService ou None
		@param lyrics_service Service LRCLIB injecté, ou None.
		@type lyrics_service LyricsService ou None
		"""
		# Cree les services reels seulement si aucun service de test n'est fourni.
		if musicbrainz_service is None:
			musicbrainz_service = MusicBrainzService()
		if lyrics_service is None:
			lyrics_service = LyricsService()
		self.musicbrainz_service = musicbrainz_service
		self.lyrics_service = lyrics_service
		self.album_cache = {}

	@staticmethod
	def _cache_key(artist, album_title):
		"""@brief Construit une clé de cache à partir de textes déjà normalisés."""
		# casefold rend la cle independante des majuscules et minuscules.
		return (
			artist.casefold(),
			album_title.casefold(),
		)

	def get_album(self, artist, album_title):
		"""
		@brief Recherche un album et enrichit ses pistes avec leurs paroles.

		@param artist Artiste principal recherché.
		@type artist str
		@param album_title Titre de l'album recherché.
		@type album_title str
		@return Album enrichi, éventuellement avec des paroles absentes.
		@rtype Album
		@raise ValueError Si l'album ne peut pas être récupéré.
		"""
		artist = TextUtils.clean_required_text(artist, "artiste")
		album_title = TextUtils.clean_required_text(album_title, "album")
		key = self._cache_key(artist, album_title)
		# Reutilise un album deja charge pour eviter de rappeler les API.
		if key in self.album_cache:
			return self.album_cache[key]

		album = self.musicbrainz_service.search_album(artist, album_title)
		# Une absence de paroles ne doit pas bloquer la recuperation de l'album.
		for track in album.tracks:
			try:
				# Chaque piste utilise son artiste propre ou celui de l'album en repli.
				track.lyrics = self.lyrics_service.get_lyrics(
					title=track.title,
					artist=track.artist or album.artist,
					album_title=album.title,
					duration_seconds=track.duration_seconds,
				)
			except ValueError:
				track.lyrics = None

		# Le cache contient seulement un album complet et deja enrichi.
		self.album_cache[key] = album
		return album
