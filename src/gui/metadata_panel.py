"""
@brief Affiche le panneau de droite de la bibliothèque
"""

import tkinter as tk
from mmap import mmap
from tkinter import ttk
from cli.main import format_duration
import pygame

from gui.metadata_dialog import MetadataForm


class MetadataPanel:
	"""
	@brief Regroupe la zone de pochette et les onglets Métadonnées et Paroles
	"""

	def __init__(self, cadreParent, metadata_message, on_save_metadata, on_search_lyrics, on_search_cover,on_show_album_info):
		"""
		@brief Construit le panneau et affiche l'onglet Métadonnées
		@param cadreParent Cadre principal qui contient le panneau
		@param metadata_message Variable contenant le mesage du formulaire
		@param on_save_metadata Action appelée par le bouton Enregistrer
		@param on_search_lyrics Action appelée quand on ouvre l’onglet Paroles pour chercher les paroles du morceau
		@param on_search_cover Action appelée pour chercher une pochette sur Internet
		@param on_show_album_info Actio qui affiche les informations de l'album
		"""
		self.cadre = tk.Frame(cadreParent, bg="#ffffff")
		self.on_search_lyrics = on_search_lyrics
		self.cadre.pack(side=tk.RIGHT, fill=tk.Y, padx=15, pady=10)

		# Place le bouton d'information à droite de la pochette
		cadrePochette =tk.Frame(self.cadre, bg="#ffffff")
		cadrePochette.pack(pady=10)

		self.canvasPochette = tk.Canvas(cadrePochette, width=160, height=160, bg="#f1f5f9")
		self.canvasPochette.pack(side=tk.LEFT)

		boutonInfoAlbum = tk.Button(cadrePochette, text="ⓘ", command=on_show_album_info)
		boutonInfoAlbum.pack(side=tk.LEFT, anchor=tk.N, padx=(5, 0))
		self.imagePochette = None
		self.canvasPochette.create_text(80, 80, text="Pochette indisponible")

		cadreOnglets = tk.Frame(self.cadre, bg="#ffffff")
		self.messageRecherche = tk.Label(self.cadre, text="", bg="#ffffff", fg="#475569", wraplength=250)
		self.messageRecherche.pack(fill=tk.X)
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

		self.boutonRecherchePochette = tk.Button(self.cadreOngletMetadonnees, text="Chercher une pochette sur Internet", command=on_search_cover)

		self.texteParoles = tk.Text(self.cadreOngletParoles, width=36, height=8, wrap=tk.WORD)

		# Place une barre de défilement à droite des paroles.
		barreParoles = tk.Scrollbar(self.cadreOngletParoles, orient=tk.VERTICAL, command=self.texteParoles.yview)
		self.texteParoles.config(yscrollcommand=barreParoles.set)
		barreParoles.pack(side=tk.RIGHT, fill=tk.Y, pady=5)
		self.texteParoles.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=5)

		self.afficher_paroles("Sélectionnez un morceau pour rechercher ses paroles.")

		self.afficher_onglet("metadonnees")

	def effacer_pochette(self):
		"""@brief Efface la pochette et affiche le message « Pochette indisponible » """
		self.canvasPochette.delete("all")
		self.imagePochette = None
		self.canvasPochette.create_text(80, 80, text="Pochette indisponible")

	def afficher_bouton_pochette(self, visible):
		"""
		@brief Affiche ou masque le bouton de recherche de pochette

		@param visible True pour afficher le bouton
		"""
		if visible:
			self.boutonRecherchePochette.pack(before=self.metadata_form.save_metadata_button, pady=5)
		else:
			self.boutonRecherchePochette.pack_forget()

	def afficher_pochette(self, donneesImage):
		"""
		@brief Affiche une pochette PNG au centre du carre

		@param donneesImage Contenu du PNG fourni par le servic
		"""
		image = tk.PhotoImage(master=self.canvasPochette, data=donneesImage)

		# Réduit l'image pour qu'elle tienne dans le carré de 160 pixels
		dimension = max(image.width(), image.height())
		facteur = (dimension + 159) // 160
		self.imagePochette = image.subsample(facteur, facteur)

		self.canvasPochette.delete("all")
		self.canvasPochette.create_image(80, 80, image=self.imagePochette)

	def afficher_pochette_jpeg(self, sourceImage):
		"""
		@brief Affiche une pochette JPEG locale ou téléchargée
		@param sourceImage Chemin du fichier ou données JPEG téléchargée
		@return True si la pochette est affichée, False si la lecture ou l’affichage de l’image échoue
		"""
		try:
			if isinstance(sourceImage, bytes):
				# Lit le JPEG téléchargé depuis la mémoire.
				with mmap(-1, len(sourceImage)) as imageMemoire:
					imageMemoire.write(sourceImage)
					imageMemoire.seek(0)
					image = pygame.image.load(imageMemoire, "pochette.jpg")
			else:
				image = pygame.image.load(str(sourceImage))

			largeur, hauteur = image.get_size()

			#ajuste la pochette au carre en conservant ses proportions
			dimension = max(largeur, hauteur)
			largeur = max(1, round(160 * largeur / dimension))
			hauteur = max(1, round(160 * hauteur / dimension))
			image = pygame.transform.smoothscale(image, (largeur, hauteur))

			# On prépare l’image pour que Tkinter puisse l’afficher
			entete = f"P6\n{largeur} {hauteur}\n255\n".encode("ascii")
			pixels = pygame.image.tobytes(image, "RGB")
			self.afficher_pochette(entete + pixels)
			return True
		except (OSError, ValueError, pygame.error, tk.TclError):
			self.effacer_pochette()
			return False

	def afficher_infos_album(self, fenetre, album):
		"""
		@brief Ouvre la fiche de l'album et permet de consulter ses pistes

		@param fenetre Fenêtre principale utilisée pour centrer la fiche
		@param album Album dont les informations et les pistes sont affichées
		"""
		# Affiche les informations de l'album en haut de la fenêtre
		fenetreAlbum = tk.Toplevel(fenetre)
		fenetreAlbum.title("Informations de l’album")

		# Agrandit la fiche et la centre sur la fenêtre principale
		largeur = 620
		hauteur = 560
		positionX = fenetre.winfo_x() + (fenetre.winfo_width() - largeur) // 2
		positionY = fenetre.winfo_y() + (fenetre.winfo_height() - hauteur) // 2
		fenetreAlbum.geometry(f"{largeur}x{hauteur}+{positionX}+{positionY}")

		informations = f"Titre : {album.title}\nArtiste : {album.artist}\n"
		informations += f"Date de sortie : {album.release_date or 'Indisponible'}\n"
		informations += f"Pays de sortie : {album.country or 'Indisponible'}\n"
		informations += f"Statut : {album.status or 'Indisponible'}\n"
		informations += f"Code-barres : {album.barcode or 'Indisponible'}\n"
		informations += f"Identifiant MusicBrainz : {album.musicbrainz_id or 'Indisponible'}"

		tk.Label(fenetreAlbum, text=informations, justify=tk.LEFT, anchor=tk.W).pack(fill=tk.X, padx=15, pady=10)
		tk.Label(fenetreAlbum, text="Pistes de l’album").pack(anchor=tk.W, padx=15)

		#Le menu contient les titres dans le même ordre que les pistes de l'album
		titres = [piste.title for piste in album.tracks]
		menuPistes = ttk.Combobox(fenetreAlbum, values=titres, state="readonly")
		menuPistes.pack(fill=tk.X, padx=15, pady=(0, 10))
		menuPistes.set("Choisir un titre")

		detailsPiste = tk.Label(fenetreAlbum, text="", justify=tk.LEFT, anchor=tk.W)
		detailsPiste.pack(fill=tk.X, padx=15)

		cadreParoles = tk.Frame(fenetreAlbum)
		cadreParoles.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
		zoneParoles = tk.Text(cadreParoles, width=58, height=12, wrap=tk.WORD, state=tk.DISABLED)
		barreParoles = tk.Scrollbar(cadreParoles, orient=tk.VERTICAL, command=zoneParoles.yview)
		zoneParoles.config(yscrollcommand=barreParoles.set)
		barreParoles.pack(side=tk.RIGHT, fill=tk.Y)
		zoneParoles.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

		menuPistes.bind("<<ComboboxSelected>>",lambda evenement: self.afficher_piste_album(album, menuPistes.current(), detailsPiste,zoneParoles))

	def afficher_piste_album(self, album, indice, detailsPiste, zoneParoles):
		"""
		@brief Affiche les informations et les paroles de la piste choisie
		@param album Album affiché dans la fenêtre
		@param indice Position du titre dans le menu
		@param detailsPiste Étiquette des informations de la piste
		@param zoneParoles Zone qui affiche les paroles
		"""
		if indice < 0:
			return

		piste = album.tracks[indice]
		disque = "Indisponible"
		if piste.disc_number is not None:
			disque = piste.disc_number

		position = "Indisponible"
		if piste.position is not None:
			position = piste.position

		duree = "Indisponible"
		if piste.duration_seconds is not None:
			duree = format_duration(piste.duration_seconds)

		detailsPiste.config(text=f"Disque : {disque}\nPiste : {position}\nDurée : {duree}")

		#remplace les paroles affichées à chaque choix dans le menu
		zoneParoles.config(state=tk.NORMAL)
		zoneParoles.delete("1.0", tk.END)
		zoneParoles.insert(tk.END, piste.lyrics or "Paroles indisponibles.")
		zoneParoles.config(state=tk.DISABLED)

	def afficher_paroles(self, texte):
		"""
		@brief Affiche les paroles ou un message dans l'onglet Paroles
		@param texte Texte à afficher
		"""
		#la zone est modifiable seulement pendant la mise à jour du texte
		self.texteParoles.config(state=tk.NORMAL)
		self.texteParoles.delete("1.0", tk.END)
		self.texteParoles.insert(tk.END, texte)
		self.texteParoles.config(state=tk.DISABLED)


	def afficher_onglet(self, onglet):
		"""
		@brief Affiche le contenu de l'onglet choisi

		@param onglet Nom de l'onglet à afficher
		"""
		# Les deux onglets partagent le même emplacement sous la pochette
		self.cadreOngletMetadonnees.pack_forget()
		self.cadreOngletParoles.pack_forget()

		if onglet == "metadonnees":
			self.cadreOngletMetadonnees.pack(fill=tk.X)
		else:
			self.cadreOngletParoles.pack(fill=tk.BOTH, expand=True)
			self.on_search_lyrics()