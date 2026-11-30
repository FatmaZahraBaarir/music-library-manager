def normalize_required_text(value, field_name):
	"""
	@brief Nettoie un texte obligatoire.

	@param value Valeur à vérifier.
	@type value str
	@param field_name Nom fonctionnel du champ.
	@type field_name str
	@return Texte sans espaces externes.
	@rtype str
	@raise ValueError Si la valeur n'est pas une chaîne non vide.
	"""
	if not isinstance(value, str) or not value.strip():
		raise ValueError(f"Le champ {field_name} est obligatoire.")
	return value.strip()
