import sys
import unittest
from pathlib import Path


SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.services.common.music_matching import MusicMatching


class MusicMatchingTests(unittest.TestCase):
	"""@brief Vérifie la normalisation souple des textes musicaux."""

	def test_normalization_ignores_case_accents_and_punctuation(self):
		self.assertEqual(
			MusicMatching.normalize_music_text("  Beyoncé: Déjà Vu! "),
			"beyonce deja vu",
		)

	def test_album_base_title_removes_regex_edition_suffixes(self):
		cases = {
			"25 (Deluxe Edition)": "25",
			"Album [Expanded Version]": "album",
			"Album - Remastered": "album",
			"Album: 2011 Remaster": "album",
			"Album Deluxe Edition": "album",
			"Album 2011 Remaster": "album",
			"Album (10th Anniversary Edition)": "album",
			"Album (Bonus Tracks)": "album",
		}
		for title, expected in cases.items():
			with self.subTest(title=title):
				self.assertEqual(MusicMatching.base_album_title(title), expected)

	def test_album_base_title_keeps_meaningful_text(self):
		self.assertEqual(MusicMatching.base_album_title("Live at Wembley"), "live at wembley")
		self.assertEqual(MusicMatching.base_album_title("Songs (From the North)"), "songs from the north")
		self.assertEqual(MusicMatching.base_album_title("The Special"), "the special")

	def test_track_base_title_removes_a_known_version_suffix(self):
		self.assertEqual(MusicMatching.base_track_title("Hello - Remastered"), "hello")
		self.assertEqual(MusicMatching.base_track_title("Feather"), "feather")

	def test_similarity_is_high_for_minor_punctuation_changes(self):
		self.assertGreater(
			MusicMatching.text_similarity("Random Access Memories", "Random Access Memories!"),
			0.95,
		)


if __name__ == "__main__":
	unittest.main(verbosity=2)
