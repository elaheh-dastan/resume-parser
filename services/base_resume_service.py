from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict


class BaseResumeService(ABC):
    """Base class for resume parsing services with async interface."""
    
    @abstractmethod
    async def parse_resume(self, pdf_path: Path) -> Dict:
        """
        Parse a resume PDF and extract structured data.
        
        Args:
            pdf_path: Path to the resume PDF file
            
        Returns:
            Dictionary containing parsed resume data with keys:
            - resume_id: str
            - file_name: str
            - full_name: Optional[str]
            - email: Optional[str]
            - phone: Optional[str]
            - years_experience_total: Optional[int]
            - skills: List[Dict[str, any]]
            - projects: List[Dict[str, str]]
            - education: Optional[str]
            - languages: Optional[str]
            - summary_text: Optional[str]
        """
        pass

