import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from cli.main import main, parse_arguments
from library.models.album import Album
from library.models.album_track_info import AlbumTrackInfo
from library.models.metadata import Metadata
from library.models.track import AudioFormat, Track


class CliAlbumTests(unittest.TestCase):
	"""Vérifie les informations distantes et le menu sans requête réseau."""

	def setUp(self):
		self.track = Track(Path("song.mp3"), AudioFormat.MP3,
			Metadata(title="Premier titre", artist="Artiste", album_title="Album"))
		self.album = Album("Album", "Artiste", country="FR", release_date="2026-01-02",
			tracks=[
				AlbumTrackInfo("Premier titre", lyrics="Paroles de test", disc_number=1, position=1),
				AlbumTrackInfo("Autre titre", lyrics=None, disc_number=2, position=1),
			])
		self.service = Mock()
		self.service.read_track.return_value = self.track
		self.service.fetch_album_for_track.return_value = self.album
		self.service.fetch_lyrics_for_track.return_value = "Paroles de test"

	def run_cli(self, options, choices=()):
		stdout, stderr = io.StringIO(), io.StringIO()
		with redirect_stdout(stdout), redirect_stderr(stderr), patch("builtins.input", side_effect=choices):
			result = main(["-f", "song.mp3", *options], library_service=self.service)
		return result, stdout.getvalue(), stderr.getvalue()

	def test_options_require_file(self):
		for option in ("-ai", "-l", "--album-info", "--lyrics"):
			with self.subTest(option=option), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
				parse_arguments(["-d", "music", option])

	def test_short_options_open_album_lyrics_menu(self):
		result, output, _ = self.run_cli(["-ai", "-l"], ["1", ""])
		self.assertEqual(result, 0)
		self.assertIn("Pays de publication : FR", output)
		self.assertIn("Paroles de test", output)

	def test_short_lyrics_option_uses_current_track(self):
		result, output, _ = self.run_cli(["-l"])
		self.assertEqual(result, 0)
		self.assertIn("Paroles de test", output)
		self.service.fetch_album_for_track.assert_not_called()

	def test_album_displays_country_and_all_tracks_without_prompt(self):
		result, output, _ = self.run_cli(["--album-info"])
		self.assertEqual(result, 0)
		self.assertIn("Pays de publication : FR", output)
		self.assertIn("Date de publication : 2026-01-02", output)
		self.assertIn("Code-barres : Non renseigné", output)
		self.assertIn("1. Premier titre", output)
		self.assertIn("2. Autre titre", output)
		self.assertIn("disque 2, piste 1", output)
		self.assertNotIn("Paroles de test", output)
		self.service.fetch_album_for_track.assert_called_once_with(self.track)

	def test_lyrics_only_does_not_fetch_album_or_prompt(self):
		self.service.fetch_album_for_track.side_effect = ValueError("MusicBrainz indisponible")
		result, output, _ = self.run_cli(["--lyrics"])
		self.assertEqual(result, 0)
		self.assertIn("Paroles de « Premier titre »", output)
		self.assertIn("Paroles de test", output)
		self.assertNotIn("Autre titre", output)
		self.service.fetch_lyrics_for_track.assert_called_once_with(self.track)
		self.service.fetch_album_for_track.assert_not_called()

	def test_missing_lyrics_are_reported(self):
		self.service.fetch_lyrics_for_track.return_value = None
		result, output, _ = self.run_cli(["--lyrics"])
		self.assertEqual(result, 0)
		self.assertIn("Paroles indisponibles pour ce morceau.", output)

	def test_lyrics_network_failure_is_reported(self):
		self.service.fetch_lyrics_for_track.side_effect = ValueError("Impossible de contacter LRCLIB.")
		result, _, error = self.run_cli(["--lyrics"])
		self.assertEqual(result, 1)
		self.assertIn("Impossible de contacter LRCLIB", error)

	def test_menu_retries_invalid_choices_and_continues_after_missing_lyrics(self):
		result, output, _ = self.run_cli(["--album-info", "--lyrics"], ["abc", "0", "3", "2", "1", ""])
		self.assertEqual(result, 0)
		self.assertEqual(output.count("Choix invalide"), 3)
		self.assertIn("Paroles indisponibles pour ce morceau.", output)
		self.assertIn("Paroles de test", output)

	def test_all_lyrics_and_eof(self):
		result, output, _ = self.run_cli(["--album-info", "--lyrics"], [" TOUTES ", EOFError()])
		self.assertEqual(result, 0)
		self.assertIn("Paroles de « Premier titre »", output)
		self.assertIn("Paroles de « Autre titre »", output)
		self.assertIn("Paroles indisponibles", output)

	def test_empty_lyrics(self):
		self.service.fetch_lyrics_for_track.return_value = "   "
		result, output, _ = self.run_cli(["--lyrics"])
		self.assertEqual(result, 0)
		self.assertIn("Paroles indisponibles", output)

	def test_network_error_is_reported(self):
		self.service.fetch_album_for_track.side_effect = ValueError("Impossible de contacter MusicBrainz.")
		result, _, error = self.run_cli(["--album-info"])
		self.assertEqual(result, 1)
		self.assertIn("Impossible de contacter MusicBrainz", error)

	def test_search_uses_saved_metadata(self):
		updated = Metadata(title="Premier titre", artist="Nouvel artiste", album_title="Nouvel album")
		self.service.update_metadata_from_text.return_value = updated
		result, _, _ = self.run_cli(["--artist", "Nouvel artiste", "--album-info"], ["o"])
		self.assertEqual(result, 0)
		self.assertIs(self.service.fetch_album_for_track.call_args.args[0].metadata, updated)

	def test_no_options_do_not_fetch_album(self):
		result, _, _ = self.run_cli([])
		self.assertEqual(result, 0)
		self.service.fetch_album_for_track.assert_not_called()
		self.service.fetch_lyrics_for_track.assert_not_called()


if __name__ == "__main__":
	unittest.main(verbosity=2)
