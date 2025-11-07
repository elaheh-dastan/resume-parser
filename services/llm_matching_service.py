import os
import json
import logging
from typing import List, Dict, Optional

from services.base_matching_service import BaseMatchingService
from services.matching_service import MatchingService
from sdk import OpenAIClient

logger = logging.getLogger(__name__)


class LLMMatchingService(BaseMatchingService):
    """LLM-based service for matching resumes against job postings."""
    
    def __init__(
        self,
        api_key: str = None,
        model: str = None,
        base_url: str = None,
        text_limit: int = None
    ):
        """
        Initialize the LLMMatchingService.
        
        Args:
            api_key: API key for the LLM service (defaults to env var OPENROUTER_API_KEY)
            model: Model name to use (defaults to env var LLM_MATCHING_MODEL or LLM_MODEL)
            base_url: Base URL for the API endpoint (defaults to env var LLM_BASE_URL)
            text_limit: Maximum text length to send to LLM (defaults to env var LLM_MATCHING_TEXT_LIMIT)
        """
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        if not self.api_key:
            logger.warning("No API key provided. Set OPENROUTER_API_KEY environment variable.")
        
        # Model name: use parameter, then LLM_MATCHING_MODEL, then LLM_MODEL, then default
        self.model = model or os.getenv("LLM_MATCHING_MODEL") or os.getenv("LLM_MODEL", "google/gemini-2.0-flash-exp:free")
        
        # Base URL: use parameter or env var or default
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://openrouter.ai/api")
        
        # Text limit: use parameter or env var or default
        if text_limit is not None:
            self.text_limit = text_limit
        else:
            text_limit_str = os.getenv("LLM_MATCHING_TEXT_LIMIT") or os.getenv("LLM_TEXT_LIMIT", "1000")
            try:
                self.text_limit = int(text_limit_str)
            except ValueError:
                logger.warning(f"Invalid LLM_MATCHING_TEXT_LIMIT value '{text_limit_str}', using default 1000")
                self.text_limit = 1000
        
        self._client = None
        # Fallback to rule-based service if LLM fails
        self.fallback_service = MatchingService()
    
    async def _get_client(self) -> OpenAIClient:
        """Get or create the OpenAI client."""
        if self._client is None:
            self._client = OpenAIClient(
                api_key=self.api_key,
                model=self.model,
                base_url=self.base_url
            )
        return self._client
    
    async def close(self):
        """Close the client connection."""
        if self._client:
            await self._client.close()
            self._client = None
    
    async def calculate_match_score(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        resume_text: str = None,
        job_text: str = None
    ) -> float:
        """
        Calculate match score between resume skills and job requirements using LLM.
        
        Args:
            resume_skills: List of skill dictionaries with 'name' and optionally 'years_used'
            job_requirements: List of required skills/technologies
            resume_text: Optional full resume text for context
            job_text: Optional full job posting text for context
            
        Returns:
            Match score between 0.0 and 1.0
        """
        if not job_requirements:
            return 0.0
        
        # If no API key, use fallback
        if not self.api_key:
            logger.warning("No API key available, using fallback rule-based matching")
            return await self.fallback_service.calculate_match_score(resume_skills, job_requirements, resume_text, job_text)
        
        try:
            client = await self._get_client()
            
            # Prepare skills text
            skills_text = ", ".join([f"{s['name']}" + (f" ({s.get('years_used', 'N/A')} years)" if s.get('years_used') else "") for s in resume_skills])
            requirements_text = ", ".join(job_requirements)
            
            system_prompt = """You are an expert recruiter evaluating candidate-job matches. Analyze the candidate's skills against job requirements and provide a match score between 0.0 and 1.0.

Consider:
- Exact skill matches
- Related/similar skills (e.g., React and ReactJS)
- Years of experience
- Overall fit

Return ONLY a JSON object with this structure:
{
    "match_score": float (0.0 to 1.0),
    "explanation": "brief explanation"
}"""
            
            user_prompt = f"""Candidate skills: {skills_text}

Job requirements: {requirements_text}

{f"Resume context: {resume_text[:self.text_limit]}" if resume_text else ""}
{f"Job posting context: {job_text[:self.text_limit]}" if job_text else ""}

Calculate the match score and provide a brief explanation."""
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await client.chat_completions(
                messages=messages,
                temperature=0.1,
                max_tokens=300
            )
            
            content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            # Clean the content
            content = content.strip()
            if content.startswith("```"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
            elif content.startswith("```json"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
            
            result = json.loads(content)
            match_score = float(result.get("match_score", 0.0))
            
            # Ensure score is between 0.0 and 1.0
            return max(0.0, min(1.0, match_score))
            
        except Exception as e:
            logger.error(f"Error using LLM for matching: {str(e)}, falling back to rule-based matching")
            return await self.fallback_service.calculate_match_score(resume_skills, job_requirements, resume_text, job_text)
    
    async def get_missing_skills(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        resume_text: str = None,
        job_text: str = None
    ) -> List[str]:
        """
        Get list of missing skills from job requirements using LLM.
        
        Args:
            resume_skills: List of skill dictionaries
            job_requirements: List of required skills
            resume_text: Optional full resume text for context
            job_text: Optional full job posting text for context
            
        Returns:
            List of missing skills
        """
        if not job_requirements:
            return []
        
        # If no API key, use fallback
        if not self.api_key:
            return await self.fallback_service.get_missing_skills(resume_skills, job_requirements, resume_text, job_text)
        
        try:
            client = await self._get_client()
            
            skills_text = ", ".join([s['name'] for s in resume_skills])
            requirements_text = ", ".join(job_requirements)
            
            system_prompt = """You are an expert recruiter. Identify which required skills are missing from the candidate's resume.

Return ONLY a JSON array of missing skill names as strings, nothing else. Format: ["skill1", "skill2"]"""
            
            user_prompt = f"""Candidate skills: {skills_text}

Job requirements: {requirements_text}

{f"Resume context: {resume_text[:self.text_limit]}" if resume_text else ""}
{f"Job posting context: {job_text[:self.text_limit]}" if job_text else ""}

Identify which required skills are missing. Return a JSON array of missing skill names."""
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await client.chat_completions(
                messages=messages,
                temperature=0.1,
                max_tokens=200
            )
            
            content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            # Clean the content
            content = content.strip()
            if content.startswith("```"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
            elif content.startswith("```json"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
            
            missing_skills = json.loads(content)
            if isinstance(missing_skills, list):
                return [str(skill).title() for skill in missing_skills]
            return []
            
        except Exception as e:
            logger.error(f"Error using LLM for missing skills: {str(e)}, falling back to rule-based matching")
            return await self.fallback_service.get_missing_skills(resume_skills, job_requirements, resume_text, job_text)
    
    async def generate_explanation(
        self,
        resume_skills: List[Dict],
        job_requirements: List[str],
        match_score: float,
        resume_text: str = None,
        job_text: str = None
    ) -> str:
        """
        Generate explanation for the match score using LLM.
        
        Args:
            resume_skills: List of skill dictionaries
            job_requirements: List of required skills
            match_score: Calculated match score
            resume_text: Optional full resume text for context
            job_text: Optional full job posting text for context
            
        Returns:
            Explanation string
        """
        if not job_requirements:
            return "No job requirements provided."
        
        # If no API key, use fallback
        if not self.api_key:
            return await self.fallback_service.generate_explanation(resume_skills, job_requirements, match_score, resume_text, job_text)
        
        try:
            client = await self._get_client()
            
            skills_text = ", ".join([f"{s['name']}" + (f" ({s.get('years_used', 'N/A')} years)" if s.get('years_used') else "") for s in resume_skills])
            requirements_text = ", ".join(job_requirements)
            
            system_prompt = """You are an expert recruiter. Generate a clear, concise explanation of why a candidate matches (or doesn't match) a job posting based on their skills.

Keep the explanation brief (2-3 sentences) and professional."""
            
            user_prompt = f"""Candidate skills: {skills_text}

Job requirements: {requirements_text}

Match score: {match_score:.2f}

{f"Resume context: {resume_text[:self.text_limit]}" if resume_text else ""}
{f"Job posting context: {job_text[:self.text_limit]}" if job_text else ""}

Generate a brief explanation of this match."""
            
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await client.chat_completions(
                messages=messages,
                temperature=0.3,
                max_tokens=200
            )
            
            content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            return content.strip()
            
        except Exception as e:
            logger.error(f"Error using LLM for explanation: {str(e)}, falling back to rule-based matching")
            return await self.fallback_service.generate_explanation(resume_skills, job_requirements, match_score, resume_text, job_text)

