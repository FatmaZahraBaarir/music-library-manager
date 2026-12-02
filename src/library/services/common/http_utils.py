def retry_delay(response):
	"""
	@brief Calcule le délai demandé avant une nouvelle tentative HTTP.

	@param response Réponse HTTP contenant éventuellement Retry-After.
	@type response requests.Response
	@return Délai borné entre zéro et dix secondes.
	@rtype float
	"""
	retry_after = response.headers.get("Retry-After", "1")
	try:
		delay = float(retry_after)
	except (TypeError, ValueError):
		delay = 1.0
	return min(max(delay, 0.0), 10.0)
