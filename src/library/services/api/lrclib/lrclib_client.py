import time

import requests

from library.services.common.http_utils import retry_delay


class LrclibClient:
	"""@brief Exécute les appels HTTP vers LRCLIB."""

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
		# Les dependances peuvent etre remplacees pour simuler le reseau en test.
		self.session = requests.Session() if session is None else session
		self.timeout = timeout
		self.sleep_function = time.sleep if sleep_function is None else sleep_function

	def _request(self, url, params):
		"""@brief Exécute une requête JSON avec une seule nouvelle tentative."""
		last_error = None

		# Deux passages signifient une requete initiale et une seule nouvelle tentative.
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
				# Une erreur reseau temporaire autorise une seule nouvelle tentative.
				if attempt == 0:
					self.sleep_function(1.0)
					continue
				break

			if response.status_code == 404:
				return None
			# Les erreurs de surcharge utilisent le delai conseille par le serveur.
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

	def get_record(self, params):
		"""@brief Récupère un résultat précis avec le point d'accès get."""
		data = self._request(self.GET_URL, params)
		if data is not None and not isinstance(data, dict):
			raise ValueError("LRCLIB a renvoyé une réponse invalide.")
		return data

	def search_records(self, params):
		"""@brief Récupère une liste de candidats avec le point d'accès search."""
		data = self._request(self.SEARCH_URL, params)
		if data is not None and not isinstance(data, list):
			raise ValueError("LRCLIB a renvoyé une réponse invalide.")
		return data
