"""
@brief Affiche le titre de la bibliothèque et construit le menu Ouvrir.
"""

import tkinter as tk


class HomeView:
	"""@brief Construit les éléments de l'accueil."""

	def __init__(self, cadreAccueil):
		"""
		@brief Affiche le titre de l'accueil.

		@param cadreAccueil Cadre qui contient le titre.
		"""
		titre = tk.Label(cadreAccueil, text="Bibliothèque musicale", font=("Arial", 18, "bold"), bg="#f1f5f9", fg="#1e293b", wraplength=700)
		titre.pack(side=tk.LEFT, padx=20, pady=10)


	def creer_menu_ouverture(self, cadreTitre, on_open_folder, on_open_file, on_load_playlist):
		"""
		@brief Crée le menu Ouvrir à droite du titre de la liste.

		@param cadreTitre Cadre qui contient le titre de la liste des morceaux.
		@param on_open_folder Action qui ouvre un dossier.
		@param on_open_file Action qui ouvre des fichiers audio.
		@param on_load_playlist Action qui ouvre une playlist enregistrée.
		"""
		cadreOuverture = tk.Frame(cadreTitre, bg="#ffffff")
		cadreOuverture.pack(side=tk.RIGHT, padx=20, pady=10)

		boutonOuvrir = tk.Menubutton(cadreOuverture, text="Ouvrir", relief=tk.RAISED)
		boutonOuvrir.pack(pady=5)

		# Chaque option appelle l'action fournie par la fenêtre principale.
		menuOuverture = tk.Menu(boutonOuvrir, tearoff=False)
		menuOuverture.add_command(label="Un dossier de musique", command=on_open_folder)
		menuOuverture.add_command(label="Des morceaux", command=on_open_file)
		menuOuverture.add_command(label="Une playlist", command=on_load_playlist)
		boutonOuvrir.config(menu=menuOuverture)