import time

import requests

from library.services.common.http_utils import retry_delay


class MusicBrainzClient:
	"""@brief Exécute les appels HTTP vers MusicBrainz."""

	BASE_URL = "https://musicbrainz.org/ws/2"
	DEFAULT_TIMEOUT = 10
	MINIMUM_REQUEST_INTERVAL = 1.0
	RETRY_STATUS_CODES = (429, 503)
	USER_AGENT = (
		"MusicLibraryManager/1.0 "
		"(https://github.com/FatmaZahraBaarir/music-library-manager)"
	)

	def __init__(
		self,
		session=None,
		timeout=DEFAULT_TIMEOUT,
		sleep_function=None,
		clock_function=None,
	):
		"""
		@brief Initialise le client MusicBrainz.

		@param session Session HTTP, ou None pour une session requests réelle.
		@type session requests.Session ou None
		@param timeout Délai maximal d'une requête en secondes.
		@type timeout float
		@param sleep_function Fonction d'attente injectée pour les tests.
		@type sleep_function callable ou None
		@param clock_function Horloge monotone injectée pour les tests.
		@type clock_function callable ou None
		"""
		self.session = requests.Session() if session is None else session
		self.timeout = timeout
		self.sleep_function = time.sleep if sleep_function is None else sleep_function
		self.clock_function = time.monotonic if clock_function is None else clock_function
		self.last_request_time = None

	def _wait_for_rate_limit(self):
		"""@brief Attend si nécessaire avant le prochain appel MusicBrainz."""
		if self.last_request_time is None:
			return

		# MusicBrainz autorise au maximum une requete par seconde.
		elapsed = self.clock_function() - self.last_request_time
		remaining = self.MINIMUM_REQUEST_INTERVAL - elapsed
		if remaining > 0:
			self.sleep_function(remaining)

	def _request_json(self, url, params):
		"""@brief Exécute une requête JSON avec une seule nouvelle tentative."""
		last_error = None

		for attempt in range(2):
			# La limite est appliquee avant chaque tentative, meme apres une erreur.
			self._wait_for_rate_limit()
			self.last_request_time = self.clock_function()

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
					self.sleep_function(self.DEFAULT_TIMEOUT)
					continue
				break

			if response.status_code in self.RETRY_STATUS_CODES and attempt == 0:
				self.sleep_function(retry_delay(response))
				continue

			try:
				response.raise_for_status()
				data = response.json()
			except (requests.RequestException, ValueError) as error:
				last_error = error
				break

			if not isinstance(data, dict):
				raise ValueError("MusicBrainz a renvoyé une réponse invalide.")
			return data

		raise ValueError(
			f"Impossible de contacter MusicBrainz ({type(last_error).__name__}) : {last_error}"
		) from last_error

	def search_releases(self, query):
		"""@brief Recherche les releases correspondant à une requête."""
		data = self._request_json(
			f"{self.BASE_URL}/release/",
			{"query": query, "fmt": "json", "limit": 25},
		)
		releases = data.get("releases")
		if not isinstance(releases, list):
			raise ValueError("MusicBrainz a renvoyé une réponse invalide.")
		return releases

	def get_release(self, release_id):
		"""@brief Récupère les pistes et les crédits d'une release."""
		return self._request_json(
			f"{self.BASE_URL}/release/{release_id}",
			{"inc": "recordings+artist-credits", "fmt": "json"},
		)
