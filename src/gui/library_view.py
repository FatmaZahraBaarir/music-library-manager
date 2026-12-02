"""
@brief Affiche la bibliothèque musicale.
"""

import tkinter as tk
from pathlib import Path

class LibraryView:
	"""
	@brief Affiche les fichiers audio et permet de choisir un morceau.
	"""

	def __init__(self, cadreBibliotheque, on_file_selected):
		"""
		@brief Construit la liste des morceaux et les zones d'information.

		@param cadreBibliotheque Cadre qui contient la liste.
		@type cadreBibliotheque tkinter.Frame
		@param on_file_selected Action appelée quand un morceau est sélectionné.
		"""
		# Le titre et le menu de la vue partagent la même ligne.
		self.cadreTitre = tk.Frame(cadreBibliotheque, bg="#ffffff")
		self.cadreTitre.pack(fill=tk.X, padx=15, pady=(10, 5))

		self.files_label = tk.Label(self.cadreTitre, text="Morceaux", font=("Arial", 14), bg="#ffffff", fg="#1e293b")
		self.files_label.pack(side=tk.LEFT)

		self.directory_label = tk.Label(cadreBibliotheque, text="", bg="#ffffff", fg="#475569", justify=tk.LEFT)
		self.directory_label.pack(padx=15, pady=5)

		# La police à chasse fixe aligne les colonnes de l'en-tête et de la liste.
		cadreEntete = tk.Frame(cadreBibliotheque, bg="#e2e8f0")
		cadreEntete.pack(fill=tk.X, padx=15, pady=(8, 0))

		texteEntete = f"{'Titre':<22}  {'Artiste':<17}  {'Album':<17}  {'Durée':<9}  Format"
		labelEntete = tk.Label(cadreEntete, text=texteEntete, font="TkFixedFont", bg="#e2e8f0", fg="#1e293b",anchor=tk.W, padx=0, pady=8)
		labelEntete.pack(fill=tk.X)

		self.files_list = tk.Listbox(cadreBibliotheque, width=65, height=20, font="TkFixedFont", bg="#f1f5f9",fg="#1e293b", selectbackground="#b7d2f5", selectforeground="#1e293b")
		self.files_list.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 10))

		# Le chemin du fichier apparaît sous la liste lors de la sélection.
		self.file_path_var = tk.StringVar(master=cadreBibliotheque)
		self.file_path_label = tk.Label(cadreBibliotheque, textvariable=self.file_path_var, bg="#ffffff", fg="#475569",anchor=tk.W)

		# Ce cadre reçoit le bouton Enregistrer dans la vue playlist.
		self.cadreBoutons = tk.Frame(cadreBibliotheque, bg="#ffffff")

		# Quand un morceau est sélectionné, la fenêtre principale affiche ses métadonnées.
		self.files_list.bind("<<ListboxSelect>>", lambda event: on_file_selected())


	def display_tracks(self, audio_files, read_track, dossier, message_vide):
		"""
		@brief Prépare et affiche les lignes des morceaux.

		@param audio_files Chemins des fichiers à afficher.
		@param read_track Action qui lit les informations d'un morceau.
		@param dossier Dossier de référence pour les chemins relatifs, ou chaîne vide.
		@param message_vide Texte affiché quand la liste est vide.
		"""
		if not audio_files:
			labelVide = tk.Label(self.files_list, text=message_vide, bg="#f1f5f9", fg="#475569")
			labelVide.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
			return

		for cheminFichier in audio_files:
			chemin = Path(cheminFichier)
			nomAffiche = chemin.name

			if dossier:
				try:
					nomAffiche = str(chemin.relative_to(dossier))
				except ValueError:
					# Hors du dossier affiché, on utilise le nom du fichier.
					nomAffiche = chemin.name

			# Ces valeurs sont réinitialisées pour chaque ligne.
			artiste = "—"
			album = "—"
			duree = "—"
			format_audio = "-"

			try:
				morceau = read_track(cheminFichier)
				format_audio = morceau.format.value.upper()
				titre = morceau.metadata.title or nomAffiche
				artiste = morceau.metadata.artist or "—"
				album = morceau.metadata.album_title or "—"

				if morceau.duration_seconds is not None:
					secondes = int(morceau.duration_seconds)
					minutes = secondes // 60
					secondes = secondes % 60
					duree = f"{minutes}:{secondes:02d}"
			except ValueError:
				# Un fichier illisible reste affiché sous son nom.
				titre = nomAffiche

			# Seul le texte affiché est tronqué pour tenir dans les colonnes.
			ligne = f"{titre[:22]:<22}  {artiste[:17]:<17}  {album[:17]:<17}  {duree:<9}  {format_audio}"
			self.files_list.insert(tk.END, ligne)


	def refresh_tracks(self, audio_files, read_track, dossier):
		"""
		@brief Actualise la liste en conservant la sélection et le défilement.

		@param audio_files Chemins des fichiers à afficher.
		@param read_track Action qui lit les informations d'un morceau.
		@param dossier Dossier de référence pour les chemins relatifs, ou chaîne vide.
		"""
		# La liste peut avoir été fermée pour afficher le formulaire de création.
		if not self.files_list.winfo_exists():
			return

		selection = self.files_list.curselection()
		positionDefilement = self.files_list.yview()[0]

		self.files_list.delete(0, tk.END)
		self.display_tracks(audio_files, read_track, dossier, "")

		for indice in selection:
			self.files_list.selection_set(indice)

		self.files_list.yview_moveto(positionDefilement)

	def show_playlist_controls(self, nom_playlist, ajouter, retirer, renommer, enregistrer):
		"""
		@brief Affiche le nom et les commandes de la playlist ouverte.

		@param nom_playlist Nom de la playlist affichée.
		@param ajouter Action d'ajout de morceaux.
		@param retirer Action de retrait du morceau sélectionné.
		@param renommer Action de renommage de la playlist.
		@param enregistrer Action d'enregistrement de la playlist.
		"""
		self.files_label.config(text=nom_playlist)

		# La playlist peut contenir des morceaux de plusieurs dossiers.
		self.directory_label.pack_forget()

		# Enregistrer est centré entre la ligne du titre et le tableau.
		self.cadreBoutons.pack(after=self.cadreTitre, fill=tk.X, padx=15, pady=(0, 5))

		boutonGestion = tk.Menubutton(self.cadreTitre, text="Gérer les morceaux ▾", relief=tk.RAISED)
		boutonGestion.pack(side=tk.RIGHT, padx=20, pady=15)

		menuMorceaux = tk.Menu(boutonGestion, tearoff=False)
		menuMorceaux.add_command(label="Ajouter des morceaux", command=ajouter)
		menuMorceaux.add_command(label="Retirer le morceau sélectionné", command=retirer)
		menuMorceaux.add_separator()
		menuMorceaux.add_command(label="Renommer la playlist", command=renommer)
		boutonGestion.config(menu=menuMorceaux)

		boutonEnregistrer = tk.Button(self.cadreBoutons, text="Enregistrer la playlist", command=enregistrer)
		boutonEnregistrer.pack(padx=5)