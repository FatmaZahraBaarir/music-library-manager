import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.models.playlist import Playlist
from library.models.track import AudioFormat, Track
from library.services.playlist.xspf_service import XSPF_TAG, XspfService


class XspfServiceTests(unittest.TestCase):
	"""Teste la sauvegarde des playlists XSPF."""

	def test_save_playlist_with_one_track(self):
		"""Vérifie la sauvegade d'un morceau."""
		with tempfile.TemporaryDirectory() as directory:
			# chemin ficitf pour tester l'ecriture du XSPF
			music_path = Path(directory) / "music.mp3"
			track = Track(music_path, AudioFormat.MP3)
			playlist = Playlist("Ma playlist", tracks=[track])
			output_path = Path(directory) / "playlist.xspf"

			XspfService().save_playlist(playlist, output_path)
			# lecture directe du XML, independante de load_playlist
			root = ET.parse(output_path).getroot()

			location_tag = (
				XSPF_TAG + "trackList/"
				+ XSPF_TAG + "track/"
				+ XSPF_TAG + "location"
			)
			location = root.findtext(location_tag)
			expected_location = music_path.resolve().as_uri()

			print("\nMorceau sauvegardé :")
			print(f"  Chemin obtenu  : {location}")
			print(f"  Chemin attendu : {expected_location}")

			self.assertEqual(location, expected_location)

	def test_load_playlist_with_one_track(self):
		"""Vérifie la récupération d'un morceau."""
		with tempfile.TemporaryDirectory() as directory:
			music_path = Path(directory) / "music.mp3"
			track = Track(music_path, AudioFormat.MP3)
			output_path = Path(directory) / "playlist.xspf"
			service = XspfService()

			# controle du chemin et du format apres relecture
			service.save_playlist(Playlist("Ma playlist", tracks=[track]), output_path)
			loaded_playlist = service.load_playlist(output_path)
			loaded_track = loaded_playlist.tracks[0]

			print("\nMorceau récupéré :")
			print(f"  Chemin : {loaded_track.file_path}")
			print(f"  Format : {loaded_track.format.value}")

			self.assertEqual(len(loaded_playlist.tracks), 1)
			self.assertEqual(loaded_track.file_path, music_path.resolve())
			self.assertEqual(loaded_track.format, AudioFormat.MP3)

	def test_load_invalid_xml(self):
		"""Vérifie le refus d'un XML invalide."""
		with tempfile.TemporaryDirectory() as directory:
			invalid_file = Path(directory) / "playlist.xspf"
			# balise non fermee pour produire un XML invalide
			invalid_file.write_text("<playlist>", encoding="utf-8")

			print("\nXML invalide refusé :")
			print(f"  Fichier : {invalid_file}")

			with self.assertRaisesRegex(
				ValueError,
				"Le fichier XSPF contient un XML invalide.",
			):
				XspfService().load_playlist(invalid_file)


if __name__ == "__main__":
	unittest.main(verbosity=2)
