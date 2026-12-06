import re
import unicodedata
from difflib import SequenceMatcher


class MusicMatching:
	"""@brief Regroupe les comparaisons musicales sans conserver d'état."""

	ALBUM_EDITION_MARKERS = (
		"deluxe",
		"expanded",
		"remaster",
		"anniversary",
		"special edition",
		"collector",
		"bonus track",
	)

	TRACK_VERSION_MARKERS = (
		"remastered",
		"remaster",
		"radio edit",
		"album version",
		"single version",
		"bonus track",
		"featuring",
		"feat",
	)

	@staticmethod
	def _text_without_accents(value):
		"""@brief Retire la casse et les accents en conservant la ponctuation."""
		# Une valeur non textuelle devient une chaine vide pour simplifier les appels.
		if not isinstance(value, str):
			return ""
		# NFKD separe les lettres de leurs marques d'accentuation.
		normalized = unicodedata.normalize("NFKD", value.casefold())
		return "".join(
			character
			for character in normalized
			if not unicodedata.combining(character)
		)

	@staticmethod
	def normalize_music_text(value):
		"""
		@brief Normalise un texte musical pour une comparaison tolérante.

		@param value Texte à normaliser.
		@type value str ou autre
		@return Texte sans casse, accents ni ponctuation superflue.
		@rtype str
		"""
		# La ponctuation devient un espace pour conserver la separation des mots.
		without_accents = MusicMatching._text_without_accents(value)
		without_punctuation = re.sub(r"[^\w]+", " ", without_accents)
		return " ".join(without_punctuation.split())

	@staticmethod
	def _text_before_marker(value, markers):
		"""@brief Retire seulement un suffixe de version connu."""
		normalized = MusicMatching.normalize_music_text(value)
		# Le premier marqueur reconnu indique le debut du suffixe a retirer.
		for marker in markers:
			match = re.search(rf"\s{re.escape(marker)}(?:\s|$)", normalized)
			if match is not None:
				return normalized[:match.start()].strip()
		return normalized

	@staticmethod
	def album_titles_match(first_title, second_title):
		"""@brief Vérifie si deux titres représentent des éditions du même album."""
		first = MusicMatching.normalize_music_text(first_title)
		second = MusicMatching.normalize_music_text(second_title)
		if not first or not second:
			return False
		if first == second:
			return True

		# Le titre le plus long doit commencer par le titre de base complet.
		if second.startswith(first + " "):
			suffix = second[len(first):].strip()
		elif first.startswith(second + " "):
			suffix = first[len(second):].strip()
		else:
			return False

		# La partie restante doit indiquer une édition connue.
		return any(
			marker in suffix
			for marker in MusicMatching.ALBUM_EDITION_MARKERS
		)

	@staticmethod
	def base_track_title(value):
		"""@brief Retourne le titre de piste sans suffixe de version connu."""
		return MusicMatching._text_before_marker(
			value,
			MusicMatching.TRACK_VERSION_MARKERS,
		)

	@staticmethod
	def text_similarity(first, second):
		"""@brief Mesure la proximité de deux textes déjà ou non normalisés."""
		first_text = MusicMatching.normalize_music_text(first)
		second_text = MusicMatching.normalize_music_text(second)
		if not first_text or not second_text:
			return 0.0
		# SequenceMatcher renvoie une valeur comprise entre zero et un.
		return SequenceMatcher(None, first_text, second_text).ratio()
