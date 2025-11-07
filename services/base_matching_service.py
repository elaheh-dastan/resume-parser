from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class BaseMatchingService(ABC):
    """Base class for matching services with async interface."""
    
    @abstractmethod
    async def calculate_match_score(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        resume_text: Optional[str] = None,
        job_text: Optional[str] = None
    ) -> float:
        """
        Calculate match score between resume skills and job requirements.
        
        Args:
            resume_skills: List of skill dictionaries with 'name' and optionally 'years_used'
            job_requirements: List of required skills/technologies
            resume_text: Optional full resume text for context
            job_text: Optional full job posting text for context
            
        Returns:
            Match score between 0.0 and 1.0
        """
        pass
    
    @abstractmethod
    async def get_missing_skills(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        resume_text: Optional[str] = None,
        job_text: Optional[str] = None
    ) -> List[str]:
        """
        Get list of missing skills from job requirements.
        
        Args:
            resume_skills: List of skill dictionaries
            job_requirements: List of required skills
            resume_text: Optional full resume text for context
            job_text: Optional full job posting text for context
            
        Returns:
            List of missing skills
        """
        pass
    
    @abstractmethod
    async def generate_explanation(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        match_score: float,
        resume_text: Optional[str] = None,
        job_text: Optional[str] = None
    ) -> str:
        """
        Generate explanation for the match score.
        
        Args:
            resume_skills: List of skill dictionaries
            job_requirements: List of required skills
            match_score: Calculated match score
            resume_text: Optional full resume text for context
            job_text: Optional full job posting text for context
            
        Returns:
            Explanation string
        """
        pass

