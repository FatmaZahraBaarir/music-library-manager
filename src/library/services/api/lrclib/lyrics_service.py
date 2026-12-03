import time

import requests

from library.services.common.http_utils import retry_delay
from library.services.common.lyrics_candidate_selector import LyricsCandidateSelector
from library.services.common.music_matching import MusicMatching
from library.services.common.text_validation import normalize_required_text


class LyricsService:
	"""
	@brief Recherche les paroles d'une piste avec l'API LRCLIB.
	"""

	GET_URL = "https://lrclib.net/api/get"
	SEARCH_URL = "https://lrclib.net/api/search"
	DEFAULT_TIMEOUT = 10
	RETRY_STATUS_CODES = (429, 503)
	USER_AGENT = (
		"MusicLibraryManager/1.0 "
		"(https://github.com/FatmaZahraBaarir/music-library-manager)"
	)

	def __init__(self, session=None, timeout=DEFAULT_TIMEOUT, sleep_function=None):
		"""
		@brief Initialise le client LRCLIB.

		@param session Session HTTP, ou None pour une session requests réelle.
		@type session requests.Session ou None
		@param timeout Délai maximal d'une requête en secondes.
		@type timeout float
		@param sleep_function Fonction d'attente injectée pour les tests.
		@type sleep_function callable ou None
		"""
		self.session = requests.Session() if session is None else session
		self.timeout = timeout
		self.sleep_function = time.sleep if sleep_function is None else sleep_function

	@staticmethod
	def _optional_lyrics(value):
		"""@brief Nettoie une valeur de paroles facultative."""
		if not isinstance(value, str):
			return None
		lyrics = value.strip()
		return lyrics if lyrics else None

	@staticmethod
	def _lyrics_from_record(data):
		"""@brief Extrait les paroles utilisables d'un résultat LRCLIB."""
		if not isinstance(data, dict) or data.get("instrumental") is True:
			return None
		plain_lyrics = LyricsService._optional_lyrics(data.get("plainLyrics"))
		if plain_lyrics is not None:
			return plain_lyrics
		return LyricsService._optional_lyrics(data.get("syncedLyrics"))

	def _request(self, url, params):
		"""@brief Exécute un appel LRCLIB avec une seule nouvelle tentative."""
		last_error = None

		for attempt in range(2):
			try:
				response = self.session.get(
					url,
					params=params,
					headers={"User-Agent": self.USER_AGENT},
					timeout=self.timeout,
				)
			except requests.RequestException as error:
				last_error = error
				if attempt == 0:
					self.sleep_function(1.0)
					continue
				break

			if response.status_code == 404:
				return None
			if response.status_code in self.RETRY_STATUS_CODES and attempt == 0:
				self.sleep_function(retry_delay(response))
				continue

			try:
				response.raise_for_status()
				data = response.json()
			except (requests.RequestException, ValueError) as error:
				last_error = error
				break

			if not isinstance(data, (dict, list)):
				raise ValueError("LRCLIB a renvoyé une réponse invalide.")
			return data

		raise ValueError("Impossible de contacter LRCLIB.") from last_error

	@staticmethod
	def _duration_value(duration_seconds):
		"""@brief Convertit une durée valide en secondes entières."""
		if duration_seconds is None:
			return None
		try:
			duration = int(round(float(duration_seconds)))
		except (TypeError, ValueError):
			return None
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
		title = normalize_required_text(title, "titre")
		artist = normalize_required_text(artist, "artiste")
		album_title = normalize_required_text(album_title, "album")
		duration = self._duration_value(duration_seconds)
		base_params = {
			"track_name": title,
			"artist_name": artist,
			"album_name": album_title,
		}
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
			data = self._request(self.GET_URL, params)
			if data is None:
				continue
			if not isinstance(data, dict):
				raise ValueError("LRCLIB a renvoyé une réponse invalide.")
			lyrics = self._lyrics_from_record(data)
			if lyrics is not None or data.get("instrumental") is True:
				return lyrics

		candidates = self._request(
			self.SEARCH_URL,
			{
				"track_name": title,
				"artist_name": artist,
			},
		)
		if candidates is None:
			return None
		if not isinstance(candidates, list):
			raise ValueError("LRCLIB a renvoyé une réponse invalide.")
		candidate = LyricsCandidateSelector.select_candidate(
			candidates,
			title,
			artist,
			album_title,
			duration,
		)
		base_title = MusicMatching.base_track_title(title)
		if (
			candidate is None
			and base_title
			and base_title != MusicMatching.normalize_music_text(title)
		):
			base_candidates = self._request(
				self.SEARCH_URL,
				{
					"track_name": base_title,
					"artist_name": artist,
				},
			)
			if base_candidates is not None:
				if not isinstance(base_candidates, list):
					raise ValueError("LRCLIB a renvoyé une réponse invalide.")
				candidate = LyricsCandidateSelector.select_candidate(
					base_candidates,
					title,
					artist,
					album_title,
					duration,
				)
		return self._lyrics_from_record(candidate)
