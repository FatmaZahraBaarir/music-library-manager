"""
@brief Affiche le menu à gauche de la fenêtre.
"""

import tkinter as tk

class Sidebar:
	"""
	@brief Regroupe les boutons et la zone des playlists.
	"""

	def __init__(self, cadreMenu, on_create_playlist, on_home):
		"""
		@brief Crée les éléments du menu.

		@param cadreMenu Cadre du menu à gauche.
		@type cadreMenu tkinter.Frame
		@param on_create_playlist Méthode qui affiche le formulaire de création d'une playlist.
		@param on_home Méthode qui affiche la page de bienvenue.
		"""

		# Cadre permettant de mettre en évidence la page d'accueil.
		self.cadreAccueil = tk.Frame(cadreMenu, bg="#dbe5f2")
		self.cadreAccueil.pack(padx=15, pady=5)

		self.home_button = tk.Button(self.cadreAccueil, text="Bibliothèque", command=on_home)
		self.home_button.pack(padx=3, pady=3)

		# Cadre permettant de mettre en évidence le formulaire de création.
		self.cadreCreation = tk.Frame(cadreMenu, bg="#dbe5f2")

		# Zone réservée aux playlists.
		self.playlists_label = tk.Label(cadreMenu, text="Mes playlists", bg="#dbe5f2", fg="#1e293b", font=("Arial", 12))
		self.playlists_label.pack(padx=15, pady=20)
		self.cadreCreation.pack(padx=15, pady=5)

		self.create_playlist_button = tk.Button(self.cadreCreation, text="+ Nouvelle playlist",command=on_create_playlist)
		self.create_playlist_button.pack(padx=3, pady=3)

		# Cadre contenant les boutons des playlists.
		self.cadrePlaylists = tk.Frame(cadreMenu, bg="#dbe5f2")
		self.cadrePlaylists.pack(padx=15, pady=5)

		# Message affiché tant qu'aucune playlist n'est ouverte ou créée.
		self.empty_playlists_label = tk.Label(cadreMenu, text="Aucune playlist", bg="#dbe5f2", fg="#475569")
		self.empty_playlists_label.pack(padx=15, pady=5)