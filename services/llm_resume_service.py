import os
import json
import hashlib
import logging
from pathlib import Path
from typing import Dict, Optional

from services.base_resume_service import BaseResumeService
from services.resume_service import ResumeService
from sdk import OpenAIClient

logger = logging.getLogger(__name__)


class LLMResumeService(BaseResumeService):
    """LLM-based service for parsing and extracting data from resume PDFs."""
    
    def __init__(
        self,
        api_key: str = None,
        model: str = None,
        base_url: str = None,
        text_limit: int = None
    ):
        """
        Initialize the LLMResumeService.
        
        Args:
            api_key: API key for the LLM service (defaults to env var OPENROUTER_API_KEY)
            model: Model name to use (defaults to env var LLM_RESUME_MODEL or LLM_MODEL)
            base_url: Base URL for the API endpoint (defaults to env var LLM_BASE_URL)
            text_limit: Maximum text length to send to LLM (defaults to env var LLM_RESUME_TEXT_LIMIT)
        """
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        if not self.api_key:
            logger.warning("No API key provided. Set OPENROUTER_API_KEY environment variable.")
        
        # Model name: use parameter, then LLM_RESUME_MODEL, then LLM_MODEL, then default
        self.model = model or os.getenv("LLM_RESUME_MODEL") or os.getenv("LLM_MODEL", "google/gemini-2.0-flash-exp:free")
        
        # Base URL: use parameter or env var or default
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://openrouter.ai/api")
        
        # Text limit: use parameter or env var or default
        if text_limit is not None:
            self.text_limit = text_limit
        else:
            text_limit_str = os.getenv("LLM_RESUME_TEXT_LIMIT") or os.getenv("LLM_TEXT_LIMIT", "8000")
            try:
                self.text_limit = int(text_limit_str)
            except ValueError:
                logger.warning(f"Invalid LLM_RESUME_TEXT_LIMIT value '{text_limit_str}', using default 8000")
                self.text_limit = 8000
        
        self._client = None
        # Fallback to regex-based service if LLM fails
        self.fallback_service = ResumeService()
    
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
    
    async def parse_resume(self, pdf_path: Path) -> Dict:
        """
        Parse a resume PDF using LLM to extract structured data.
        Falls back to regex-based parsing if LLM fails.
        
        Args:
            pdf_path: Path to the resume PDF file
            
        Returns:
            Dictionary containing parsed resume data
        """
        # First extract text from PDF
        text = ResumeService.extract_text_from_pdf(pdf_path)
        file_name = pdf_path.name
        resume_id = hashlib.md5(file_name.encode()).hexdigest()
        
        # If no API key, use fallback
        if not self.api_key:
            logger.warning("No API key available, using fallback regex-based parsing")
            return await self.fallback_service.parse_resume(pdf_path)
        
        try:
            return await self._parse_with_llm_async(text, resume_id, file_name)
        except Exception as e:
            logger.error(f"Error using LLM for resume parsing: {str(e)}, falling back to regex-based parsing")
            return await self.fallback_service.parse_resume(pdf_path)
    
    async def _parse_with_llm_async(self, text: str, resume_id: str, file_name: str) -> Dict:
        """Async method to parse resume using LLM."""
        client = await self._get_client()
        
        system_prompt = """You are an expert resume parser. Extract structured information from resume text and return it as a JSON object with the following structure:
{
    "full_name": "string or null",
    "email": "string or null",
    "phone": "string or null",
    "years_experience_total": integer or null,
    "skills": [{"name": "string", "years_used": integer or null}],
    "projects": [{"name": "string", "summary": "string"}],
    "education": "string or null",
    "languages": "string or null",
    "summary_text": "string or null"
}

Extract all available information accurately. For skills, include years of experience if mentioned. Return ONLY valid JSON, no markdown formatting."""
        
        # Limit text to avoid token limits (configurable via env var)
        limited_text = text[:self.text_limit]
        user_prompt = f"""Parse the following resume text and extract all relevant information:

{limited_text}

Return the structured data as JSON."""
        
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = await client.chat_completions(
                messages=messages,
                temperature=0.1,
                max_tokens=2000
            )
            
            # Extract the response content
            content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            logger.info(f"LLM response: {content}")

            # Clean the content - remove markdown code blocks if present
            content = content.strip()
            if content.startswith("```"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
            elif content.startswith("```json"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
            
            # Parse JSON response
            resume_data = json.loads(content)
            
            # Ensure all required fields are present
            resume_data["resume_id"] = resume_id
            resume_data["file_name"] = file_name
            resume_data.setdefault("full_name", None)
            resume_data.setdefault("email", None)
            resume_data.setdefault("phone", None)
            resume_data.setdefault("years_experience_total", None)
            resume_data.setdefault("skills", [])
            resume_data.setdefault("projects", [])
            resume_data.setdefault("education", None)
            resume_data.setdefault("languages", None)
            resume_data.setdefault("summary_text", None)
            
            return resume_data
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error in LLM resume parsing: {str(e)}")
            raise

