from library.services.common.music_matching import MusicMatching
from library.services.common.text_utils import TextUtils


class LyricsCandidateSelector:
	"""@brief Sélectionne un résultat LRCLIB sans conserver d'état."""

	TITLE_SIMILARITY_THRESHOLD = 0.80
	ARTIST_SIMILARITY_THRESHOLD = 0.90
	MAX_DURATION_DIFFERENCE_SECONDS = 10

	@staticmethod
	def _normalized_duration(value):
		"""@brief Convertit une durée distante en secondes si possible."""
		# bool est un sous-type de int en Python mais ne represente pas une duree.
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
		# Ecarte les resultats inutilisables avant de calculer leur score.
		if not isinstance(candidate, dict) or candidate.get("instrumental") is True:
			return None
		# Un resultat sans aucun texte de paroles ne peut pas etre retenu.
		if not candidate.get("plainLyrics") and not candidate.get("syncedLyrics"):
			return None

		candidate_title = (
			TextUtils.clean_optional_text(candidate.get("trackName")) or ""
		)
		candidate_artist = (
			TextUtils.clean_optional_text(candidate.get("artistName")) or ""
		)
		# Le titre et l'artiste sont obligatoires pour eviter une fausse correspondance.
		if not candidate_title or not candidate_artist:
			return None

		# Les textes normalises servent uniquement a comparer les resultats.
		title_similarity = MusicMatching.text_similarity(title, candidate_title)
		artist_similarity = MusicMatching.text_similarity(artist, candidate_artist)
		# Le titre de base ignore une mention comme remastered ou radio edit.
		base_title_equal = (
			MusicMatching.base_track_title(title)
			== MusicMatching.base_track_title(candidate_title)
		)
		if (
			not base_title_equal
			and title_similarity
			< LyricsCandidateSelector.TITLE_SIMILARITY_THRESHOLD
		):
			return None
		# Un artiste trop different rend le resultat douteux meme si le titre est bon.
		if artist_similarity < LyricsCandidateSelector.ARTIST_SIMILARITY_THRESHOLD:
			return None

		candidate_album = (
			TextUtils.clean_optional_text(candidate.get("albumName")) or ""
		)
		# L'album et la duree ameliorent le rang sans etre obligatoires.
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

		# Une duree proche departage les versions d'une meme chanson.
		candidate_duration = LyricsCandidateSelector._normalized_duration(
			candidate.get("duration")
		)
		duration_close = False
		if duration is not None and candidate_duration is not None:
			duration_close = (
				abs(duration - candidate_duration)
				<= LyricsCandidateSelector.MAX_DURATION_DIFFERENCE_SECONDS
			)

		# Les criteres les plus importants sont places en premier dans le tuple.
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
		# Associe chaque resultat valide a son rang pour choisir le meilleur.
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
		# max compare les tuples de gauche a droite selon les priorites definies.
		return max(ranked_candidates, key=lambda item: item[0])[1]
