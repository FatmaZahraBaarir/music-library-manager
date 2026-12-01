"""
@brief Affiche la bibliothèque musicale.
"""

import tkinter as tk

class LibraryView:
	"""
	@brief Affiche les fichiers audio et permet de choisir un morceau.
	"""

	def __init__(self, cadreBibliotheque, on_file_selected):
		"""
		@brief Crée la liste des fichiers et le bouton d'affichage.

		@param cadreBibliotheque Cadre contenant les fichiers audio.
		@type cadreBibliotheque tkinter.Frame
		@param on_file_selected Méthode qui affiche les métadonnées.
		"""
		# Création du titre de la bibliothèque.
		self.cadreTitre = tk.Frame(cadreBibliotheque, bg="#ffffff")
		self.cadreTitre.pack(fill=tk.X, padx=15, pady=(10, 5))

		self.files_label = tk.Label(
			self.cadreTitre,
			text="Morceaux",
			font=("Arial", 14),
			bg="#ffffff",
			fg="#1e293b",
		)
		self.files_label.pack(side=tk.LEFT)
		# Affichage des instructions.
		self.instructions_label = tk.Label(cadreBibliotheque, text="Ouvrez un dossier ou un fichier.\nSélectionnez un morceau, puis cliquez sur « Afficher les métadonnées ».", bg="#ffffff", fg="#475569")

		# Ligne réservée au menu de gestion des morceaux de la playlist.
		self.cadreActions = tk.Frame(cadreBibliotheque, bg="#ffffff")
		self.cadreActions.pack(fill=tk.X, padx=15, pady=5)

		entete = tk.Frame(cadreBibliotheque, bg="#e2e8f0")
		entete.pack(fill=tk.X, padx=15, pady=(8, 0))

		tk.Label(
			entete,
			text=f"{'Titre':<22}  {'Artiste':<17}  {'Album':<17}  {'Durée':<9}  Format",
			font="TkFixedFont",
			bg="#e2e8f0",
			fg="#1e293b",
			anchor=tk.W,
			padx=0,
			pady=8,
		).pack(fill=tk.X)

		self.files_list = tk.Listbox(
			cadreBibliotheque,
			width=65,
			height=20,
			font="TkFixedFont",
			bg="#f1f5f9",
			fg="#1e293b",
			selectbackground="#b7d2f5",
			selectforeground="#1e293b",
		)
		self.files_list.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 10))

		# Affichage du dossier ouvert.
		self.directory_label = tk.Label(cadreBibliotheque, text="", bg="#ffffff", fg="#475569", justify=tk.LEFT)
		self.directory_label.pack(padx=15, pady=5)

		# Méthode de la fenêtre principale utilisée pour afficher les informations.
		self.on_file_selected = on_file_selected

		# Ligne contenant les boutons sous la liste.
		self.cadreBoutons = tk.Frame(cadreBibliotheque, bg="#ffffff")
		self.cadreBoutons.pack(padx=15, pady=5)

		self.files_list.bind("<<ListboxSelect>>",lambda event: self.show_selected_metadata(),)


	def show_selected_metadata(self):
		"""
		@brief Demande l'affichage des métadonnées du morceau sélectionné.
		"""
		# Appel de la méthode fournie par la fenêtre principale.
		self.on_file_selected()