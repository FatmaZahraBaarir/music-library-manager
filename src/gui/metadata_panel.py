"""
@brief Affiche le panneau de droite de la bibliothèque.
"""

import tkinter as tk

from gui.metadata_dialog import MetadataForm


class MetadataPanel:
	"""
	@brief Regroupe la zone de pochette et les onglets Métadonnées et Paroles.
	"""

	def __init__(self, cadreParent, metadata_message, on_save_metadata):
		"""
		@brief Construit le panneau et affiche l'onglet Métadonnées.

		@param cadreParent Cadre principal qui contient le panneau.
		@param metadata_message Variable contenant le message du formulaire.
		@param on_save_metadata Action appelée par le bouton Enregistrer.
		"""
		self.cadre = tk.Frame(cadreParent, bg="#ffffff")
		self.cadre.pack(side=tk.RIGHT, fill=tk.Y, padx=15, pady=10)

		# La zone affiche un message tant qu'aucune pochette n'est disponible.
		pochette = tk.Canvas(self.cadre, width=160, height=160, bg="#f1f5f9")
		pochette.pack(pady=10)
		pochette.create_text(80, 80, text="Pochette indisponible")

		cadreOnglets = tk.Frame(self.cadre, bg="#ffffff")
		cadreOnglets.pack(fill=tk.X)

		boutonMetadonnees = tk.Button(cadreOnglets, text="Métadonnées", command=lambda: self.afficher_onglet("metadonnees"))
		boutonMetadonnees.pack(side=tk.LEFT, fill=tk.X, expand=True)

		boutonParoles = tk.Button(cadreOnglets, text="Paroles", command=lambda: self.afficher_onglet("paroles"))
		boutonParoles.pack(side=tk.LEFT, fill=tk.X, expand=True)

		self.cadreOngletMetadonnees = tk.Frame(self.cadre, bg="#ffffff")
		self.cadreOngletParoles = tk.Frame(self.cadre, bg="#ffffff")

		messageFormulaire = tk.Label(self.cadreOngletMetadonnees, textvariable=metadata_message, bg="#ffffff")
		messageFormulaire.pack(pady=5)
		self.metadata_form = MetadataForm(self.cadreOngletMetadonnees, on_save_metadata)

		messageParoles = tk.Label(self.cadreOngletParoles, text="Paroles indisponibles", bg="#ffffff")
		messageParoles.pack(pady=15)

		self.afficher_onglet("metadonnees")


	def afficher_onglet(self, onglet):
		"""
		@brief Affiche le contenu de l'onglet choisi.

		@param onglet Nom de l'onglet à afficher.
		"""
		# Les deux onglets partagent le même emplacement sous la pochette.
		self.cadreOngletMetadonnees.pack_forget()
		self.cadreOngletParoles.pack_forget()

		if onglet == "metadonnees":
			self.cadreOngletMetadonnees.pack(fill=tk.X)
		else:
			self.cadreOngletParoles.pack(fill=tk.X)