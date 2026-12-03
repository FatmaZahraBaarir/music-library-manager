from library.services.common.music_matching import MusicMatching


class LyricsCandidateSelector:
	"""@brief Sélectionne un résultat LRCLIB sans conserver d'état."""

	@staticmethod
	def _text_or_empty(value):
		"""@brief Retourne une chaîne nettoyée pour une comparaison."""
		if not isinstance(value, str):
			return ""
		return value.strip()

	@staticmethod
	def _normalized_duration(value):
		"""@brief Convertit une durée distante en secondes si possible."""
		if isinstance(value, bool):
			return None
		try:
			duration = int(round(float(value)))
		except (TypeError, ValueError):
			return None
		return duration if duration >= 0 else None

	@staticmethod
	def _candidate_rank(candidate, title, artist, album_title, duration):
		"""@brief Classe un résultat LRCLIB et refuse les résultats douteux."""
		if not isinstance(candidate, dict) or candidate.get("instrumental") is True:
			return None
		if not candidate.get("plainLyrics") and not candidate.get("syncedLyrics"):
			return None

		candidate_title = LyricsCandidateSelector._text_or_empty(
			candidate.get("trackName")
		)
		candidate_artist = LyricsCandidateSelector._text_or_empty(
			candidate.get("artistName")
		)
		if not candidate_title or not candidate_artist:
			return None

		title_similarity = MusicMatching.text_similarity(title, candidate_title)
		artist_similarity = MusicMatching.text_similarity(artist, candidate_artist)
		base_title_equal = (
			MusicMatching.base_track_title(title)
			== MusicMatching.base_track_title(candidate_title)
		)
		if not base_title_equal and title_similarity < 0.84:
			return None
		if artist_similarity < 0.85:
			return None

		candidate_album = LyricsCandidateSelector._text_or_empty(
			candidate.get("albumName")
		)
		album_equal = False
		album_similarity = 0.0
		if album_title and candidate_album:
			album_equal = (
				MusicMatching.normalize_music_text(album_title)
				== MusicMatching.normalize_music_text(candidate_album)
			)
			album_similarity = MusicMatching.text_similarity(
				album_title,
				candidate_album,
			)

		candidate_duration = LyricsCandidateSelector._normalized_duration(
			candidate.get("duration")
		)
		duration_close = False
		if duration is not None and candidate_duration is not None:
			duration_close = abs(duration - candidate_duration) <= 3

		return (
			base_title_equal,
			MusicMatching.normalize_music_text(artist)
			== MusicMatching.normalize_music_text(candidate_artist),
			album_equal,
			duration_close,
			title_similarity,
			artist_similarity,
			album_similarity,
		)

	@staticmethod
	def select_candidate(candidates, title, artist, album_title, duration):
		"""@brief Retourne le meilleur résultat LRCLIB suffisamment fiable."""
		ranked_candidates = []
		for candidate in candidates:
			rank = LyricsCandidateSelector._candidate_rank(
				candidate,
				title,
				artist,
				album_title,
				duration,
			)
			if rank is not None:
				ranked_candidates.append((rank, candidate))
		if not ranked_candidates:
			return None
		return max(ranked_candidates, key=lambda item: item[0])[1]
