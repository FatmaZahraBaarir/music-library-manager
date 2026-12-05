"""Compatibilité temporaire avec les appels utilisant l'ancien nom."""

from library.services.library_manager import LibraryManager


# Conserve les tests CLI existants sans maintenir une seconde implémentation.
LibraryService = LibraryManager
