def retry_delay(response):
	"""
	@brief Calcule le délai demandé avant une nouvelle tentative HTTP.

	@param response Réponse HTTP contenant éventuellement Retry-After.
	@type response requests.Response
	@return Délai borné entre zéro et dix secondes.
	@rtype float
	"""
	# Une seconde sert de valeur par defaut si le serveur ne donne aucun delai.
	retry_after = response.headers.get("Retry-After", "1")
	try:
		delay = float(retry_after)
	except (TypeError, ValueError):
		# Un en-tete invalide ne doit pas empecher la nouvelle tentative.
		delay = 1.0
	# La borne evite une attente negative ou trop longue dans l'application.
	return min(max(delay, 0.0), 10.0)
