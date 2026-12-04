import sys
import unittest
from pathlib import Path

import requests


SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.services.api.lrclib.lyrics_service import LyricsService


class FakeResponse:
	"""@brief Simule une réponse LRCLIB."""

	def __init__(self, status_code=200, payload=None, headers=None):
		self.status_code = status_code
		self.payload = {} if payload is None else payload
		self.headers = {} if headers is None else headers

	def raise_for_status(self):
		if self.status_code >= 400:
			raise requests.HTTPError(f"HTTP {self.status_code}")

	def json(self):
		return self.payload


class FakeSession:
	"""@brief Retourne les réponses LRCLIB préparées."""

	def __init__(self, responses):
		self.responses = list(responses)
		self.calls = []

	def get(self, url, params, headers, timeout):
		self.calls.append(
			{
				"url": url,
				"params": params,
				"headers": headers,
				"timeout": timeout,
			}
		)
		return self.responses.pop(0)


class LyricsServiceTests(unittest.TestCase):
	"""@brief Vérifie les paroles simples, synchronisées et absentes."""

	def create_service(self, responses):
		self.sleep_calls = []
		self.session = FakeSession(responses)
		return LyricsService(
			session=self.session,
			sleep_function=self.sleep_calls.append,
		)

	def test_plain_lyrics_have_priority(self):
		service = self.create_service(
			[
				FakeResponse(
					payload={
						"plainLyrics": " Plain lyrics ",
						"syncedLyrics": "[00:01] Synced lyrics",
					}
				)
			]
		)

		lyrics = service.get_lyrics(
			"Track",
			"Artist",
			"Album",
			duration_seconds=123.4,
		)

		self.assertEqual(lyrics, "Plain lyrics")
		self.assertEqual(self.session.calls[0]["params"]["duration"], 123)
		self.assertEqual(self.session.calls[0]["timeout"], 10)
		self.assertIn("MusicLibraryManager", self.session.calls[0]["headers"]["User-Agent"])

	def test_synced_lyrics_are_used_as_fallback(self):
		service = self.create_service(
			[
				FakeResponse(
					payload={
						"plainLyrics": None,
						"syncedLyrics": " [00:01] Synced lyrics ",
					}
				)
			]
		)

		lyrics = service.get_lyrics("Track", "Artist", "Album")

		self.assertEqual(lyrics, "[00:01] Synced lyrics")

	def test_missing_lyrics_return_none(self):
		service = self.create_service(
			[
				FakeResponse(status_code=404),
				FakeResponse(status_code=404),
				FakeResponse(payload=[]),
			]
		)

		lyrics = service.get_lyrics("Track", "Artist", "Album")

		self.assertIsNone(lyrics)
		self.assertEqual(self.session.calls[-1]["url"], LyricsService.SEARCH_URL)

	def test_retries_without_duration_after_an_exact_miss(self):
		"""@brief Retire la durée trop stricte avant une recherche plus large."""
		service = self.create_service(
			[
				FakeResponse(status_code=404),
				FakeResponse(payload={"plainLyrics": "Lyrics without duration"}),
			]
		)

		lyrics = service.get_lyrics(
			"Track",
			"Artist",
			"Album",
			duration_seconds=123,
		)

		self.assertEqual(lyrics, "Lyrics without duration")
		self.assertIn("duration", self.session.calls[0]["params"])
		self.assertNotIn("duration", self.session.calls[1]["params"])

	def test_search_fallback_accepts_a_known_title_version(self):
		"""@brief Accepte une version remasterisée du même titre et artiste."""
		service = self.create_service(
			[
				FakeResponse(status_code=404),
				FakeResponse(status_code=404),
				FakeResponse(payload=[]),
				FakeResponse(
					payload=[
						{
							"trackName": "Track",
							"artistName": "Artist",
							"albumName": "Album",
							"plainLyrics": "Search lyrics",
						}
					]
				),
			]
		)

		lyrics = service.get_lyrics("Track - Remastered", "Artist", "Album")

		self.assertEqual(lyrics, "Search lyrics")
		self.assertEqual(self.session.calls[-1]["url"], LyricsService.SEARCH_URL)
		self.assertEqual(self.session.calls[-1]["params"]["track_name"], "track")

	def test_search_fallback_rejects_another_artist(self):
		"""@brief N'accepte pas une chanson homonyme d'un autre artiste."""
		service = self.create_service(
			[
				FakeResponse(status_code=404),
				FakeResponse(status_code=404),
				FakeResponse(
					payload=[
						{
							"trackName": "Track",
							"artistName": "Different Artist",
							"albumName": "Album",
							"plainLyrics": "Wrong lyrics",
						}
					]
				),
			]
		)

		lyrics = service.get_lyrics("Track", "Artist", "Album")

		self.assertIsNone(lyrics)

	def test_temporary_error_is_retried_once(self):
		service = self.create_service(
			[
				FakeResponse(status_code=429, headers={"Retry-After": "3"}),
				FakeResponse(payload={"plainLyrics": "Lyrics"}),
			]
		)

		lyrics = service.get_lyrics("Track", "Artist", "Album")

		self.assertEqual(lyrics, "Lyrics")
		self.assertEqual(len(self.session.calls), 2)
		self.assertIn(3.0, self.sleep_calls)


if __name__ == "__main__":
	unittest.main(verbosity=2)
