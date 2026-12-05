import sys
import unittest
from pathlib import Path


SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.models.album import Album
from library.models.album_track_info import AlbumTrackInfo
from library.models.metadata import Metadata
from library.models.track import AudioFormat, Track


class AlbumModelsTests(unittest.TestCase):
	"""@brief Vérifie les modèles d'album et leur relation avec Track."""

	def test_local_track_holds_album_instead_of_cover(self):
		"""@brief Vérifie la relation facultative entre Track et Album."""
		album = Album(title="Album", artist="Artist")
		track = Track(
			file_path=Path("song.mp3"),
			format=AudioFormat.MP3,
			metadata=Metadata(artist="Artist", album_title="Album"),
			album=album,
		)

		self.assertIs(track.album, album)
		self.assertFalse(hasattr(track, "cover"))


if __name__ == "__main__":
	unittest.main(verbosity=2)
