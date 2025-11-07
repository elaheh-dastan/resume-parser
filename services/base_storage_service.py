from abc import ABC, abstractmethod
from typing import Dict, Optional


class BaseStorageService(ABC):
    """Abstract base class for storage services."""
    
    @abstractmethod
    def get(self, resume_id: str) -> Optional[Dict]:
        """Get a resume from storage by ID."""
        pass
    
    @abstractmethod
    def set(self, resume_id: str, resume_data: Dict) -> None:
        """Store a resume in storage."""
        pass
    
    @abstractmethod
    def clear(self) -> None:
        """Clear all stored resumes."""
        pass
    
    @abstractmethod
    def get_all(self) -> Dict[str, Dict]:
        """Get all stored resumes."""
        pass

