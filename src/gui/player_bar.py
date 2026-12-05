"""
@brief Affiche la barre de lecture en bas de la fenêtre
"""

from pathlib import Path
from tkinter import messagebox
import tkinter as tk


class PlayerBar:
	"""
	@brief Gère l'affichage et les commandes de lecture
	"""

	def __init__(self, cadreLecteur, library_manager, fenetre):
		"""
		@brief Crée les boutons du lecteur et la zone qui affiche le titre et l’artiste du morceau en cours
		@param cadreLecteur Cadre qui contient la barre de lecture
		@type cadreLecteur tkinter.Frame
		@param library_manager Service utilisé pour la lecture audio
		@param fenetre Fenêtre principale utilisée pour afficher les messages du lecteur et vérifier quand le morceau se termine
		"""
		self.library_manager = library_manager
		self.fenetre = fenetre
		self.lecture_en_pause = False
		self.files_en_lecture = []
		self.position_lecture = None
		self.chemin_initial = None
		self.lecture_auto = False

		# Identifiant de la prochaine vérification, utilisé pour l'annuler
		self.id_verification = None

		self.play_button = tk.Button(cadreLecteur, text="▶", width=4, font=("Arial", 16))
		self.next_button = tk.Button(cadreLecteur, text="▶|", width=4, font=("Arial", 16))

		cadreInfos = tk.Frame(cadreLecteur, bg="#f1f5f9")
		cadreInfos.pack(side=tk.LEFT,padx=(15, 5), pady=8)

		self.track_title = tk.Label(cadreInfos,text="Aucun morceau en cours", font=("Arial", 12, "bold"), bg="#f1f5f9")
		self.track_title.pack(anchor=tk.W)

		self.track_artist = tk.Label(cadreInfos,text="",font=("Arial", 10), fg="#475569",bg="#f1f5f9")
		self.track_artist.pack(anchor=tk.W)

		self.next_button.pack(side=tk.RIGHT,padx=(4, 15), pady=10)
		self.play_button.pack(side=tk.RIGHT,padx=(4, 0), pady=10)
		self.previous_button = tk.Button(cadreLecteur,text="|◀", width=4,font=("Arial", 16), state=tk.DISABLED)
		self.previous_button.pack(side=tk.RIGHT,padx=(4, 0), pady=10)

		self.next_button.config(command=self.changer_morceau,state=tk.DISABLED)
		self.previous_button.config(command=lambda: self.changer_morceau(-1))


	def update_track_buttons(self, position, nombre_morceaux):
		"""
		@brief Active ou désactive les boutons Précédent et Suivant
		@param position Indice du morceau en cours, à partir de 0, ou None
		@param nombre_morceaux Nombre de morceaux dans la liste de lecture
		"""
		# Au démarrage, position vaut None : les deux boutons restent désactives
		if position is not None:
			self.previous_button.config(state=tk.NORMAL)
		else:
			self.previous_button.config(state=tk.DISABLED)

		if position is not None and position + 1 < nombre_morceaux:
			self.next_button.config(state=tk.NORMAL)
		else:
			self.next_button.config(state=tk.DISABLED)

	def on_play_pause(self, audio_files, selection, en_playlist=False):
		"""
		@brief Lance le morceau sélectionné, met la lecture en pause ou la reprend
		@param audio_files Liste des chemins affichés au centre
		@param selection Indices des morceaux sélectionnés
		@param en_playlist Indique si les morceaux doivent s'enchaîner automatiquement
		"""
		try:
			chemin_selectionne = None
			if selection:
				chemin_selectionne = audio_files[selection[0]]

			chemin_en_cours = None
			if self.position_lecture is not None:
				chemin_en_cours = self.files_en_lecture[self.position_lecture]

			# Après suivant,la sélection peut rester sur le morceau de départ
			if chemin_selectionne is None or chemin_selectionne == chemin_en_cours or chemin_selectionne == self.chemin_initial:
				if self.lecture_en_pause:
					self.library_manager.resume_playback()
					self.lecture_en_pause = False
					self.play_button.config(text="⏸")
					return

				if self.library_manager.is_playing():
					self.library_manager.pause_playback()
					self.lecture_en_pause = True
					self.play_button.config(text="▶")
					return

			if chemin_selectionne is None:
				messagebox.showinfo("Lecture", "Sélectionne un morceau dans la liste.", parent=self.fenetre)
				return

			morceau = self.library_manager.play_track(chemin_selectionne)
			self.lecture_auto = en_playlist
			self.lecture_en_pause = False
			self.chemin_initial = chemin_selectionne

			#la copie permet de continuer dans la même liste après un changement de vue
			self.files_en_lecture = audio_files.copy()
			self.position_lecture = selection[0]

			self.show_track(morceau)
			self.update_track_buttons(self.position_lecture, len(self.files_en_lecture))
		except (OSError, ValueError) as erreur:
			messagebox.showwarning("Lecture impossible", str(erreur), parent=self.fenetre)

	def changer_morceau(self, decalage=1):
		"""
		@brief Lance le morceau suivant ou précédent dans la liste en cours
		@param decalage 1 pour avancer, -1 pour reculer
		"""
		if self.position_lecture is None:
			return

		nouvelle_position = self.position_lecture + decalage

		#Sur le premier morceau, Précédent relance la lecture au début
		if decalage == -1 and self.position_lecture == 0:
			nouvelle_position = 0

		# La liste de lecture s'arrête au premier et au dernier morceau
		if nouvelle_position < 0 or nouvelle_position >= len(self.files_en_lecture):
			return

		try:
			chemin = self.files_en_lecture[nouvelle_position]
			morceau = self.library_manager.play_track(chemin)
		except (OSError, ValueError) as erreur:
			messagebox.showwarning("Lecture impossible", str(erreur), parent=self.fenetre)
			return

		# On change la position seulement si le morceau a bien démarre
		self.position_lecture = nouvelle_position
		self.lecture_en_pause = False
		self.show_track(morceau)
		self.update_track_buttons(self.position_lecture, len(self.files_en_lecture))

	def verifier_fin_morceau(self):
		"""@brief Passe au morceau suivant quand le morceau en cours se termine"""
		# La vérification programmée vient de se déclencher
		self.id_verification = None

		# Une pause ne doit pas déclencher le passage au morceau suivant.
		if self.lecture_en_pause or self.library_manager.is_playing():
			self.id_verification = self.fenetre.after(300, self.verifier_fin_morceau)
			return

		self.play_button.config(text="▶")
		if self.position_lecture + 1 < len(self.files_en_lecture):
			self.changer_morceau()

	def show_track(self, morceau):
		"""
		@brief Affiche le morceau lancé et programme la vérification de sa fin
		@param morceau Morceau dont la lecture vient de démarrer
		"""
		titre = morceau.metadata.title or Path(morceau.file_path).stem
		artiste = morceau.metadata.artist or "Artiste inconnu"

		self.track_title.config(text=titre)
		self.track_artist.config(text=artiste)
		self.play_button.config(text="⏸")

		#on annule la vérification prévue pour le morceau précédent
		if self.id_verification is not None:
			self.fenetre.after_cancel(self.id_verification)
			self.id_verification = None

		if self.lecture_auto:
			self.id_verification = self.fenetre.after(300, self.verifier_fin_morceau)