import time

from library.models.album import Album
from library.models.album_track_info import AlbumTrackInfo
from library.services.api.musicbrainz.musicbrainz_client import MusicBrainzClient
from library.services.api.musicbrainz.musicbrainz_release_selector import (
	MusicBrainzReleaseSelector,
)
from library.services.common.text_utils import TextUtils


class MusicBrainzService:
	"""
	@brief Orchestre la recherche et la construction des albums MusicBrainz.

	Le service définit la stratégie métier et délègue les appels HTTP à
	MusicBrainzClient ainsi que le choix d'une release au sélecteur spécialisé.
	"""

	BASE_URL = MusicBrainzClient.BASE_URL
	DEFAULT_TIMEOUT = MusicBrainzClient.DEFAULT_TIMEOUT

	def __init__(self, session=None, timeout=DEFAULT_TIMEOUT, client=None):
		"""
		@brief Initialise le service MusicBrainz.

		@param session Session HTTP transmise au client, ou None.
		@type session requests.Session ou None
		@param timeout Délai maximal d'une requête en secondes.
		@type timeout float
		@param client Client MusicBrainz injecté, ou None pour le client réel.
		@type client MusicBrainzClient ou None
		"""
		# time.sleep reste injecte depuis ce module pour conserver des tests rapides.
		if client is None:
			client = MusicBrainzClient(
				session=session,
				timeout=timeout,
				# La lambda utilise aussi un time.sleep remplace apres l'initialisation.
				sleep_function=lambda delay: time.sleep(delay),
			)
		self.client = client

	@staticmethod
	def _escape_query_value(value):
		"""@brief Protège les caractères réservés dans une recherche MusicBrainz."""
		# Les antislashs sont echappes avant les guillemets de la requete.
		return value.replace("\\", "\\\\").replace('"', '\\"')

	@staticmethod
	def _duration_seconds(track):
		"""@brief Convertit la durée MusicBrainz de millisecondes en secondes."""
		length = track.get("length")
		# La duree peut se trouver dans la piste ou dans son enregistrement.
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
			# position represente le numero du disque dans la release.
			disc_number = medium.get("position")
			medium_tracks = medium.get("tracks")
			if not isinstance(medium_tracks, list):
				continue

			# Une release peut contenir plusieurs disques et plusieurs pistes.
			for track in medium_tracks:
				if not isinstance(track, dict):
					continue
				recording = track.get("recording")
				if not isinstance(recording, dict):
					recording = {}
				# Le titre de la piste est prefere a celui de l'enregistrement.
				title = TextUtils.clean_optional_text(track.get("title"))
				if title is None:
					title = TextUtils.clean_optional_text(recording.get("title"))
				if title is None:
					continue
				track_artist = MusicBrainzReleaseSelector.artist_name(track)
				if track_artist is None:
					# L'artiste de l'album complete une piste sans credit propre.
					track_artist = MusicBrainzReleaseSelector.artist_name(
						recording,
						album_artist,
					)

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
		artist = TextUtils.clean_required_text(artist, "artiste")
		album_title = TextUtils.clean_required_text(album_title, "album")
		escaped_album = self._escape_query_value(album_title)
		escaped_artist = self._escape_query_value(artist)

		# Les guillemets demandent d'abord une recherche exacte a MusicBrainz.
		exact_query = (
			f'release:"{escaped_album}" '
			f'AND artist:"{escaped_artist}"'
		)
		releases = self.client.search_releases(exact_query)
		try:
			selected_release = MusicBrainzReleaseSelector.select_release(
				releases,
				artist,
				album_title,
			)
		except ValueError:
			# Le repli accepte les variantes controlees comme les editions deluxe.
			broad_query = (
				f"release:({escaped_album}) "
				f"AND artist:({escaped_artist})"
			)
			broad_releases = self.client.search_releases(broad_query)
			selected_release = MusicBrainzReleaseSelector.select_release(
				broad_releases,
				artist,
				album_title,
			)

		release_id = TextUtils.clean_optional_text(selected_release.get("id"))
		if release_id is None:
			raise ValueError("La release MusicBrainz ne possède aucun identifiant.")

		# Le client charge les pistes completes apres la selection de la release.
		release = self.client.get_release(release_id)
		album_artist = MusicBrainzReleaseSelector.artist_name(release, artist)
		return Album(
			title=TextUtils.clean_optional_text(release.get("title")) or album_title,
			artist=album_artist,
			musicbrainz_id=release_id,
			release_date=TextUtils.clean_optional_text(release.get("date")),
			country=TextUtils.clean_optional_text(release.get("country")),
			status=TextUtils.clean_optional_text(release.get("status")),
			barcode=TextUtils.clean_optional_text(release.get("barcode")),
			tracks=self._build_tracks(release, album_artist),
		)
