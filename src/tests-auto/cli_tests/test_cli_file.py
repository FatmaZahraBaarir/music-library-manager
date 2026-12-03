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

from cli.main import confirm_metadata_update, format_duration, main
from library.models.metadata import Metadata
from library.models.track import AudioFormat, Track


class FakeLibraryService:
	"""@brief Simule la lecture des métadonnées d'un fichier audio."""

	def __init__(self):
		self.received_file = None
		self.updated_file = None
		self.updated_metadata = None
		self.update_called = False

	def read_track(self, file_path):
		"""Retourne un morceau préparé, sans ouvrir de fichier."""
		self.received_file = file_path
		metadata = Metadata(
			title="Test title",
			artist="Test artist",
			album_title="Test album",
			track_number=4,
			year=2026,
		)
		return Track(Path(file_path), AudioFormat.MP3, metadata, 185)

	def update_metadata_from_text(
		self,
		file_path,
		title_text=None,
		artist_text=None,
		album_title_text=None,
		track_number_text=None,
		year_text=None,
	):
		"""Mémorise la demande et simule les métadonnées retournées."""
		self.updated_file = file_path
		self.update_called = True
		self.updated_metadata = Metadata(
			title=title_text,
			artist=artist_text,
			album_title=album_title_text,
			track_number=int(track_number_text),
			year=int(year_text),
		)
		return self.updated_metadata


