"""
@brief Affiche le menu à gauche de la fenêtre.
"""

import tkinter as tk
from tkinterdnd2 import DND_FILES

class Sidebar:
	"""
	@brief Regroupe les boutons et la zone des playlists.
	"""

	def __init__(self, cadreMenu, on_create_playlist, on_home, on_create_default_playlist):
		"""
		@brief Construit le menu de gauche.

		@param cadreMenu Cadre qui contient le menu.
		@type cadreMenu tkinter.Frame
		@param on_create_playlist Action qui ouvre le formulaire de création.
		@param on_home Action qui affiche la bibliothèque.
		@param on_create_default_playlist Action qui génère la playlist par défaut.
		"""
		# La couleur du cadre met en évidence la vue active.
		self.cadreAccueil = tk.Frame(cadreMenu, bg="#dbe5f2")
		self.cadreAccueil.pack(anchor=tk.W, padx=15, pady=5)

		self.home_button = tk.Button(self.cadreAccueil, text="Bibliothèque", command=on_home)
		self.home_button.pack(padx=3, pady=3)

		self.playlists_label = tk.Label(cadreMenu, text="Mes playlists", bg="#dbe5f2", fg="#1e293b", font=("Arial", 12))
		self.playlists_label.pack(anchor=tk.W, padx=15, pady=20)

		# Ce cadre sert aussi à mettre en évidence le formulaire de création.
		self.cadreCreation = tk.Frame(cadreMenu, bg="#dbe5f2")
		self.cadreCreation.pack(anchor=tk.W, padx=15, pady=5)

		self.create_playlist_button = tk.Button(self.cadreCreation, text="+ Nouvelle playlist",command=on_create_playlist)
		self.create_playlist_button.pack(padx=3, pady=3)

		self.default_playlist_button = tk.Button(cadreMenu, text="Générer la playlist par défaut",command=on_create_default_playlist)
		self.default_playlist_button.pack(anchor=tk.W, padx=15, pady=5)

		# Les boutons sont ajoutés à ce cadre quand une playlist est créée ou ouverte.
		self.cadrePlaylists = tk.Frame(cadreMenu, bg="#dbe5f2")
		self.cadrePlaylists.pack(anchor=tk.W, padx=15, pady=5)
		self.boutonsPlaylists = []

		self.empty_playlists_label = tk.Label(cadreMenu, text="Aucune playlist", bg="#dbe5f2", fg="#475569")
		self.empty_playlists_label.pack(anchor=tk.W, padx=15, pady=5)

	def add_playlist_button(self, playlist, on_open_playlist, on_drop_files):
		"""
		@brief Ajoute au menu un bouton pour ouvrir la playlist.

		@param playlist Playlist associée au bouton.
		@param on_open_playlist Action appelée au clic.
		@param on_drop_files Action appelée au dépôt de fichiers sur la playlist.
		"""
		self.empty_playlists_label.config(text="")

		cadreBouton = tk.Frame(self.cadrePlaylists, bg="#f1f5f9")
		cadreBouton.pack(anchor=tk.W, pady=5)

		bouton = tk.Button(cadreBouton, text=playlist.name, command=lambda: on_open_playlist(playlist))
		bouton.pack(padx=3, pady=3)
		bouton.drop_target_register(DND_FILES)
		bouton.dnd_bind("<<Drop>>", lambda event: on_drop_files(event, playlist))

		# Le cadre sert à la surbrillance et le bouton est mis à jour au renommage.
		self.boutonsPlaylists.append((playlist, cadreBouton, bouton))


	def update_navigation(self, vue, playlist=None):
		"""
		@brief Met en évidence le bouton de la vue active.

		@param vue Vue affichée, parmi accueil, creation et playlist.
		@param playlist Playlist affichée, ou None pour les autres vues.
		"""
		# Retire la surbrillance de la vue précédente.
		self.cadreAccueil.config(bg="#f1f5f9")
		self.cadreCreation.config(bg="#f1f5f9")

		for playlistAssociee, cadreBouton, bouton in self.boutonsPlaylists:
			cadreBouton.config(bg="#f1f5f9")

		# Met en évidence le cadre qui correspond à la vue affichée.
		if vue == "accueil":
			self.cadreAccueil.config(bg="#94a3b8")
		elif vue == "creation":
			self.cadreCreation.config(bg="#94a3b8")
		elif vue == "playlist":
			for playlistAssociee, cadreBouton, bouton in self.boutonsPlaylists:
				if playlistAssociee is playlist:
					cadreBouton.config(bg="#94a3b8")
