from typing import Dict, Optional
from .base_storage_service import BaseStorageService


class InMemoryStorageService(BaseStorageService):
    """Service for managing in-memory storage of parsed resumes."""
    
    def __init__(self):
        self._cache: Dict[str, Dict] = {}
    
    def get(self, resume_id: str) -> Optional[Dict]:
        """Get a resume from cache by ID."""
        return self._cache.get(resume_id)
    
    def set(self, resume_id: str, resume_data: Dict) -> None:
        """Store a resume in cache."""
        self._cache[resume_id] = resume_data
    
    def clear(self) -> None:
        """Clear all cached resumes."""
        self._cache.clear()
    
    def get_all(self) -> Dict[str, Dict]:
        """Get all cached resumes."""
        return self._cache.copy()


# Alias for backward compatibility
StorageService = InMemoryStorageService

