import sys
import unittest
from pathlib import Path

import requests

SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.services.cover.cover_art_archive_client import CoverArtArchiveClient


class FakeResponse:
	"""@brief Simule une réponse HTTP diffusée par morceaux."""

	def __init__(self, status_code=200, data=b"image", headers=None, url=None):
		self.status_code = status_code
		self.data = data
		self.headers = {} if headers is None else headers
		self.url = url or "https://archive.example/final-cover"

	def raise_for_status(self):
		if self.status_code >= 400:
			raise requests.HTTPError(f"HTTP {self.status_code}")

	def iter_content(self, chunk_size):
		for position in range(0, len(self.data), chunk_size):
			yield self.data[position:position + chunk_size]


class FakeSession:
	"""@brief Retourne des réponses ou erreurs préparées."""

	def __init__(self, results):
		self.results = list(results)
		self.calls = []

	def get(self, url, **kwargs):
		self.calls.append((url, kwargs))
		result = self.results.pop(0)
		if isinstance(result, Exception):
			raise result
		return result


class CoverArtArchiveClientTests(unittest.TestCase):
	"""@brief Vérifie les requêtes effectuées vers Cover Art Archive."""

	def test_downloads_a_front_cover_candidate(self):
		"""@brief Retourne une candidate distante sans la valider."""
		response = FakeResponse(
			data=b"downloaded-image",
			headers={"Content-Type": "image/jpeg; charset=binary"},
		)
		session = FakeSession([response])
		client = CoverArtArchiveClient(session=session, sleep_function=lambda delay: None)

		cover = client.download_front_cover(" release-id ")

		self.assertEqual(cover.data, b"downloaded-image")
		self.assertEqual(cover.mime_type, "image/jpeg")
		self.assertFalse(cover.is_validated)
		self.assertEqual(cover.source, response.url)
		url, arguments = session.calls[0]
		self.assertEqual(
			url,
			"https://coverartarchive.org/release/release-id/front-500",
		)
		self.assertEqual(arguments["timeout"], 10)
		self.assertTrue(arguments["allow_redirects"])
		self.assertTrue(arguments["stream"])
		self.assertIn("User-Agent", arguments["headers"])


if __name__ == "__main__":
	unittest.main(verbosity=2)
