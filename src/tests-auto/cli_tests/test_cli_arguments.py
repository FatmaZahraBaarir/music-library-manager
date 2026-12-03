import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


# StringIO est un texte en mémoire : on y récupère les messages du CLI.
# redirect_stdout récupère les print du CLI.
# assertEqual compare deux valeurs ; assertIn cherche un texte dans un autre.
# assertRaises vérifie une exception attendue. SystemExit contient le code de sortie.

SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from cli.main import parse_arguments


class CliArgumentsTests(unittest.TestCase):
	"""@brief Teste les options et les erreurs de la ligne de commande."""

	def test_short_options(self):
		"""@brief Vérifie les lettres demandées par le sujet."""
		file_args = parse_arguments(["-f", "music.mp3"])
		directory_args = parse_arguments([
			"-d",
			"music",
			"-o",
			"playlist.xspf",
		])
		play_args = parse_arguments(["-p", "music.mp3"])

		self.assertEqual(file_args.file, "music.mp3")
		self.assertEqual(directory_args.directory, "music")
		self.assertEqual(directory_args.output, "playlist.xspf")
		self.assertEqual(play_args.play, "music.mp3")

	def test_long_options(self):
		"""@brief Vérifie les noms longs ajoutés en complément."""
		args = parse_arguments([
			"--directory",
			"music",
			"--output",
			"playlist.xspf",
		])

		self.assertEqual(args.directory, "music")
		self.assertEqual(args.output, "playlist.xspf")

	def test_metadata_update_options(self):
		"""@brief Vérifie les options de modification des métadonnées."""
		args = parse_arguments([
			"--file",
			"music.mp3",
			"--title",
			"New title",
			"--artist",
			"New artist",
			"--album",
			"New album",
			"--track-number",
			"7",
			"--year",
			"2026",
		])

		self.assertEqual(args.title, "New title")
		self.assertEqual(args.artist, "New artist")
		self.assertEqual(args.album, "New album")
		self.assertEqual(args.track_number, "7")
		self.assertEqual(args.year, "2026")

	def test_metadata_update_options_require_file(self):
		"""@brief Refuse une modification sans fichier cible."""
		with self.assertRaises(SystemExit):
			parse_arguments(["-d", "music", "--title", "New title"])

	def test_duration_update_is_rejected(self):
		"""Refuse explicitement toute tentative de modifier la durée."""
		for option in (["--duration", "03:00"], ["--duration=03:00"], ["--duration"]):
			with self.subTest(option=option):
				stderr = io.StringIO()
				with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
					parse_arguments(["-f", "music.mp3", *option])
				self.assertEqual(error.exception.code, 2)
				self.assertIn("La durée ne peut pas être modifiée", stderr.getvalue())

	def test_file_and_directory_are_mutually_exclusive(self):
		"""@brief Vérifie que -f et -d ne peuvent pas être utilisés ensemble."""
		with self.assertRaises(SystemExit):
			parse_arguments(["-f", "music.mp3", "-d", "music"])

	def test_file_and_play_are_mutually_exclusive(self):
		"""@brief Vérifie que -f et -p ne peuvent pas être utilisés ensemble."""
		with self.assertRaises(SystemExit):
			parse_arguments(["-f", "music.mp3", "-p", "other.mp3"])

	def test_missing_argument_displays_functional_error(self):
		"""@brief Vérifie le message demandé lorsqu'aucun argument n'est fourni."""
		stderr = io.StringIO()

		with redirect_stderr(stderr):
			with self.assertRaises(SystemExit) as error:
				parse_arguments([])

		self.assertEqual(error.exception.code, 2)
		self.assertIn("aucun argument fourni", stderr.getvalue())
		self.assertIn("-h", stderr.getvalue())

	def test_output_requires_directory(self):
		"""@brief Vérifie que -o ne peut être utilisé qu'avec -d."""
		with self.assertRaises(SystemExit):
			parse_arguments(["-f", "music.mp3", "-o", "playlist.xspf"])

	def test_output_rejects_txt_extension(self):
		"""Refuse le nom de sortie playlist.txt."""
		stderr = io.StringIO()

		with redirect_stderr(stderr):
			with self.assertRaises(SystemExit) as error:
				parse_arguments(["-d", "music", "-o", "playlist.txt"])

		self.assertEqual(error.exception.code, 2)
		self.assertIn("Le fichier de sortie doit avoir l'extension .xspf", stderr.getvalue())

	def test_output_rejects_missing_extension(self):
		"""Refuse le nom de sortie playlist."""
		stderr = io.StringIO()

		with redirect_stderr(stderr):
			with self.assertRaises(SystemExit) as error:
				parse_arguments(["-d", "music", "-o", "playlist"])

		self.assertEqual(error.exception.code, 2)
		self.assertIn("Le fichier de sortie doit avoir l'extension .xspf", stderr.getvalue())

	def test_output_rejects_double_extension(self):
		"""Refuse le nom de sortie playlist.xspf.txt."""
		stderr = io.StringIO()

		with redirect_stderr(stderr):
			with self.assertRaises(SystemExit) as error:
				parse_arguments(["-d", "music", "-o", "playlist.xspf.txt"])

		self.assertEqual(error.exception.code, 2)
		self.assertIn("Le fichier de sortie doit avoir l'extension .xspf", stderr.getvalue())

	def test_output_accepts_uppercase_xspf_extension(self):
		"""Accepte aussi une extension XSPF en majuscules."""
		args = parse_arguments(["-d", "music", "-o", "playlist.XSPF"])
		self.assertEqual(args.output, "playlist.XSPF")

	def test_help_lists_expected_options(self):
		"""@brief Vérifie que -h affiche toutes les options du sujet."""
		stdout = io.StringIO()

		with redirect_stdout(stdout):
			with self.assertRaises(SystemExit) as result:
				parse_arguments(["-h"])

		help_message = stdout.getvalue()
		self.assertEqual(result.exception.code, 0)
		self.assertIn("-f", help_message)
		self.assertIn("-d", help_message)
		self.assertIn("-o", help_message)
		self.assertIn("-p", help_message)
		self.assertIn("-h", help_message)
		self.assertIn("--title", help_message)
		self.assertIn("--artist", help_message)
		self.assertIn("--album", help_message)
		self.assertIn("--track-number", help_message)
		self.assertIn("--year", help_message)


if __name__ == "__main__":
	unittest.main(verbosity=2)