class CliFileTests(unittest.TestCase):
	"""@brief Teste l'affichage des métadonnées avec l'option -f."""

	def test_confirmation_o(self):
		"""Vérifie la réponse 'o'."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value='o'):
			confirmed = confirm_metadata_update()

		self.assertTrue(confirmed)

	def test_confirmation_uppercase_o(self):
		"""Vérifie la réponse 'O'."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value='O'):
			confirmed = confirm_metadata_update()

		self.assertTrue(confirmed)

	def test_confirmation_oui(self):
		"""Vérifie la réponse 'oui'."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value='oui'):
			confirmed = confirm_metadata_update()

		self.assertTrue(confirmed)

	def test_confirmation_oui_with_spaces(self):
		"""Vérifie la réponse ' OUI '."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value=' OUI '):
			confirmed = confirm_metadata_update()

		self.assertTrue(confirmed)

	def test_confirmation_empty(self):
		"""Vérifie la réponse ''."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value=''):
			confirmed = confirm_metadata_update()

		self.assertFalse(confirmed)

	def test_confirmation_space(self):
		"""Vérifie la réponse ' '."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value=' '):
			confirmed = confirm_metadata_update()

		self.assertFalse(confirmed)

	def test_confirmation_n(self):
		"""Vérifie la réponse 'n'."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value='n'):
			confirmed = confirm_metadata_update()

		self.assertFalse(confirmed)

	def test_confirmation_non(self):
		"""Vérifie la réponse 'non'."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value='non'):
			confirmed = confirm_metadata_update()

		self.assertFalse(confirmed)

	def test_confirmation_unknown(self):
		"""Vérifie la réponse 'autre'."""
		# patch fait répondre input() automatiquement pendant ce bloc.
		with patch("builtins.input", return_value='autre'):
			confirmed = confirm_metadata_update()

		self.assertFalse(confirmed)

	def test_duration_under_one_hour_uses_minutes_and_seconds(self):
		"""@brief Formate une durée courte avec deux blocs."""
		self.assertEqual(format_duration(65), "01:05")

	def test_duration_over_one_hour_uses_hours_minutes_and_seconds(self):
		"""@brief Formate une durée longue avec trois blocs."""
		self.assertEqual(format_duration(3661), "01:01:01")

	def test_missing_duration_is_displayed_as_unknown(self):
		"""@brief Rend une durée absente lisible dans le CLI."""
		self.assertEqual(format_duration(None), "Non renseignée")

	def test_file_displays_metadata(self):
		"""@brief Vérifie que -f lit et affiche les cinq métadonnées."""
		service = FakeLibraryService()
		stdout = io.StringIO()

		with redirect_stdout(stdout):
			arguments = ["-f", "music.mp3"]
			result = main(arguments, library_service=service)

		output = stdout.getvalue()
		self.assertEqual(result, 0)
		self.assertEqual(service.received_file, "music.mp3")
		self.assertIn("Titre : Test title", output)
		self.assertIn("Artiste : Test artist", output)
		self.assertIn("Album : Test album", output)
		self.assertIn("Piste : 4", output)
		self.assertIn("Année : 2026", output)
		self.assertIn("Durée : 03:05 (non modifiable)", output)

	def test_file_updates_and_displays_metadata(self):
		"""@brief Vérifie la modification puis l'affichage des métadonnées relues."""
		service = FakeLibraryService()
		stdout = io.StringIO()

		def confirm_after_preview(prompt):
			output = stdout.getvalue()
			self.assertIn("Titre : Test title", output)
			self.assertIn("Titre : New title", output)
			self.assertEqual(output.count("Durée : 03:05 (non modifiable)"), 2)
			self.assertLess(output.index("Avant modification"), output.index("Après modification"))
			self.assertFalse(service.update_called)
			return "o"

		with patch("builtins.input", side_effect=confirm_after_preview):
			with redirect_stdout(stdout):
				result = main([
					"-f",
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
					"2027",
				], library_service=service)

		self.assertEqual(result, 0)
		self.assertEqual(service.updated_file, "music.mp3")
		metadata = service.updated_metadata
		self.assertEqual(metadata.title, "New title")
		self.assertEqual(metadata.artist, "New artist")
		self.assertEqual(metadata.album_title, "New album")
		self.assertEqual(metadata.track_number, 7)
		self.assertEqual(metadata.year, 2027)
		output = stdout.getvalue()
		self.assertTrue(service.update_called)
		self.assertIn("Avant modification", output)
		self.assertIn("Titre : Test title", output)
		self.assertIn("Après modification", output)
		self.assertIn("Titre : New title", output)

	def test_file_update_can_be_cancelled_before_writing(self):
		"""@brief Refuse toute écriture lorsque l'utilisateur répond non."""
		service = FakeLibraryService()
		stdout = io.StringIO()

		def refuse_after_preview(prompt):
			output = stdout.getvalue()
			before, after = output.split("Après modification (aperçu) :")
			self.assertIn("Titre : Test title", before)
			self.assertIn("Titre : New title", after)
			self.assertIn("Artiste : Test artist", after)
			self.assertIn("Album : Test album", after)
			self.assertIn("Piste : 4", after)
			self.assertIn("Année : 2026", after)
			self.assertFalse(service.update_called)
			return "n"

		with patch("builtins.input", side_effect=refuse_after_preview):
			with redirect_stdout(stdout):
				result = main([
					"-f",
					"music.mp3",
					"--title",
					"New title",
				], library_service=service)

		output = stdout.getvalue()
		self.assertEqual(result, 0)

		self.assertFalse(service.update_called)
		self.assertIn("Modification annulée", output)
		self.assertLess(output.rindex("Durée :"), output.index("Modification annulée"))
		self.assertIn("Après modification (aperçu)", output)

	def test_preview_keeps_fields_with_empty_input(self):
		"""Une saisie vide conserve la valeur actuelle dans l'aperçu."""
		service = FakeLibraryService()
		stdout = io.StringIO()
		with patch("builtins.input", return_value="n"), redirect_stdout(stdout):
			result = main([
				"-f", "music.mp3", "--title", "   ", "--year", " 2027 ",
			], library_service=service)

		self.assertEqual(result, 0)
		after = stdout.getvalue().split("Après modification (aperçu) :")[1]
		self.assertIn("Titre : Test title", after)
		self.assertIn("Année : 2027", after)
		self.assertFalse(service.update_called)

	def test_invalid_metadata_is_rejected_before_confirmation(self):
		"""Une année invalide ne doit pas être proposée ni enregistrée."""
		service = FakeLibraryService()
		with patch("builtins.input") as confirmation, patch("sys.stderr", new_callable=io.StringIO):
			with redirect_stdout(io.StringIO()):
				result = main([
					"-f", "music.mp3", "--year", "abc",
				], library_service=service)

		self.assertEqual(result, 1)
		confirmation.assert_not_called()
		self.assertFalse(service.update_called)


if __name__ == "__main__":
	unittest.main(verbosity=2)
