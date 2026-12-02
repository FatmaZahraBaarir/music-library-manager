import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


# StringIO est un texte en mémoire : on y récupère les messages du CLI.
# redirect_stdout récupère les print du CLI.
# assertEqual compare deux valeurs ; assertIn cherche un texte dans un autre.
# patch remplace temporairement une fonction pour simuler le clavier.

SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from cli.main import main
from library.models.playlist import Playlist
from library.models.track import AudioFormat, Track


class FakeAudioLibraryService:
	"""@brief Simule la lecture audio utilisée par le CLI."""

	def __init__(self):
		self.received_file = None
		self.interrupt = False
		self.stop_called = False
		self.pause_called = False
		self.resume_called = False
		self.state_checks = 0
		self.loaded_playlist_path = None
		self.loaded_playlist = Playlist("Test")
		self.played_playlist = None
		self.playlist_update_calls = 0
		self.track = Track(Path("music.mp3"), AudioFormat.MP3)

	def play_track(self, file_path):
		"""@brief Enregistre le fichier dont la lecture est demandée."""
		self.received_file = file_path

	def is_playing(self):
		"""@brief Retourne les états successifs de lecture."""
		self.state_checks += 1
		if self.interrupt:
			raise KeyboardInterrupt
		# Premier appel : le morceau joue. Deuxième appel : il est terminé.
		if self.state_checks == 1:
			return True
		return False

	def stop_playback(self):
		"""@brief Enregistre l'arrêt demandé par le CLI."""
		self.stop_called = True

	def pause_playback(self):
		"""@brief Enregistre la mise en pause demandée par le CLI."""
		self.pause_called = True

	def resume_playback(self):
		"""@brief Enregistre la reprise demandée par le CLI."""
		self.resume_called = True

	def load_playlist(self, file_path):
		"""@brief Simule l'ouverture d'une playlist XSPF."""
		self.loaded_playlist_path = file_path
		return self.loaded_playlist

	def play_playlist(self, playlist):
		"""@brief Enregistre la playlist dont la lecture est demandée."""
		self.played_playlist = playlist

	def update_playlist_playback(self):
		"""@brief Retourne les états successifs de la playlist."""
		self.playlist_update_calls += 1
		# Premier appel : un morceau est en cours. Deuxième appel : playlist terminée.
		if self.playlist_update_calls == 1:
			return self.track
		return None


class CliPlayTests(unittest.TestCase):
	"""@brief Teste le branchement de l'option -p au service audio existant."""

	def test_play_starts_track_and_waits_until_it_finishes(self):
		"""@brief Démarre le morceau et garde le CLI actif pendant la lecture."""
		service = FakeAudioLibraryService()
		stdout = io.StringIO()

		with patch("cli.main.read_command", return_value=None):
			with redirect_stdout(stdout):
				arguments = ["-p", "music.mp3"]
				result = main(arguments, library_service=service)

		self.assertEqual(result, 0)
		self.assertEqual(service.received_file, "music.mp3")
		self.assertIsNone(service.loaded_playlist_path)
		self.assertIn("Lecture terminée", stdout.getvalue())

	def test_play_xspf_loads_and_advances_playlist(self):
		"""@brief Ouvre une playlist XSPF et la met à jour jusqu'à sa fin."""
		service = FakeAudioLibraryService()
		stdout = io.StringIO()

		with patch("cli.main.read_command", return_value=None):
			with redirect_stdout(stdout):
				arguments = ["-p", "playlist.xspf"]
				result = main(arguments, library_service=service)

		self.assertEqual(result, 0)
		self.assertEqual(service.loaded_playlist_path, "playlist.xspf")
		self.assertIs(service.played_playlist, service.loaded_playlist)
		self.assertIsNone(service.received_file)
		self.assertIn("Lecture de la playlist terminée", stdout.getvalue())

	def test_keyboard_interrupt_stops_playback_cleanly(self):
		"""@brief Ctrl+C arrête le lecteur sans afficher de traceback."""
		service = FakeAudioLibraryService()
		service.interrupt = True
		stdout = io.StringIO()

		with patch("cli.main.read_command", return_value=None):
			with redirect_stdout(stdout):
				arguments = ["-p", "music.mp3"]
				result = main(arguments, library_service=service)

		self.assertEqual(result, 0)
		self.assertTrue(service.stop_called)
		self.assertIn("Lecture arrêtée", stdout.getvalue())

	def test_q_stops_playback_without_keyboard_interrupt(self):
		"""@brief La touche q arrête le morceau sans utiliser Ctrl+C."""
		service = FakeAudioLibraryService()
		stdout = io.StringIO()

		with patch("cli.main.read_command", return_value="q"):
			with redirect_stdout(stdout):
				arguments = ["-p", "music.mp3"]
				result = main(arguments, library_service=service)

		self.assertEqual(result, 0)
		self.assertTrue(service.stop_called)
		self.assertIn("q puis Entrée pour arrêter", stdout.getvalue())
		self.assertIn("Lecture arrêtée", stdout.getvalue())

	def test_k_pauses_then_resumes_playback(self):
		"""@brief Deux pressions sur k mettent en pause puis reprennent le morceau."""
		service = FakeAudioLibraryService()
		stdout = io.StringIO()

		# Les deux appels successifs reçoivent k, puis k : pause, puis reprise.
		with patch("cli.main.read_command", side_effect=["k", "k"]):
			with redirect_stdout(stdout):
				arguments = ["-p", "music.mp3"]
				result = main(arguments, library_service=service)

		output = stdout.getvalue()
		self.assertEqual(result, 0)
		self.assertTrue(service.pause_called)
		self.assertTrue(service.resume_called)
		self.assertFalse(service.stop_called)
		self.assertIn("Lecture en pause", output)
		self.assertIn("Lecture reprise", output)

	def test_q_stops_playback_while_paused(self):
		"""@brief La touche q reste utilisable après une mise en pause."""
		service = FakeAudioLibraryService()
		stdout = io.StringIO()

		# Les deux appels successifs reçoivent k, puis q : pause, puis arrêt.
		with patch("cli.main.read_command", side_effect=["k", "q"]):
			with redirect_stdout(stdout):
				arguments = ["-p", "music.mp3"]
				result = main(arguments, library_service=service)

		self.assertEqual(result, 0)
		self.assertTrue(service.pause_called)
		self.assertTrue(service.stop_called)
		self.assertIn("Lecture arrêtée", stdout.getvalue())

	def test_q_stops_playlist_playback(self):
		"""@brief La commande q arrête toute la playlist en cours."""
		service = FakeAudioLibraryService()
		stdout = io.StringIO()

		with patch("cli.main.read_command", return_value="q"):
			with redirect_stdout(stdout):
				arguments = ["-p", "playlist.xspf"]
				result = main(arguments, library_service=service)

		self.assertEqual(result, 0)
		self.assertTrue(service.stop_called)
		self.assertEqual(service.playlist_update_calls, 0)
		self.assertIn("Lecture arrêtée", stdout.getvalue())


if __name__ == "__main__":
	unittest.main(verbosity=2)
