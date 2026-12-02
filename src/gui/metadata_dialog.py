"""
@brief Affiche le formulaire des métadonnées.
"""

import tkinter as tk


class MetadataForm:
	"""
	@brief Regroupe les champs de modification des métadonnées.
	"""

	def __init__(self, cadreMetadonnees, on_save_metadata):
		"""
		@brief Crée les champs et le bouton Enregistrer.

		@param cadreMetadonnees Cadre qui contient le formulaire.
		@type cadreMetadonnees tkinter.Frame
		@param on_save_metadata Action appelée pour enregistrer les modifications.
		"""
		# La fenêtre principale lit ces variables au moment de la sauvegarde.
		self.title_var = self.create_field(cadreMetadonnees, "Modifier le titre")
		self.artist_var = self.create_field(cadreMetadonnees, "Artiste")
		self.album_var = self.create_field(cadreMetadonnees, "Album")
		self.track_number_var = self.create_field(cadreMetadonnees, "Numéro de piste")
		self.year_var = self.create_field(cadreMetadonnees, "Année")

		self.save_metadata_button = tk.Button(cadreMetadonnees, text="Enregistrer les modifications", command=on_save_metadata)
		self.save_metadata_button.pack(pady=5)

	def create_field(self, cadreMetadonnees, libelle):
		"""
		@brief Crée un champ de saisie avec son libellé.

		@param cadreMetadonnees Cadre qui contient le champ.
		@param libelle Texte affiché au-dessus du champ.
		@return Variable qui contient la valeur saisie.
		"""
		etiquette = tk.Label(cadreMetadonnees, text=libelle, bg="#ffffff", fg="#1e293b")
		etiquette.pack(pady=2)

		valeur = tk.StringVar(master=cadreMetadonnees)
		champ = tk.Entry(cadreMetadonnees, textvariable=valeur, width=30, bg="#f1f5f9", fg="#1e293b")
		champ.pack(pady=2)

		return valeur

	def clear_fields(self):
		"""@brief Vide les cinq champs du formulaire."""
		self.title_var.set("")
		self.artist_var.set("")
		self.album_var.set("")
		self.track_number_var.set("")
		self.year_var.set("")

	def display_metadata(self, metadata):
		"""
		@brief Affiche les métadonnées du morceau dans le formulaire.

		@param metadata Métadonnées du morceau.
		@type metadata Metadata
		"""
		# Les champs absents doivent rester vides après un changement de morceau.
		self.clear_fields()

		if metadata.title is not None:
			self.title_var.set(metadata.title)

		if metadata.artist is not None:
			self.artist_var.set(metadata.artist)

		if metadata.album_title is not None:
			self.album_var.set(metadata.album_title)

		if metadata.track_number is not None:
			self.track_number_var.set(str(metadata.track_number))

		if metadata.year is not None:
			self.year_var.set(str(metadata.year))