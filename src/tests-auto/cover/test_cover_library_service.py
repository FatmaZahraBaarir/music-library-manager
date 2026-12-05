import sys
import unittest
from pathlib import Path

SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.models.album import Album
from library.models.cover import Cover
from library.models.metadata import Metadata
from library.models.track import AudioFormat, Track
from library.services.library_service import LibraryService


class FakeAlbumService:
	"""@brief Simule la récupération d'un album distant."""

	def __init__(self):
		self.album = Album(
			"Album",
			"Artist",
			musicbrainz_id="release-id",
		)
		self.calls = []

	def get_album(self, artist, album_title):
		self.calls.append((artist, album_title))
		return self.album


class FakeCoverService:
	"""@brief Simule les opérations du service de pochettes."""

	def __init__(self, local_cover=None, remote_cover=None):
		self.local_cover = local_cover
		self.remote_cover = remote_cover
		self.local_calls = []
		self.download_calls = []
		self.save_calls = []
		self.save_error = None

	def find_local_cover(self, track):
		self.local_calls.append(track)
		return self.local_cover

	def download_cover(self, album):
		self.download_calls.append(album)
		return self.remote_cover

	def save_cover(self, track, cover):
		self.save_calls.append((track, cover, cover.is_validated))
		if self.save_error is not None:
			raise self.save_error
		return Path("cover.png")


class CoverLibraryServiceTests(unittest.TestCase):
	"""@brief Vérifie l'accès aux pochettes par la façade commune."""

	def _library_service(self, cover_service, album_service=None):
		return LibraryService(
			file_service=object(),
			metadata_service=object(),
			metadata_input_service=object(),
			xspf_service=object(),
			audio_service=object(),
			album_service=FakeAlbumService() if album_service is None else album_service,
			cover_service=cover_service,
		)

	@staticmethod
	def _track(album=None):
		return Track(
			Path("song.mp3"),
			AudioFormat.MP3,
			metadata=Metadata(
				artist="Artist",
				album_title="Album",
				year=2026,
			),
			album=album,
		)

	def test_downloads_a_candidate_only_after_album_lookup(self):
		"""@brief Utilise MusicBrainz seulement lorsqu'aucune image locale n'existe."""
		candidate = Cover(b"image", "image/png", is_validated=False)
		cover_service = FakeCoverService(remote_cover=candidate)
		album_service = FakeAlbumService()
		library_service = self._library_service(cover_service, album_service)
		track = self._track()

		result = library_service.find_cover_for_track(track)

		self.assertIs(result, candidate)
		self.assertEqual(album_service.calls, [("Artist", "Album")])
		self.assertIs(track.album, album_service.album)
		self.assertEqual(cover_service.download_calls, [album_service.album])
		self.assertIsNone(track.album.cover)


if __name__ == "__main__":
	unittest.main(verbosity=2)
