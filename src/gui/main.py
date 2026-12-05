"""
@brief Lance l'interface graphique du gestionnaire musical.
"""

from tkinterdnd2 import TkinterDnD
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gui.main_window import MainWindow
from library.services.library_manager import LibraryManager

def main():
	"""
	@brief Crée la fenêtre, le service et démarre l'application.
	"""
	# Création de la fenêtre Tkinter.
	fenetre = TkinterDnD.Tk()

	# Service commun pour accéder aux fonctionnalités du projet.
	library_manager = LibraryManager()

	# Construction de l'interface dans la fenêtre.
	interface = MainWindow(fenetre, library_manager)

	# Gestion des actions de l'utilisateur.
	fenetre.mainloop()

if __name__ == "__main__":
	main()
