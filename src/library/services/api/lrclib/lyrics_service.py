from library.services.api.lrclib.lrclib_client import LrclibClient
from library.services.api.lrclib.lyrics_candidate_selector import LyricsCandidateSelector
from library.services.common.music_matching import MusicMatching
from library.services.common.text_utils import TextUtils


class LyricsService:
	"""
	@brief Orchestre la recherche progressive de paroles avec LRCLIB.

	Le service définit la stratégie de recherche et délègue les appels HTTP
	à LrclibClient ainsi que le classement à LyricsCandidateSelector.
	"""

	GET_URL = LrclibClient.GET_URL
	SEARCH_URL = LrclibClient.SEARCH_URL
	DEFAULT_TIMEOUT = LrclibClient.DEFAULT_TIMEOUT

	def __init__(
		self,
		session=None,
		timeout=DEFAULT_TIMEOUT,
		sleep_function=None,
		client=None,
	):
		"""
		@brief Initialise le service de paroles.

		@param session Session HTTP transmise au client, ou None.
		@type session requests.Session ou None
		@param timeout Délai maximal d'une requête en secondes.
		@type timeout float
		@param sleep_function Fonction d'attente injectée pour les tests.
		@type sleep_function callable ou None
		@param client Client LRCLIB injecté, ou None pour le client réel.
		@type client LrclibClient ou None
		"""
		# Le service construit le client reel seulement si aucun client n'est fourni.
		if client is None:
			client = LrclibClient(
				session=session,
				timeout=timeout,
				sleep_function=sleep_function,
			)
		self.client = client

	@staticmethod
	def _lyrics_from_record(data):
		"""@brief Extrait les paroles utilisables d'un résultat LRCLIB."""
		if not isinstance(data, dict) or data.get("instrumental") is True:
			return None
		# Les paroles simples sont plus lisibles que les paroles synchronisees.
		plain_lyrics = TextUtils.clean_optional_text(data.get("plainLyrics"))
		if plain_lyrics is not None:
			return plain_lyrics
		# Les paroles synchronisees restent un repli quand le texte simple manque.
		return TextUtils.clean_optional_text(data.get("syncedLyrics"))

	@staticmethod
	def _duration_value(duration_seconds):
		"""@brief Convertit une durée valide en secondes entières."""
		if duration_seconds is None:
			return None
		try:
			duration = int(round(float(duration_seconds)))
		except (TypeError, ValueError):
			return None
		# Une valeur hors de cette plage est ignoree au lieu de bloquer la recherche.
		return duration if 1 <= duration <= 3600 else None

	def get_lyrics(
		self,
		title,
		artist,
		album_title,
		duration_seconds=None,
	):
		"""
		@brief Recherche les paroles avec des replis progressivement plus souples.

		@param title Titre de la piste.
		@type title str
		@param artist Artiste de la piste.
		@type artist str
		@param album_title Titre de l'album.
		@type album_title str
		@param duration_seconds Durée en secondes, ou None.
		@type duration_seconds float ou None
		@return Paroles simples, synchronisées ou None.
		@rtype str ou None
		@raise ValueError Si les paramètres ou la réponse réseau sont invalides.
		"""
		title = TextUtils.clean_required_text(title, "titre")
		artist = TextUtils.clean_required_text(artist, "artiste")
		album_title = TextUtils.clean_required_text(album_title, "album")
		duration = self._duration_value(duration_seconds)
		base_params = {
			"track_name": title,
			"artist_name": artist,
			"album_name": album_title,
		}

		# Essaie les parametres les plus precis avant de retirer des contraintes.
		exact_requests = []
		if duration is not None:
			exact_requests.append({**base_params, "duration": duration})
		exact_requests.append(base_params)
		exact_requests.append(
			{
				"track_name": title,
				"artist_name": artist,
			}
		)

		for params in exact_requests:
			# Un resultat absent conduit a la tentative suivante sans erreur.
			data = self.client.get_record(params)
			if data is None:
				continue
			lyrics = self._lyrics_from_record(data)
			if lyrics is not None or data.get("instrumental") is True:
				return lyrics

		# La recherche large sert seulement si les requetes exactes ont echoue.
		search_params = {
			"track_name": title,
			"artist_name": artist,
		}
		candidates = self.client.search_records(search_params)
		if candidates is None:
			return None
		candidate = LyricsCandidateSelector.select_candidate(
			candidates,
			title,
			artist,
			album_title,
			duration,
		)

		base_title = MusicMatching.base_track_title(title)
		# Retente avec le titre de base pour ignorer une version connue.
		if (
			candidate is None
			and base_title
			and base_title != MusicMatching.normalize_music_text(title)
		):
			base_candidates = self.client.search_records(
				{
					"track_name": base_title,
					"artist_name": artist,
				}
			)
			if base_candidates is not None:
				candidate = LyricsCandidateSelector.select_candidate(
					base_candidates,
					title,
					artist,
					album_title,
					duration,
				)

		# candidate peut rester None si aucun resultat n'est assez fiable.
		return self._lyrics_from_record(candidate)
