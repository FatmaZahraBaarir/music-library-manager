import shutil
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from cli.main import main
from library.models.album import Album
from library.models.album_track_info import AlbumTrackInfo
from library.models.playlist import Playlist
from library.services.library_manager import LibraryManager


AUDIO_FILE = Path(__file__).resolve().parents[1] / "fixtures" / "audio" / "sample.mp3"


class CliTests(unittest.TestCase):
	def setUp(self):
		# deux sorties vides par test, affichage et erreurs
		self.output = StringIO()
		self.errors = StringIO()

	def run_cli(self, arguments, service=None):
		"""Exécute le CLI et capture les mesages du terminal."""
		# capture des messages, lecture avec getvalue()
		with redirect_stdout(self.output), redirect_stderr(self.errors):
			return main(arguments, library_manager=service)

	def test_help(self):
		# -h : affichage de l'aide puis SystemExit(0)
		with self.assertRaises(SystemExit) as exit_info:
			self.run_cli(["-h"])

		self.assertEqual(exit_info.exception.code, 0)
		self.assertIn("--help", self.output.getvalue())

	def test_invalid_arguments(self):
		# pour chaque cas : arguments et extrait de l'erreur attendue
		cases = (
			([], "aucun argument fourni"),
			(["-f", "song.mp3", "-d", "music"], "-d/--directory"),
			(["-f", "song.mp3", "-o", "out.xspf"], "avec -d"),
			(["-d", "music", "-o", "out.txt"], "extension .xspf"),
		)
		for arguments, message in cases:
			# echec identifie par commande grace a subTest
			with self.subTest(arguments=arguments):
				self.errors = StringIO()
				with self.assertRaises(SystemExit) as exit_info:
					self.run_cli(arguments)

				# code 2 pour des arguments invalides
				self.assertEqual(exit_info.exception.code, 2)
				self.assertIn(message, self.errors.getvalue())

	def test_create_playlist(self):
		# fichier XSPF de sortie dans un dossier temporaire
		with TemporaryDirectory() as directory:
			output_file = Path(directory) / "playlist.xspf"
			result = self.run_cli(["-d", str(AUDIO_FILE.parent), "-o", str(output_file)])

			self.assertEqual(result, 0)
			self.assertTrue(output_file.is_file())
			self.assertIn(AUDIO_FILE.name, self.output.getvalue())

	def test_missing_directory(self):
		with TemporaryDirectory() as directory:
			# chemin vers un dossier volontairment absent
			missing = Path(directory) / "absent"
			self.assertEqual(self.run_cli(["-d", str(missing)]), 1)

		self.assertIn("Erreur", self.errors.getvalue())

	def test_show_tags(self):
		self.assertEqual(self.run_cli(["-f", str(AUDIO_FILE)]), 0)
		self.assertIn("Titre : Test sample", self.output.getvalue())
		self.assertIn("Durée :", self.output.getvalue())

	def test_confirm_or_cancel_tag_update(self):
		with TemporaryDirectory() as directory:
			# copie du MP3 pour preserver le fichier de test
			audio_copy = Path(directory) / AUDIO_FILE.name
			shutil.copyfile(AUDIO_FILE, audio_copy)
			library = LibraryManager()
			original_title = library.read_metadata(audio_copy).title
			arguments = ["-f", str(audio_copy), "--title", "Nouveau titre"]

			# reponse « n » a input() simulee avec patch
			with patch("builtins.input", return_value="n"):
				self.assertEqual(self.run_cli(arguments, library), 0)
			# relecture du tag sur disque apres le refus
			self.assertEqual(library.read_metadata(audio_copy).title, original_title)

			with patch("builtins.input", return_value="o"):
				self.assertEqual(self.run_cli(arguments, library), 0)
			# relecture du nouveau titre apres confirmation
			self.assertEqual(library.read_metadata(audio_copy).title, "Nouveau titre")

	def test_play_track(self):
		# appels memorises par Mock, sans lecture audio
		service = Mock()
		# morceau deja termine pour sortir de la boucle
		service.is_playing.return_value = False

		self.assertEqual(self.run_cli(["-p", "song.mp3"], service), 0)
		service.play_track.assert_called_once_with("song.mp3")
		self.assertIn("Lecture terminée", self.output.getvalue())

	def test_play_playlist(self):
		service = Mock()
		playlist = Playlist("Favoris")
		service.load_playlist.return_value = playlist
		# fin de la playlist signalee par None
		service.update_playlist_playback.return_value = None

		# aucune saisie au clavier pendant la lecture
		with patch("cli.main.read_command", return_value=None):
			self.assertEqual(self.run_cli(["-p", "favoris.xspf"], service), 0)

		service.load_playlist.assert_called_once_with("favoris.xspf")
		service.play_playlist.assert_called_once_with(playlist)

	def test_show_album_and_choose_lyrics(self):
		library = LibraryManager()
		album = Album(
			"Mon album", "Mon artiste",
			tracks=[AlbumTrackInfo("Mon morceau", lyrics="Paroles de test")],
		)
		arguments = ["-f", str(AUDIO_FILE), "-ai", "-l"]

		# album de test fourni sans requete reseau
		with patch.object(library, "fetch_album_for_track", return_value=album):
			# deux saisies : « 1 » pour choisir la piste, Entree pour quitter
			with patch("builtins.input", side_effect=["1", ""]):
				self.assertEqual(self.run_cli(arguments, library), 0)

		self.assertIn("Album : Mon album", self.output.getvalue())
		self.assertIn("Paroles de test", self.output.getvalue())

	def test_show_lyrics_when_unavailable(self):
		library = LibraryManager()

		# recherche sans resulat simulee avec None, sans reseau
		with patch.object(library, "fetch_lyrics_for_track", return_value=None):
			self.assertEqual(self.run_cli(["-f", str(AUDIO_FILE), "-l"], library), 0)

		self.assertIn("Paroles indisponibles", self.output.getvalue())


if __name__ == "__main__":
	unittest.main(verbosity=2)
