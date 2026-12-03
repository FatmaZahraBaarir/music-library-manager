from library.services.common.music_matching import MusicMatching


class MusicBrainzReleaseSelector:
	"""@brief Sélectionne une release MusicBrainz sans conserver d'état."""

	@staticmethod
	def first_text(value):
		"""@brief Retourne une chaîne nettoyée ou None."""
		if value is None:
			return None
		text = str(value).strip()
		return text if text else None

	@staticmethod
	def artist_name(data, default=None):
		"""@brief Extrait le crédit artiste d'une réponse MusicBrainz."""
		artist_credit = data.get("artist-credit") if isinstance(data, dict) else None
		if isinstance(artist_credit, list):
			names = []
			for credit in artist_credit:
				if not isinstance(credit, dict):
					continue
				name = credit.get("name")
				if name is None and isinstance(credit.get("artist"), dict):
					name = credit["artist"].get("name")
				if name:
					names.append(str(name).strip())
			return " & ".join(name for name in names if name) or default

		phrase = data.get("artist-credit-phrase") if isinstance(data, dict) else None
		return MusicBrainzReleaseSelector.first_text(phrase) or default

	@staticmethod
	def _release_score(release):
		"""@brief Convertit le score de recherche MusicBrainz en nombre."""
		try:
			return float(release.get("score", 0))
		except (TypeError, ValueError):
			return 0.0

	@staticmethod
	def _is_exact_official_release(release, artist, album_title):
		"""@brief Vérifie l'identité exacte d'une édition officielle."""
		if not isinstance(release, dict):
			return False
		release_title = MusicBrainzReleaseSelector.first_text(release.get("title"))
		release_artist = MusicBrainzReleaseSelector.artist_name(release)
		status = MusicBrainzReleaseSelector.first_text(release.get("status"))
		return (
			release_title is not None
			and release_artist is not None
			and status is not None
			and release_title.casefold() == album_title.casefold()
			and release_artist.casefold() == artist.casefold()
			and status.casefold() == "official"
		)

	@staticmethod
	def _relaxed_release_rank(release, artist, album_title):
		"""@brief Classe une édition officielle proche des métadonnées locales."""
		if not isinstance(release, dict):
			return None
		status = MusicBrainzReleaseSelector.first_text(release.get("status"))
		release_title = MusicBrainzReleaseSelector.first_text(release.get("title"))
		release_artist = MusicBrainzReleaseSelector.artist_name(release)
		if (
			status is None
			or status.casefold() != "official"
			or release_title is None
			or release_artist is None
		):
			return None

		title_similarity = MusicMatching.text_similarity(album_title, release_title)
		artist_similarity = MusicMatching.text_similarity(artist, release_artist)
		base_title_equal = (
			MusicMatching.base_album_title(album_title)
			== MusicMatching.base_album_title(release_title)
		)
		if not base_title_equal and title_similarity < 0.82:
			return None
		if artist_similarity < 0.85:
			return None
		return (
			base_title_equal,
			MusicMatching.normalize_music_text(artist)
			== MusicMatching.normalize_music_text(release_artist),
			title_similarity,
			artist_similarity,
			MusicBrainzReleaseSelector._release_score(release),
		)

	@staticmethod
	def select_release(releases, artist, album_title):
		"""@brief Préfère une édition exacte puis accepte un résultat proche."""
		exact_releases = [
			release
			for release in releases
			if MusicBrainzReleaseSelector._is_exact_official_release(
				release,
				artist,
				album_title,
			)
		]
		if exact_releases:
			return max(
				exact_releases,
				key=MusicBrainzReleaseSelector._release_score,
			)

		ranked_releases = []
		for release in releases:
			rank = MusicBrainzReleaseSelector._relaxed_release_rank(
				release,
				artist,
				album_title,
			)
			if rank is not None:
				ranked_releases.append((rank, release))
		if not ranked_releases:
			raise ValueError("Aucun album officiel correspondant n'a été trouvé.")
		return max(ranked_releases, key=lambda item: item[0])[1]
