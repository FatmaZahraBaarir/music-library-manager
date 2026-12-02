import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.services.common.http_utils import retry_delay
from library.services.common.text_validation import normalize_required_text


class CommonServiceFunctionsTests(unittest.TestCase):
	"""@brief Vérifie les fonctions partagées entre les services."""

	def test_normalize_required_text_strips_external_spaces(self):
		"""@brief Nettoie une chaîne obligatoire sans modifier sa casse."""
		self.assertEqual(
			normalize_required_text("  Adele  ", "artiste"),
			"Adele",
		)

	def test_normalize_required_text_rejects_invalid_values(self):
		"""@brief Refuse une chaîne vide et une valeur d'un autre type."""
		for value in (None, "   ", 25):
			with self.subTest(value=value):
				with self.assertRaisesRegex(ValueError, "album"):
					normalize_required_text(value, "album")

	def test_retry_delay_uses_retry_after_header(self):
		"""@brief Convertit le délai Retry-After fourni par le serveur."""
		response = SimpleNamespace(headers={"Retry-After": "2.5"})

		self.assertEqual(retry_delay(response), 2.5)

	def test_retry_delay_uses_default_for_invalid_header(self):
		"""@brief Utilise une seconde lorsque Retry-After est invalide."""
		response = SimpleNamespace(headers={"Retry-After": "invalid"})

		self.assertEqual(retry_delay(response), 1.0)

	def test_retry_delay_stays_between_zero_and_ten_seconds(self):
		"""@brief Borne les valeurs trop petites et trop grandes."""
		negative_response = SimpleNamespace(headers={"Retry-After": "-4"})
		large_response = SimpleNamespace(headers={"Retry-After": "20"})

		self.assertEqual(retry_delay(negative_response), 0.0)
		self.assertEqual(retry_delay(large_response), 10.0)


if __name__ == "__main__":
	unittest.main(verbosity=2)
