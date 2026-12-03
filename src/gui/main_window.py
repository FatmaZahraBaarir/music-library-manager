"""
@brief Gère la fenêtre principale du gestionnaire musical.
"""

import tkinter as tk
from tkinter import filedialog, messagebox
from tkinterdnd2 import DND_FILES, COPY, REFUSE_DROP

from gui.home_view import HomeView
from gui.sidebar import Sidebar
from gui.player_bar import PlayerBar
from gui.library_view import LibraryView
from gui.metadata_panel import MetadataPanel
from gui.playlist_dialog import PlaylistDialog
from pathlib import Path

class MainWindow:
	"""
	@brief Réunit les différentes parties de l'interface.
	"""

	def __init__(self, fenetre, library_service):
		"""
		@brief Construit la fenêtre et affiche la bibliothèque au démarrage.

		@param fenetre Fenêtre de l'application.
		@type fenetre tkinter.Tk
		@param library_service Service utilisé pour les fichiers, les métadonnées et la lecture.
		@type library_service LibraryService
		"""
		self.fenetre = fenetre
		self.library_service = library_service

		# La liste affichée change quand l'utilisateur ouvre une playlist.
		self.audio_files = []
		self.selected_track = None
		self.cheminGlisse = None

		# Ces valeurs permettent de retrouver la bibliothèque au retour à l'accueil.
		self.fichiersBibliotheque = []
		self.dossierBibliotheque = ""

		# playlist désigne la playlist active. playlists contient celles du menu.
		self.playlist = None
		self.playlists = []

		self.fenetre.title("Gestionnaire de bibliothèque musicale")
		self.fenetre.geometry("1200x750")
		self.fenetre.minsize(1150, 640)

		cadreLecteur = tk.Frame(self.fenetre, bg="#f1f5f9", height=90)
		cadreLecteur.pack(side=tk.BOTTOM, fill=tk.X)
		self.player_bar = PlayerBar(cadreLecteur, self.library_service, self.fenetre)
		self.player_bar.play_button.config(command=self.on_play_pause)

		cadreEntete = tk.Frame(self.fenetre, bg="#f1f5f9")
		cadreEntete.pack(side=tk.TOP, fill=tk.X)
		self.home_view = HomeView(cadreEntete)

		cadreMenu = tk.Frame(self.fenetre, bg="#dbe5f2", width=200)
		cadreMenu.pack(side=tk.LEFT, fill=tk.Y)
		self.sidebar = Sidebar(cadreMenu, self.on_create_playlist, self.on_home, self.on_create_default_playlist)

		# Le cadre principal accueille la vue centrale et le panneau de droite.
		self.cadrePrincipal = tk.Frame(self.fenetre, bg="#ffffff")
		self.cadrePrincipal.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

		# on_home() construit les vues lors du premier affichage.
		self.cadreBibliotheque = None
		self.metadata_panel = None
		self.metadata_form = None

		self.metadata_message = tk.StringVar()
		self.metadata_message.set("Aucun morceau sélectionné")

		self.on_home()

	def create_metadata_panel(self):
		"""@brief Installe le panneau de métadonnées dans la fenêtre."""
		self.metadata_panel = MetadataPanel(self.cadrePrincipal, self.metadata_message, self.on_save_metadata, self.on_search_lyrics, self.on_search_cover,self.on_show_album_info)

		# La fenêtre utilise ce formulaire pour afficher et enregistrer les valeurs.
		self.metadata_form = self.metadata_panel.metadata_form

	def on_open_file(self):
		"""@brief Ouvre les fichiers audio choisis et les affiche dans la bibliothèque."""
		cheminsFichiers = filedialog.askopenfilenames(parent=self.fenetre, title="Ouvrir des morceaux",filetypes=[("Fichiers audio", "*.mp3 *.flac")])

		if not cheminsFichiers:
			return

		# La copie permet de retrouver ces fichiers au retour à la bibliothèque.
		self.audio_files = list(cheminsFichiers)
		self.fichiersBibliotheque = self.audio_files.copy()
		self.dossierBibliotheque = ""
		self.playlist = None
		self.reset_metadata()

		nombreFichiers = len(self.audio_files)
		if nombreFichiers == 1:
			self.dossierBibliotheque = str(Path(self.audio_files[0]).parent)

		self.show_library()

		if nombreFichiers > 1:
			self.library_view.directory_label.config(text=f"{nombreFichiers} morceaux sélectionnés")

	def on_play_pause(self):
		"""@brief Transmet la sélection et la vue active au lecteur."""
		selection = ()

		# La liste peut avoir été fermée pour afficher le formulaire de création.
		if hasattr(self, "library_view"):
			listeMorceaux = self.library_view.files_list
			if listeMorceaux.winfo_exists():
				selection = listeMorceaux.curselection()

		en_playlist = self.playlist is not None
		self.player_bar.on_play_pause(self.audio_files, selection, en_playlist)

	def on_create_default_playlist(self):
		"""@brief Génère et sauvegarde la playlist par défaut du dossier choisi."""
		cheminDossier = filedialog.askdirectory(parent=self.fenetre, title="Choisir le dossier de musique")
		if not cheminDossier:
			return

		cheminPlaylist = Path(cheminDossier) / "default_playlist.xspf"

		# Demande une confirmation avant d'écraser une playlist existante.
		if cheminPlaylist.exists():
			confirmation = messagebox.askyesno("Remplacer la playlist","Le fichier default_playlist.xspf existe déjà. Le remplacer ?",parent=self.fenetre)
			if not confirmation:
				return

		try:
			playlist = self.library_service.create_playlist_from_directory(cheminDossier, cheminPlaylist)
		except (OSError, ValueError) as erreur:
			messagebox.showwarning("Création impossible", str(erreur), parent=self.fenetre)
			return

		self.on_playlist_created(playlist)

	def on_open_folder(self):
		"""@brief Affiche les morceaux trouvés dans le dossier et ses sous-dossiers."""
		cheminDossier = filedialog.askdirectory(parent=self.fenetre, title="Choisir un dossier de musique")
		if not cheminDossier:
			return

		try:
			fichiersAudio = self.library_service.find_audio_files(cheminDossier)
		except ValueError as erreur:
			messagebox.showwarning("Dossier inaccessible", str(erreur), parent=self.fenetre)
			return

		# La copie permet de retrouver ce dossier après avoir consulté une playlist.
		self.audio_files = fichiersAudio
		self.fichiersBibliotheque = self.audio_files.copy()
		self.dossierBibliotheque = cheminDossier
		self.playlist = None
		self.reset_metadata()
		self.show_library()

		if not fichiersAudio:
			messagebox.showinfo("Aucun morceau", "Aucun fichier MP3 ou FLAC reconnu dans ce dossier.",parent=self.fenetre)

	def on_file_selected(self):
		"""@brief Affiche le chemin et les métadonnées du morceau choisi."""
		selection = self.library_view.files_list.curselection()
		if not selection:
			return

		# Le chemin reste visible même si le service ne peut pas lire les métadonnées.
		cheminFichier = self.audio_files[selection[0]]
		self.library_view.file_path_var.set(f"Fichier : {Path(cheminFichier).absolute()}")
		self.library_view.file_path_label.pack(fill=tk.X, padx=15, pady=5)

		if self.metadata_panel is None:
			self.create_metadata_panel()

		self.metadata_panel.afficher_bouton_pochette(False)

		self.metadata_panel.effacer_pochette()

		self.metadata_panel.afficher_paroles("Cliquez sur « Paroles » pour lancer la recherche.")
		try:
			self.selected_track = self.library_service.read_track(cheminFichier)
		except ValueError as erreur:
			self.selected_track = None
			self.metadata_form.clear_fields()
			self.metadata_message.set(str(erreur))
			return

		self.metadata_form.display_metadata(self.selected_track.metadata)
		self.metadata_message.set("")

		# Cherche la pochette du morceau avec le service.
		try:
			pochette = self.library_service.cover_service.find_local_cover(self.selected_track)
		except ValueError:
			return

		if pochette is None:
			self.metadata_panel.afficher_bouton_pochette(True)
			return

		if pochette.mime_type == "image/png":
			self.metadata_panel.afficher_pochette(pochette.data)

		cheminImage = pochette.source

		# Enregistre les images intégrées aux tags à côté du morceau.
		if pochette.source in ("embedded:mp3", "embedded:flac"):
			try:
				cheminImage = self.library_service.save_cover_for_track(self.selected_track, pochette)
			except (OSError, ValueError) as erreur:
				messagebox.showwarning("Pochette non enregistrée", str(erreur), parent=self.fenetre)
				return

		if pochette.mime_type == "image/jpeg":
			self.metadata_panel.afficher_pochette_jpeg(cheminImage)

	def on_search_cover(self):
		"""@brief Cherche une pochette sur Internet et demande sa validation."""
		morceau = self.selected_track
		if morceau is None:
			return

		self.metadata_panel.messageRecherche.config(text="Recherche de la pochette…")
		self.fenetre.update_idletasks()

		try:
			pochette = self.library_service.find_cover_for_track(morceau)
		except (OSError, ValueError) as erreur:
			messagebox.showwarning("Recherche de pochette", str(erreur), parent=self.fenetre)
			return
		finally:
			self.metadata_panel.messageRecherche.config(text="")

		if pochette is None:
			messagebox.showinfo("Pochette indisponible", "Aucune pochette trouvée pour cet album.", parent=self.fenetre)
			return

		try:
			if pochette.mime_type == "image/jpeg":
				if not self.metadata_panel.afficher_pochette_jpeg(pochette.data):
					messagebox.showwarning("Pochette illisible", "Impossible d’afficher l’aperçu.", parent=self.fenetre)
					return
			else:
				self.metadata_panel.afficher_pochette(pochette.data)
		except tk.TclError:
			messagebox.showwarning("Pochette illisible", "Impossible d’afficher l’aperçu.", parent=self.fenetre)
			return

		# Affiche l'aperçu avant de demander la confirmation.
		self.fenetre.update_idletasks()
		confirmation = messagebox.askyesno("Valider la pochette", "Enregistrer cette pochette ?", parent=self.fenetre)
		if not confirmation:
			self.metadata_panel.effacer_pochette()
			return

		try:
			self.library_service.save_cover_for_track(morceau, pochette)
		except (OSError, ValueError) as erreur:
			messagebox.showwarning("Pochette non enregistrée", str(erreur), parent=self.fenetre)
			return

		self.metadata_panel.afficher_bouton_pochette(False)

	def on_search_lyrics(self):
		"""@brief Affiche les paroles du morceau lu ou sélectionné."""
		morceau = self.selected_track

		# Donne la priorité au morceau chargé dans le lecteur.
		if self.library_service.is_playing() or self.player_bar.lecture_en_pause:
			morceau = self.library_service.audio_service.current_track

		if morceau is None:
			self.metadata_panel.afficher_paroles("Sélectionnez un morceau pour rechercher ses paroles.")
			return

		self.metadata_panel.afficher_paroles("Recherche en cours…")
		self.fenetre.update_idletasks()

		try:
			album = self.library_service.fetch_album_for_track(morceau)
		except ValueError as erreur:
			self.metadata_panel.afficher_paroles(str(erreur))
			return

		# Retrouve la piste de l'album grâce au titre du fichier audio.
		titre = (morceau.metadata.title or "").strip().casefold()
		for piste in album.tracks:
			if piste.title.strip().casefold() == titre:
				paroles = piste.lyrics or "Paroles indisponibles."
				self.metadata_panel.afficher_paroles(f"{piste.title}\n\n{paroles}")
				return

		self.metadata_panel.afficher_paroles("Ce titre n’a pas été retrouvé dans l’album.")


	def on_show_album_info(self):
		"""@brief Recherche l'album du morceau sélectionné et affiche sa fiche."""
		morceau = self.selected_track
		if morceau is None:
			messagebox.showinfo("Informations de l’album", "Sélectionne d’abord un morceau.", parent=self.fenetre)
			return

		self.metadata_panel.messageRecherche.config(text="Recherche des informations de l’album…")
		self.fenetre.update_idletasks()

		try:
			album = self.library_service.fetch_album_for_track(morceau)
		except ValueError as erreur:
			messagebox.showwarning("Informations de l’album", str(erreur), parent=self.fenetre)
			return
		finally:
			self.metadata_panel.messageRecherche.config(text="")

			self.metadata_panel.afficher_infos_album(self.fenetre, album)

	def on_save_metadata(self):
		"""@brief Enregistre les modifications après confirmation."""
		if self.selected_track is None:
			self.metadata_message.set("Sélectionnez un morceau avant d'enregistrer.")
			return

		confirmation = messagebox.askyesno("Enregistrer les métadonnées","Voulez-vous enregistrer les modifications dans ce fichier audio ?",parent=self.fenetre)
		if not confirmation:
			return

		morceau = self.selected_track
		formulaire = self.metadata_form
		titre = formulaire.title_var.get()
		artiste = formulaire.artist_var.get()
		album = formulaire.album_var.get()
		numeroPiste = formulaire.track_number_var.get()
		annee = formulaire.year_var.get()

		try:
			metadata = self.library_service.update_metadata_from_text(morceau.file_path, titre, artiste, album,numeroPiste, annee)
		except ValueError as erreur:
			self.metadata_message.set(str(erreur))
			return

		# La liste doit aussi être actualisée pour afficher le nouveau titre.
		morceau.metadata = metadata
		formulaire.display_metadata(metadata)
		self.metadata_message.set("Métadonnées enregistrées.")

		dossier = self.dossierBibliotheque if self.playlist is None else ""
		self.library_view.refresh_tracks(self.audio_files, self.library_service.read_track, dossier)

	def on_create_playlist(self):
		"""@brief Affiche le formulaire de création au centre."""
		# Le formulaire prend la place de la liste des morceaux.
		self.cadreBibliotheque.destroy()
		if self.metadata_panel is None:
			self.create_metadata_panel()

		self.cadreBibliotheque = tk.Frame(self.cadrePrincipal, bg="#ffffff")
		self.cadreBibliotheque.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=10)

		self.playlist_form = PlaylistDialog(self.cadreBibliotheque, self.library_service, self.on_playlist_created,self.on_home)
		self.sidebar.update_navigation("creation")

	def show_library(self, accueil=True):
		"""
		@brief Affiche les morceaux de la bibliothèque ou d'une playlist.

		@param accueil True pour afficher la bibliothèque, False pour une playlist.
		"""
		if not accueil and self.metadata_panel is None:
			self.create_metadata_panel()

		# Le cadre central peut contenir une ancienne liste ou le formulaire de création.
		if self.cadreBibliotheque is not None:
			self.cadreBibliotheque.destroy()
		self.cadreBibliotheque = tk.Frame(self.cadrePrincipal, bg="#ffffff")
		self.cadreBibliotheque.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=10)

		self.library_view = LibraryView(self.cadreBibliotheque, self.on_file_selected)
		if accueil:
			self.library_view.files_list.drag_source_register(1, DND_FILES)
			self.library_view.files_list.dnd_bind("<<DragInitCmd>>", self.on_drag_track)
			self.library_view.files_list.dnd_bind("<<DragEndCmd>>", self.on_drag_end)

			# Le menu Ouvrir appartient à la vue Bibliothèque.
			self.home_view.creer_menu_ouverture(self.library_view.cadreTitre, self.on_open_folder, self.on_open_file,self.on_load_playlist)
			self.library_view.files_list.config(height=10)
			message = "Aucun morceau chargé.\nUtilisez « Ouvrir » pour choisir des fichiers ou un dossier."
			dossier = self.dossierBibliotheque
		else:
			message = "Cette playlist est vide.\nGlissez un morceau de la bibliothèque sur son nom à gauche,\nou utilisez « Gérer les morceaux »."
			dossier = ""

		self.library_view.display_tracks(self.audio_files, self.library_service.read_track, dossier, message)

		if accueil:
			if dossier:
				self.library_view.directory_label.config(text=f"Dossier : {dossier} ({len(self.audio_files)} fichier(s))")
			self.sidebar.update_navigation("accueil")

	def on_playlist_created(self, playlist):
		"""
		@brief Ajoute une playlist au menu et l'affiche.

		@param playlist Playlist créée ou chargée.
		@type playlist Playlist
		"""
		self.playlists.append(playlist)
		self.sidebar.add_playlist_button(playlist, self.on_open_playlist, self.on_drop_files)
		self.on_open_playlist(playlist)

	def on_open_playlist(self, playlist):
		"""
		@brief Affiche les morceaux et les commandes de la playlist.

		@param playlist Playlist à afficher.
		@type playlist Playlist
		"""
		self.playlist = playlist

		# La liste centrale utilise les chemins dans l'ordre de la playlist.
		self.audio_files = []
		for morceau in playlist.tracks:
			self.audio_files.append(morceau.file_path)

		self.reset_metadata()
		self.show_library(False)
		self.library_view.show_playlist_controls(playlist.name, self.on_add_track, self.on_remove_track,self.on_rename_playlist, self.on_save_playlist)
		self.sidebar.update_navigation("playlist", playlist)

	def on_rename_playlist(self):
		"""@brief Ouvre la fenêtre de renommage de la playlist active."""
		if self.playlist is None:
			return

		PlaylistDialog.show_rename_dialog(self.fenetre, self.playlist, self.appliquer_nom)

	def appliquer_nom(self, playlist, nouveauNom):
		"""
		@brief Actualise le nom de la playlist dans le menu et au-dessus de la liste.

		@param playlist Playlist à renommer.
		@param nouveauNom Nom validé dans la fenêtre de renommage.
		"""
		playlist.name = nouveauNom

		for playlistAssociee, _, bouton in self.sidebar.boutonsPlaylists:
			if playlistAssociee is playlist:
				bouton.config(text=nouveauNom)

		self.library_view.files_label.config(text=nouveauNom)

	def on_save_playlist(self):
		"""@brief Enregistre la playlist active dans un fichier XSPF."""
		if self.playlist is None:
			messagebox.showwarning("Aucune playlist", "Créez ou ouvrez une playlist avant d'enregistrer.",parent=self.fenetre)
			return

		# Propose un nom de fichier à partir du nom de la playlist.
		nomFichier = self.playlist.name
		if not nomFichier.lower().endswith(".xspf"):
			nomFichier += ".xspf"

		cheminPlaylist = filedialog.asksaveasfilename(parent=self.fenetre, title="Enregistrer la playlist",initialfile=nomFichier, defaultextension=".xspf",filetypes=[("Playlist XSPF", "*.xspf")])
		if not cheminPlaylist:
			return

		try:
			self.library_service.save_playlist(self.playlist, cheminPlaylist)
		except (ValueError, OSError) as erreur:
			messagebox.showwarning("Enregistrement impossible", str(erreur), parent=self.fenetre)
			return

		messagebox.showinfo("Playlist enregistrée", "La playlist a été enregistrée.", parent=self.fenetre)

	def on_load_playlist(self):
		"""@brief Ouvre une playlist enregistrée dans un fichier XSPF."""
		cheminPlaylist = filedialog.askopenfilename(parent=self.fenetre, title="Ouvrir une playlist",filetypes=[("Playlist XSPF", "*.xspf")])
		if not cheminPlaylist:
			return

		# Si le fichier est déjà ouvert, on évite d'ajouter un deuxième bouton.
		for playlistOuverte in self.playlists:
			if str(playlistOuverte.file_path) == cheminPlaylist:
				self.on_open_playlist(playlistOuverte)
				return

		try:
			playlist = self.library_service.load_playlist(cheminPlaylist)
		except (ValueError, OSError) as erreur:
			messagebox.showwarning("Ouverture impossible", str(erreur), parent=self.fenetre)
			return

		self.on_playlist_created(playlist)

	def reset_metadata(self):
		"""@brief Efface le morceau sélectionné et vide le formulaire."""
		self.selected_track = None

		# Au démarrage, le formulaire peut ne pas encore exister.
		if self.metadata_form is not None:
			self.metadata_form.clear_fields()

		self.metadata_message.set("Aucun morceau sélectionné")

		if self.metadata_panel is not None:
			self.metadata_panel.afficher_bouton_pochette(False)
			self.metadata_panel.effacer_pochette()
			self.metadata_panel.afficher_paroles("Sélectionnez un morceau pour rechercher ses paroles.")

	def on_home(self):
		"""@brief Réaffiche la bibliothèque avec les fichiers déjà ouverts."""
		self.playlist = None
		self.audio_files = self.fichiersBibliotheque.copy()
		self.reset_metadata()

		if self.metadata_panel is None:
			self.create_metadata_panel()

		self.show_library()

	def on_add_track(self):
		"""@brief Ajoute les fichiers audio choisis à la playlist active."""
		if self.playlist is None:
			return

		cheminsFichiers = filedialog.askopenfilenames(parent=self.fenetre, title="Ajouter des morceaux",filetypes=[("Fichiers audio", "*.mp3 *.flac")])
		if not cheminsFichiers:
			return

		morceauxAjoutes, nombreErreurs = PlaylistDialog.add_tracks(self.library_service, self.playlist, cheminsFichiers)
		self.on_open_playlist(self.playlist)

		nombreAjoutes = len(morceauxAjoutes)
		message = str(nombreAjoutes) + " morceau(x) ajouté(s)."
		if nombreErreurs > 0:
			message += "\n" + str(nombreErreurs) + " fichier(s) déjà présents ou illisibles."

		messagebox.showinfo("Ajout des morceaux", message, parent=self.fenetre)

	def on_drag_track(self, event):
		"""@brief Transmet le chemin du morceau sélectionné dans la bibliothèque."""
		self.cheminGlisse = None
		selection = self.library_view.files_list.curselection()
		if not selection:
			return REFUSE_DROP

		self.cheminGlisse = str(Path(self.audio_files[selection[0]]).resolve())
		return COPY, DND_FILES, (self.cheminGlisse,)

	def on_drag_end(self, event):
		"""@brief Efface le morceau glissé à la fin ou à l'annulation du geste."""
		self.cheminGlisse = None

	def on_drop_files(self, event, playlist): #enzo
		"""@brief Ajoute seulement un morceau glissé depuis la bibliothèque."""
		if self.cheminGlisse is None:
			return REFUSE_DROP

		chemin = self.cheminGlisse
		self.cheminGlisse = None

		try:
			self.library_service.add_track_to_playlist(playlist, chemin)
		except ValueError as erreur:
			messagebox.showwarning("Ajout des morceaux", str(erreur), parent=self.fenetre)
		else:
			messagebox.showinfo("Ajout des morceaux", f"Morceau ajouté à {playlist.name}.", parent=self.fenetre)

		return COPY

	def on_remove_track(self):
		"""@brief Retire le morceau sélectionné de la playlist active."""
		if self.playlist is None:
			return

		selection = self.library_view.files_list.curselection()
		if not selection:
			messagebox.showwarning("Aucun morceau sélectionné", "Sélectionnez un morceau à retirer.",parent=self.fenetre)
			return

		# Le retrait modifie seulement la playlist. Le fichier audio reste sur le disque.
		try:
			self.library_service.remove_track_from_playlist(self.playlist, selection[0])
		except IndexError:
			messagebox.showwarning("Retrait impossible", "Le morceau sélectionné n'existe plus dans la playlist.",parent=self.fenetre)
			return

		self.on_open_playlist(self.playlist)
