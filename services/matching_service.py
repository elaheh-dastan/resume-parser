from typing import List, Dict, Optional

from services.base_matching_service import BaseMatchingService


class MatchingService(BaseMatchingService):
    """Service for matching resumes against job postings using rule-based matching."""
    
    @staticmethod
    def _calculate_match_score_sync(resume_skills: List[Dict], job_requirements: List[str]) -> float:
        """Calculate match score between resume skills and job requirements (synchronous implementation)."""
        if not job_requirements:
            return 0.0
        
        # Get resume skill names (normalized to lowercase)
        resume_skill_names = [skill["name"].lower() for skill in resume_skills]
        
        # Count matching skills
        matches = 0
        for req in job_requirements:
            # Check for exact match or partial match
            for skill in resume_skill_names:
                if req in skill or skill in req:
                    matches += 1
                    break
        
        # Calculate score as ratio of matched requirements
        score = matches / len(job_requirements)
        return min(score, 1.0)  # Cap at 1.0
    
    async def calculate_match_score(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        resume_text: Optional[str] = None,
        job_text: Optional[str] = None
    ) -> float:
        """Calculate match score between resume skills and job requirements (async interface)."""
        # Run sync method in async context (compatible with Python 3.8+)
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._calculate_match_score_sync, resume_skills, job_requirements
        )
    
    @staticmethod
    def _get_missing_skills_sync(resume_skills: List[Dict], job_requirements: List[str]) -> List[str]:
        """Get list of missing skills from job requirements (synchronous implementation)."""
        if not job_requirements:
            return []
        
        resume_skill_names = [skill["name"].lower() for skill in resume_skills]
        missing = []
        
        for req in job_requirements:
            found = False
            for skill in resume_skill_names:
                if req in skill or skill in req:
                    found = True
                    break
            if not found:
                missing.append(req.title())
        
        return missing
    
    async def get_missing_skills(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        resume_text: Optional[str] = None,
        job_text: Optional[str] = None
    ) -> List[str]:
        """Get list of missing skills from job requirements (async interface)."""
        # Run sync method in async context (compatible with Python 3.8+)
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._get_missing_skills_sync, resume_skills, job_requirements
        )
    
    @staticmethod
    def _generate_explanation_sync(
        resume_skills: List[Dict],
        job_requirements: List[str],
        match_score: float
    ) -> str:
        """Generate explanation for the match score (synchronous implementation)."""
        resume_skill_names = [skill["name"] for skill in resume_skills]
        missing_skills = MatchingService._get_missing_skills_sync(resume_skills, job_requirements)
        
        matched_count = len(job_requirements) - len(missing_skills)
        total_requirements = len(job_requirements)
        
        if match_score >= 0.8:
            explanation = f"Excellent match! Candidate has {matched_count} out of {total_requirements} required skills."
        elif match_score >= 0.6:
            explanation = f"Good match. Candidate has {matched_count} out of {total_requirements} required skills."
        elif match_score >= 0.4:
            explanation = f"Moderate match. Candidate has {matched_count} out of {total_requirements} required skills."
        else:
            explanation = f"Low match. Candidate has {matched_count} out of {total_requirements} required skills."
        
        if missing_skills:
            explanation += f" Missing: {', '.join(missing_skills[:5])}"
            if len(missing_skills) > 5:
                explanation += f" and {len(missing_skills) - 5} more."
        
        return explanation
    
    async def generate_explanation(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        match_score: float,
        resume_text: Optional[str] = None,
        job_text: Optional[str] = None
    ) -> str:
        """Generate explanation for the match score (async interface)."""
        # Run sync method in async context (compatible with Python 3.8+)
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._generate_explanation_sync, resume_skills, job_requirements, match_score
        )

