from pathlib import Path
import xml.etree.ElementTree as ET
from urllib.parse import unquote, urlparse

from library.models.playlist import Playlist
from library.models.track import AudioFormat, Track


XSPF_NAMESPACE = "http://xspf.org/ns/0/"
XSPF_TAG = f"{{{XSPF_NAMESPACE}}}"


class XspfService:
	"""Crée, sauvegarde et ouvre des playlists XSPF."""

	def save_playlist(self, playlist, output_path):
		"""
		@brief Sauvegarde une playlist dans un fichier XSPF.

		@param playlist Playlist à sauvegarder.
		@type playlist Playlist
		@param output_path Chemin du fichier à créer.
		@type output_path str ou pathlib.Path
		"""
		#Chemin de sortie, transforme chaine de caracteres en chemin
		output_path = Path(output_path)

		# Crée la balise principale de la playlist, sans le prefixe "ns0:"
		# Le namespace vide evite que ElementTree ajoute ns0 dans chaque balise.
		ET.register_namespace("", XSPF_NAMESPACE)
		root = ET.Element(XSPF_TAG + "playlist", {"version": "1"})

		# Ajoute le nom et la liste des morceaux
		ET.SubElement(root, XSPF_TAG + "title").text = playlist.name
		track_list = ET.SubElement(root, XSPF_TAG + "trackList")

		# Ajoute chaque morceau dans la liste
		for track in playlist.tracks:
			track_element = ET.SubElement(track_list, XSPF_TAG + "track")
			location = ET.SubElement(track_element, XSPF_TAG + "location")
			# XSPF stocke un chemin local sous la forme d'une URI file.
			location.text = Path(track.file_path).resolve().as_uri()

		# Indente le XML avec des tabulations pour le rendre lisible
		tree = ET.ElementTree(root)
		ET.indent(tree, space="	", level=0)
		tree.write(output_path, encoding="utf-8", xml_declaration=True)
		# Le modele garde le chemin pour permettre une sauvegarde ulterieure.
		playlist.file_path = output_path

	def load_playlist(self, file_path):
		"""
		@brief Ouvre une playlist XSPF.
		@param file_path Chemin du fichier à ouvrir.
		@type file_path str ou pathlib.Path
		@return Playlist trouvée dans le fichier.
		@rtype Playlist
		"""
		file_path = Path(file_path)
		# Le chemin et l'extension sont controles avant l'analyse XML.
		if not file_path.is_file():
			raise ValueError("Le fichier XSPF n'existe pas.")
		if file_path.suffix.lower() != ".xspf":
			raise ValueError("Le fichier doit être au format XSPF.")

		# Lit le fichier et récupère son titre
		try:
			root = ET.parse(file_path).getroot()
		except ET.ParseError as error:
			raise ValueError("Le fichier XSPF contient un XML invalide.") from error

		# Vérifie le contenu de la playlist
		if root.tag != XSPF_TAG + "playlist" or root.attrib.get("version") != "1":
			# Un XML valide n'est pas forcement une playlist XSPF valide.
			raise ValueError("Le fichier ne contient pas une playlist XSPF valide.")

		title = root.findtext(XSPF_TAG + "title")
		track_list = root.find(XSPF_TAG + "trackList")
		if title is None or track_list is None:
			# Le titre et la liste sont obligatoires dans ce format de playlist.
			raise ValueError("Le fichier ne contient pas une playlist XSPF valide.")

		# Récupère les morceaux de la playlist
		tracks = []
		location_tag = XSPF_TAG + "trackList/" + XSPF_TAG + "track/" + XSPF_TAG + "location"
		for location in root.findall(location_tag):
			if location.text is None:
				raise ValueError("Chemin du morceau manquant.")
			# Transforme l'URI XSPF en chemin local utilisable par l'application.
			track_path = Path(unquote(urlparse(location.text).path))
			extension = track_path.suffix.lower()

			if extension == ".mp3":
				# L'extension suffit ici car les fichiers seront revalides avant lecture.
				audio_format = AudioFormat.MP3
			elif extension == ".flac":
				audio_format = AudioFormat.FLAC
			elif not extension:
				# Sans extension, le contenu MIME determine encore le format audio.
				from library.services.file.filter.file_filter import FileFilter
				if FileFilter.is_mp3_file(track_path):
					audio_format = AudioFormat.MP3
				elif FileFilter.is_flac_file(track_path):
					audio_format = AudioFormat.FLAC
				else:
					raise ValueError("Format audio non pris en charge.")
			else:
				raise ValueError("Format audio non pris en charge.")

			# Le chargement XSPF reconstruit uniquement le chemin et le format.
			tracks.append(Track(track_path, audio_format))

		# Crée la playlist trouvée dans le fichier
		return Playlist(title, file_path=file_path, tracks=tracks)
