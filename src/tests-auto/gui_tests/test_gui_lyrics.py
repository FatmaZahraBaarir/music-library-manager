import sys
import unittest
from pathlib import Path
from unittest.mock import Mock


SRC_DIRECTORY = Path(__file__).resolve().parents[2]
if str(SRC_DIRECTORY) not in sys.path:
	sys.path.insert(0, str(SRC_DIRECTORY))

from gui.main_window import MainWindow
from gui.player_bar import PlayerBar
from library.models.metadata import Metadata
from library.models.track import AudioFormat, Track


class GuiLyricsTests(unittest.TestCase):
	"""@brief Vérifie que le bouton Paroles ne dépend pas de MusicBrainz."""

	def test_lyrics_button_uses_the_selected_track_directly(self):
		track = Track(
			Path("song.mp3"),
			AudioFormat.MP3,
			Metadata(title="Song", artist="Artist", album_title="Album"),
		)
		window = MainWindow.__new__(MainWindow)
		window.selected_track = track
		window.metadata_panel = Mock()
		window.fenetre = Mock()
		window.player_bar = PlayerBar.__new__(PlayerBar)
		window.player_bar.lecture_en_pause = False
		window.library_manager = Mock()
		window.library_manager.is_playing.return_value = False
		window.library_manager.fetch_lyrics_for_track.return_value = "Lyrics"

		window.on_search_lyrics()

		window.library_manager.fetch_lyrics_for_track.assert_called_once_with(track)
		window.library_manager.fetch_album_for_track.assert_not_called()
		window.metadata_panel.afficher_paroles.assert_called_with(
			"Song\n\nLyrics"
		)


if __name__ == "__main__":
	unittest.main(verbosity=2)
