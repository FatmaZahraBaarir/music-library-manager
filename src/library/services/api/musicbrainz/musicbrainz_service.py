import time

import requests

from library.models.album import Album
from library.models.album_track_info import AlbumTrackInfo
from library.services.common.musicbrainz_release_selector import (
	MusicBrainzReleaseSelector,
)
from library.services.common.http_utils import retry_delay
from library.services.common.text_validation import normalize_required_text


class MusicBrainzService:
	"""
	@brief Recherche les informations d'une release avec l'API MusicBrainz.

	Le service respecte la limite publique d'une requête par seconde et utilise
	un User-Agent qui identifie le projet.
	"""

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
	):
		"""
		@brief Initialise le client MusicBrainz.

		@param session Session HTTP, ou None pour une session requests réelle.
		@type session requests.Session ou None
		@param timeout Délai maximal d'une requête en secondes.
		@type timeout float
		"""
		self.session = requests.Session() if session is None else session
		self.timeout = timeout
		self.last_request_time = None

	@staticmethod
	def _escape_query_value(value):
		"""@brief Protège les caractères réservés dans une recherche MusicBrainz."""
		return value.replace("\\", "\\\\").replace('"', '\\"')


	def _wait_for_rate_limit(self):
		"""@brief Attend si nécessaire avant le prochain appel MusicBrainz."""
		if self.last_request_time is None:
			return

		elapsed = time.monotonic() - self.last_request_time
		remaining = self.MINIMUM_REQUEST_INTERVAL - elapsed
		if remaining > 0:
			time.sleep(remaining)

	def _request_json(self, url, params):
		"""
		@brief Exécute une requête JSON avec une seule nouvelle tentative.

		@raise ValueError Si MusicBrainz reste inaccessible ou répond mal.
		"""
		last_error = None

		for attempt in range(2):
			self._wait_for_rate_limit()
			self.last_request_time = time.monotonic()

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
					time.sleep(self.DEFAULT_TIMEOUT)
					continue
				break

			if response.status_code in self.RETRY_STATUS_CODES and attempt == 0:
				time.sleep(retry_delay(response))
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

	def _search_releases(self, query):
		"""@brief Exécute une recherche MusicBrainz et valide sa liste."""
		search_data = self._request_json(
			f"{self.BASE_URL}/release/",
			{"query": query, "fmt": "json", "limit": 25},
		)
		releases = search_data.get("releases")
		if not isinstance(releases, list):
			raise ValueError("MusicBrainz a renvoyé une réponse invalide.")
		return releases

	@staticmethod
	def _duration_seconds(track):
		"""@brief Convertit la durée MusicBrainz de millisecondes en secondes."""
		length = track.get("length")
		if length is None and isinstance(track.get("recording"), dict):
			length = track["recording"].get("length")
		try:
			return float(length) / 1000 if length is not None else None
		except (TypeError, ValueError):
			return None

	def _build_tracks(self, release, album_artist):
		"""@brief Construit les pistes de tous les disques d'une release."""
		tracks = []
		media = release.get("media")
		if not isinstance(media, list):
			raise ValueError("MusicBrainz n'a renvoyé aucune liste de pistes.")

		for medium in media:
			if not isinstance(medium, dict):
				continue
			disc_number = medium.get("position")
			medium_tracks = medium.get("tracks")
			if not isinstance(medium_tracks, list):
				continue

			for track in medium_tracks:
				if not isinstance(track, dict):
					continue
				recording = track.get("recording")
				if not isinstance(recording, dict):
					recording = {}
				title = MusicBrainzReleaseSelector.first_text(track.get("title"))
				if title is None:
					title = MusicBrainzReleaseSelector.first_text(recording.get("title"))
				if title is None:
					continue
				track_artist = MusicBrainzReleaseSelector.artist_name(track)
				if track_artist is None:
					track_artist = MusicBrainzReleaseSelector.artist_name(recording, album_artist)

				tracks.append(
					AlbumTrackInfo(
						title=title,
						artist=track_artist,
						disc_number=disc_number,
						position=track.get("position"),
						duration_seconds=self._duration_seconds(track),
					)
				)

		if not tracks:
			raise ValueError("MusicBrainz n'a renvoyé aucune piste exploitable.")
		return tracks

	def search_album(self, artist, album_title):
		"""
		@brief Recherche une édition officielle et construit son album.

		@param artist Artiste principal recherché.
		@type artist str
		@param album_title Titre exact de l'album recherché.
		@type album_title str
		@return Album complet sans les paroles.
		@rtype Album
		@raise ValueError Si les paramètres, le réseau ou la réponse sont invalides.
		"""
		artist = normalize_required_text(artist, "artiste")
		album_title = normalize_required_text(album_title, "album")
		escaped_album = self._escape_query_value(album_title)
		escaped_artist = self._escape_query_value(artist)
		exact_query = (
			f'release:"{escaped_album}" '
			f'AND artist:"{escaped_artist}"'
		)
		releases = self._search_releases(exact_query)
		try:
			selected_release = MusicBrainzReleaseSelector.select_release(
				releases,
				artist,
				album_title,
			)
		except ValueError:
			broad_query = (
				f"release:({escaped_album}) "
				f"AND artist:({escaped_artist})"
			)
			broad_releases = self._search_releases(broad_query)
			selected_release = MusicBrainzReleaseSelector.select_release(
				broad_releases,
				artist,
				album_title,
			)
		release_id = MusicBrainzReleaseSelector.first_text(selected_release.get("id"))
		if release_id is None:
			raise ValueError("La release MusicBrainz ne possède aucun identifiant.")

		release = self._request_json(
			f"{self.BASE_URL}/release/{release_id}",
			{"inc": "recordings+artist-credits", "fmt": "json"},
		)
		album_artist = MusicBrainzReleaseSelector.artist_name(release, artist)
		return Album(
			title=MusicBrainzReleaseSelector.first_text(release.get("title")) or album_title,
			artist=album_artist,
			musicbrainz_id=release_id,
			release_date=MusicBrainzReleaseSelector.first_text(release.get("date")),
			country=MusicBrainzReleaseSelector.first_text(release.get("country")),
			status=MusicBrainzReleaseSelector.first_text(release.get("status")),
			barcode=MusicBrainzReleaseSelector.first_text(release.get("barcode")),
			tracks=self._build_tracks(release, album_artist),
		)
