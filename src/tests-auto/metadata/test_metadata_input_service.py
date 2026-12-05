import sys
import unittest
from pathlib import Path

# Rend le package library accessible, même sans définir PYTHONPATH.
SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.models.metadata import Metadata
from library.services.metadata.metadata_input_service import MetadataInputService


class MetadataInputServiceTests(unittest.TestCase):
	"""
	@brief Vérifie la conversion des saisies du CLI et de la GUI.
	"""

	def setUp(self):
		"""
		@brief Crée le service de conversion utilisé par chaque test.
		"""
		self.input_service = MetadataInputService()

	def test_invalid_integer_text_is_rejected(self):
		"""
		@brief Rejette un numéro de piste ou une année non entière.
		"""
		invalid_values = ["abc", "12.5"]

		for invalid_value in invalid_values:
			with self.subTest(value=invalid_value):
				with self.assertRaises(ValueError):
					self.input_service.create_metadata(
						track_number_text=invalid_value,
					)


if __name__ == "__main__":
	unittest.main(verbosity=2)
