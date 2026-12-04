class TextUtils:
	"""@brief Regroupe les nettoyages généraux de textes sans conserver d'état."""

	@staticmethod
	def clean_optional_text(value, field_name=None):
		"""
		@brief Nettoie un texte facultatif.

		@param value Valeur à nettoyer.
		@type value str ou None
		@param field_name Nom du champ si un type invalide doit être signalé.
		@type field_name str ou None
		@return Texte nettoyé ou None.
		@rtype str ou None
		@raise ValueError Si un nom de champ est fourni et que le type est invalide.
		"""
		# None represente volontairement une valeur absente.
		if value is None:
			return None
		if not isinstance(value, str):
			# Un nom de champ demande une erreur explicite pour les saisies utilisateur.
			if field_name is not None:
				raise ValueError(
					f"Le champ {field_name} doit être une chaîne de caractères."
				)
			return None
		# Une chaine composee seulement d'espaces devient aussi une valeur absente.
		cleaned_value = value.strip()
		return cleaned_value if cleaned_value else None

	@staticmethod
	def clean_required_text(value, field_name):
		"""
		@brief Nettoie et valide un texte obligatoire.

		@param value Valeur à nettoyer.
		@type value str
		@param field_name Nom fonctionnel du champ.
		@type field_name str
		@return Texte nettoyé.
		@rtype str
		@raise ValueError Si la valeur n'est pas une chaîne non vide.
		"""
		# Reutilise le nettoyage facultatif avant de rendre la valeur obligatoire.
		cleaned_value = TextUtils.clean_optional_text(value)
		if cleaned_value is None:
			raise ValueError(f"Le champ {field_name} est obligatoire.")
		return cleaned_value
