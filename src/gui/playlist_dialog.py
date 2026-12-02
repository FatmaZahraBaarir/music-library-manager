"""
@brief Affiche le formulaire de création d'une playlist.
"""

import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path


class PlaylistDialog:
	"""
	@brief Permet de nommer une playlist et de choisir ses morceaux.
	"""

	def __init__(self, cadrePlaylist, library_service, on_playlist_created, on_cancel):
		"""
		@brief Construit le formulaire de création d'une playlist.

		@param cadrePlaylist Cadre qui contient le formulaire.
		@type cadrePlaylist tkinter.Frame
		@param library_service Service de la bibliothèque.
		@type library_service LibraryService
		@param on_playlist_created Action qui reçoit la playlist après validation.
		@param on_cancel Action appelée si l'utilisateur annule la création.
		"""
		self.library_service = library_service
		self.on_playlist_created = on_playlist_created

		# La playlist reçoit les morceaux avant la validation de son nom.
		self.playlist = self.library_service.create_empty_playlist("")

		self.titre_label = tk.Label(cadrePlaylist, text="Créer une playlist", font=("Arial", 16), bg="#ffffff",fg="#1e293b")
		self.titre_label.pack(pady=15)

		self.nom_label = tk.Label(cadrePlaylist, text="Nom de la playlist", bg="#ffffff", fg="#1e293b")
		self.nom_label.pack(pady=5)

		# Le champ du nom et le menu Ajouter partagent la même ligne.
		self.cadreChoix = tk.Frame(cadrePlaylist, bg="#ffffff")
		self.cadreChoix.pack(pady=10)

		self.nom_var = tk.StringVar()
		self.nom_entry = tk.Entry(self.cadreChoix, textvariable=self.nom_var, width=35, bg="#f1f5f9", fg="#1e293b")
		self.nom_entry.pack(side=tk.LEFT, padx=(0, 10))

		# L'utilisateur peut ajouter des fichiers ou explorer un dossier.
		self.ajouter_button = tk.Menubutton(self.cadreChoix, text="Ajouter", relief=tk.RAISED)
		self.ajouter_button.pack(side=tk.LEFT)

		self.menuAjout = tk.Menu(self.ajouter_button, tearoff=False)
		self.menuAjout.add_command(label="Des morceaux", command=self.choose_track)
		self.menuAjout.add_command(label="Un dossier", command=self.choose_folder)
		self.ajouter_button.config(menu=self.menuAjout)

		# Le compteur indique le total des morceaux ajoutés au formulaire.
		self.morceaux_list = tk.Listbox(cadrePlaylist, width=50, height=12, bg="#f1f5f9", fg="#1e293b")
		self.morceaux_list.pack(padx=10, pady=10)

		self.compteur_label = tk.Label(cadrePlaylist, text="Morceaux sélectionnés : 0", bg="#ffffff", fg="#475569")
		self.compteur_label.pack(pady=(0, 5))

		# Les boutons Créer et Annuler sont regroupés sous la liste.
		self.cadreValidation = tk.Frame(cadrePlaylist, bg="#ffffff")
		self.cadreValidation.pack(pady=10)

		self.creer_button = tk.Button(self.cadreValidation, text="Créer", command=self.create_playlist)
		self.creer_button.pack(side=tk.LEFT, padx=5)

		self.annuler_button = tk.Button(self.cadreValidation, text="Annuler", command=on_cancel)
		self.annuler_button.pack(side=tk.LEFT, padx=5)


	@staticmethod
	def add_tracks(library_service, playlist, chemins):
		"""
		@brief Ajoute les fichiers audio valides à la playlist.

		@param library_service Service utilisé pour ajouter un morceau.
		@param playlist Playlist à compléter.
		@param chemins Chemins des fichiers sélectionnés.
		@return Les morceaux ajoutés et le nombre de fichiers en erreur.
		"""
		morceauxAjoutes = []
		nombreErreurs = 0

		# Un fichier illisible est compté et la boucle passe au suivant.
		for chemin in chemins:
			try:
				morceau = library_service.add_track_to_playlist(playlist, chemin)
			except ValueError:
				nombreErreurs += 1
			else:
				morceauxAjoutes.append(morceau)
		return morceauxAjoutes, nombreErreurs


	def choose_track(self):
		"""@brief Ouvre la sélection de fichiers et ajoute les morceaux choisis."""
		cheminsFichiers = filedialog.askopenfilenames(title="Choisir des morceaux", filetypes=[("Fichiers audio", "*.mp3 *.flac")])
		if not cheminsFichiers:
			return
		morceauxAjoutes, nombreErreurs = self.add_tracks(self.library_service, self.playlist, cheminsFichiers)

		# Le formulaire affiche uniquement le nom des fichiers ajoutés.
		for morceau in morceauxAjoutes:
			nomFichier = Path(morceau.file_path).name
			self.morceaux_list.insert(tk.END, nomFichier)

		# Le compteur est cumulatif, tandis que le message concerne cet ajout.
		self.compteur_label.config(text=f"Morceaux sélectionnés : {len(self.playlist.tracks)}")

		nombreAjoutes = len(morceauxAjoutes)
		message = str(nombreAjoutes) + " morceau(x) ajouté(s)."
		if nombreErreurs > 0:
			message += "\n" + str(nombreErreurs) + " fichier(s) n'ont pas pu être lus."
		messagebox.showinfo("Ajout des morceaux", message)


	def choose_folder(self):
		"""@brief Ajoute les morceaux d'un dossier et de ses sous-dossiers."""
		cheminDossier = filedialog.askdirectory(title="Choisir un dossier de musique")

		if not cheminDossier:
			return

		# Le service explore les sous-dossiers et filtre les MP3 et FLAC.
		try:
			fichiersAudio = self.library_service.find_audio_files(cheminDossier)
		except ValueError as erreur:
			messagebox.showwarning("Dossier inaccessible", str(erreur))
			return

		if not fichiersAudio:
			messagebox.showinfo("Aucun morceau", "Aucun fichier MP3 ou FLAC reconnu dans ce dossier.")
			return

		morceauxAjoutes, nombreErreurs = self.add_tracks(self.library_service, self.playlist, fichiersAudio)
		dossier = Path(cheminDossier)

		# Le chemin relatif permet de voir dans quel sous-dossier se trouve chaque morceau.
		for morceau in morceauxAjoutes:
			cheminRelatif = str(Path(morceau.file_path).relative_to(dossier))
			self.morceaux_list.insert(tk.END, cheminRelatif)

		self.compteur_label.config(text=f"Morceaux sélectionnés : {len(self.playlist.tracks)}")

		nombreAjoutes = len(morceauxAjoutes)
		message = str(nombreAjoutes) + " morceau(x) ajouté(s)."
		if nombreErreurs > 0:
			message += "\n" + str(nombreErreurs) + " fichier(s) n'ont pas pu être lus."
		messagebox.showinfo("Ajout du dossier", message)


	def create_playlist(self):
		"""@brief Vérifie le nom et valide la playlist."""

		# Un nom composé uniquement d'espaces est traité comme un nom vide.
		nomPlaylist = self.nom_var.get().strip()

		if not nomPlaylist:
			messagebox.showwarning("Nom manquant", "Saisissez un nom pour la playlist.")
			return

		self.playlist.name = nomPlaylist
		self.on_playlist_created(self.playlist)


	@staticmethod
	def show_rename_dialog(fenetre, playlist, on_rename):
		"""
		@brief Ouvre la fenêtre de renommage avec le nom actuel.

		@param fenetre Fenêtre parente.
		@param playlist Playlist à renommer.
		@param on_rename Action appelée après validation du nom.
		"""
		fenetreNom = tk.Toplevel(fenetre)
		fenetreNom.title("Renommer la playlist")

		nomVar = tk.StringVar(master=fenetreNom)
		nomVar.set(playlist.name)

		labelNom = tk.Label(fenetreNom, text="Nouveau nom de la playlist")
		labelNom.pack(padx=15, pady=10)

		champNom = tk.Entry(fenetreNom, textvariable=nomVar, width=35)
		champNom.pack(padx=15, pady=5)

		cadreValidation = tk.Frame(fenetreNom)
		cadreValidation.pack(padx=15, pady=10)

		boutonValider = tk.Button(cadreValidation, text="Valider",command=lambda: PlaylistDialog.valider_nom(nomVar, fenetreNom, playlist, on_rename))
		boutonValider.pack(side=tk.LEFT, padx=5)

		boutonAnnuler = tk.Button(cadreValidation, text="Annuler", command=fenetreNom.destroy)
		boutonAnnuler.pack(side=tk.LEFT, padx=5)

		# Attend que la fenêtre soit visible avant de lui réserver les clics.
		fenetreNom.wait_visibility()
		fenetreNom.grab_set()


	@staticmethod
	def valider_nom(nomVar, fenetreNom, playlist, on_rename):
		"""
		@brief Vérifie le nouveau nom avant de le transmettre.

		@param nomVar Variable qui contient le nom saisi.
		@param fenetreNom Fenêtre de renommage.
		@param playlist Playlist à renommer.
		@param on_rename Action appelée avec la playlist et le nouveau nom.
		"""
		nouveauNom = nomVar.get().strip()

		# En cas de nom vide, la fenêtre reste ouverte pour corriger la saisie.
		if not nouveauNom:
			messagebox.showwarning("Nom manquant", "Saisissez un nom pour la playlist.", parent=fenetreNom)
			return

		on_rename(playlist, nouveauNom)
		fenetreNom.destroy()