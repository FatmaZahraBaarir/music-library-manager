"""
@brief Affiche la barre de lecture en bas de la fenêtre.
"""

import tkinter as tk
from pathlib import Path


class PlayerBar:
	"""
	@brief Regroupe les boutons Lire et Arrêter.
	"""

	def show_track(self, morceau):
		titre = morceau.metadata.title or Path(morceau.file_path).stem
		artiste = morceau.metadata.artist or "Artiste inconnu"

		self.track_title.config(text=titre)
		self.track_artist.config(text=artiste)

		duree = "--:--"
		if morceau.duration_seconds is not None:
			secondes = int(morceau.duration_seconds)
			minutes = secondes // 60
			secondes = secondes % 60
			duree = f"{minutes}:{secondes:02d}"

		self.duration_label.config(text=duree)

	def __init__(self, cadreLecteur):
		"""
		@brief Crée les boutons du lecteur.

		@param cadreLecteur Cadre de la barre de lecture.
		@type cadreLecteur tkinter.Frame
		"""
		# Bouton de lecture, pas encore relié au service audio.
		self.play_button = tk.Button(cadreLecteur, text="▶", width=4, font=("Arial", 16))
		self.next_button = tk.Button(cadreLecteur, text="▶|", width=4, font=("Arial", 16))

		infos = tk.Frame(cadreLecteur, bg="#f1f5f9")
		infos.pack(side=tk.LEFT, padx=(15, 5), pady=8)

		self.track_title = tk.Label(
			infos, text="Aucun morceau en cours",
			font=("Arial", 12, "bold"), bg="#f1f5f9",
		)
		self.track_title.pack(anchor=tk.W)

		self.track_artist = tk.Label(
			infos, text="", font=("Arial", 10),
			fg="#475569", bg="#f1f5f9",
		)
		self.track_artist.pack(anchor=tk.W)

		self.next_button.pack(side=tk.RIGHT, padx=(4, 15), pady=10)
		self.play_button.pack(side=tk.RIGHT, padx=(4, 0), pady=10)
		self.previous_button = tk.Button(
			cadreLecteur,
			text="|◀",
			width=4,
			font=("Arial", 16),
			state=tk.DISABLED,
		)
		self.previous_button.pack(side=tk.RIGHT, padx=(4, 0), pady=10)

		self.duration_label = tk.Label(
			cadreLecteur,
			text="--:--",
			font=("Arial", 10),
			bg="#f1f5f9",
			fg="#475569",
		)

		self.progress_scale = tk.Scale(
			cadreLecteur,
			from_=0,
			to=1,
			orient=tk.HORIZONTAL,
			resolution=0.1,
			showvalue=False,
			state=tk.DISABLED,
		)
		self.progress_scale.pack(
			side=tk.LEFT, fill=tk.X, expand=True, padx=20, pady=10
		)