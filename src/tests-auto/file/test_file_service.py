import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# Rend le package library accessible, même sans définir PYTHONPATH.
SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from library.services.file.file_service import FileService
from library.services.metadata.metadata_service import MetadataService
from library.services.playlist.xspf_service import XspfService
from library.models.playlist import Playlist
from library.models.track import AudioFormat, Track

# join construit un chemin en réunissant un dossier et un nom de fichier.
DOSSIER_TESTS = Path(__file__).resolve().parents[1]
DOSSIER_AUDIO = os.path.join(DOSSIER_TESTS, "fixtures", "audio")
FICHIER_MP3 = os.path.join(DOSSIER_AUDIO, "sample.mp3")
FICHIER_FLAC = os.path.join(DOSSIER_AUDIO, "sample.flac")


class FileServiceIntegrationTests(unittest.TestCase):
    """Chaque test prépare ses fichiers, appelle le service, puis vérifie le résultat."""

    def test_find_audio_files_recursively(self):
        """Trouve les musiques, même dans un sous-dossier et avec des majuscules."""
        # Le dossier temporaire est supprimé automatiquement à la fin du bloc.
        with tempfile.TemporaryDirectory() as dossier:
            sous_dossier = os.path.join(dossier, "niveau1", "niveau2")
            os.makedirs(sous_dossier)

            chemin_mp3 = os.path.join(dossier, "musique.MP3")
            chemin_flac = os.path.join(sous_dossier, "musique.FLAC")
            shutil.copyfile(FICHIER_MP3, chemin_mp3)
            shutil.copyfile(FICHIER_FLAC, chemin_flac)

            fichiers = FileService.find_audio_files(dossier)

            self.assertEqual(len(fichiers), 2)
            # Le service retourne des Path : on transforme le chemin attendu en Path aussi.
            self.assertIn(Path(chemin_mp3), fichiers)
            self.assertIn(Path(chemin_flac), fichiers)

    def test_extensionless_audio_is_found(self):
        """Trouve les vrais MP3 et FLAC enregistrés sans extension."""
        with tempfile.TemporaryDirectory() as dossier:
            chemin_mp3 = os.path.join(dossier, "mp3_sans_extension")
            chemin_flac = os.path.join(dossier, "flac_sans_extension")
            # copyfile copie le contenu audio sous le nouveau nom.
            shutil.copyfile(FICHIER_MP3, chemin_mp3)
            shutil.copyfile(FICHIER_FLAC, chemin_flac)

            fichiers = FileService.find_audio_files(dossier)

            self.assertEqual(len(fichiers), 2)
            # Le FLAC doit apparaître avant le MP3 dans l'ordre alphabétique.
            self.assertEqual(fichiers[0], Path(chemin_flac))
            self.assertEqual(fichiers[1], Path(chemin_mp3))

    def test_text_is_rejected_even_with_audio_extension(self):
        """Un nom terminé par .mp3 ou .flac ne transforme pas du texte en musique."""
        with tempfile.TemporaryDirectory() as dossier:
            chemin_texte = os.path.join(dossier, "texte")
            chemin_faux_mp3 = os.path.join(dossier, "faux.mp3")
            chemin_faux_flac = os.path.join(dossier, "faux.flac")
            chemin_notes = os.path.join(dossier, "notes.txt")

            with open(chemin_texte, "w", encoding="utf-8") as fichier:
                fichier.write("Ce fichier contient du texte.")
            shutil.copyfile(chemin_texte, chemin_faux_mp3)
            shutil.copyfile(chemin_texte, chemin_faux_flac)
            shutil.copyfile(chemin_texte, chemin_notes)

            fichiers = FileService.find_audio_files(dossier)

            self.assertEqual(fichiers, [])

    def test_audio_with_wrong_extension_is_rejected(self):
        """Refuse un vrai audio lorsque son extension indique un autre format."""
        with tempfile.TemporaryDirectory() as dossier:
            faux_flac = os.path.join(dossier, "mp3_renomme.flac")
            faux_mp3 = os.path.join(dossier, "flac_renomme.mp3")
            faux_texte = os.path.join(dossier, "mp3_renomme.txt")
            shutil.copyfile(FICHIER_MP3, faux_flac)
            shutil.copyfile(FICHIER_FLAC, faux_mp3)
            shutil.copyfile(FICHIER_MP3, faux_texte)

            fichiers = FileService.find_audio_files(dossier)

            self.assertEqual(fichiers, [])

    def test_missing_directory_is_rejected(self):
        """Refuse un dossier qui n'existe pas."""
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "absent")
            with self.assertRaises(ValueError):
                FileService.find_audio_files(chemin)

    def test_file_path_is_rejected(self):
        """Refuse un fichier utilisé à la place d'un dossier."""
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "fichier.txt")
            with open(chemin, "w", encoding="utf-8") as fichier:
                fichier.write("test")

            with self.assertRaises(ValueError):
                FileService.find_audio_files(chemin)


if __name__ == "__main__":
    unittest.main(verbosity=2)
