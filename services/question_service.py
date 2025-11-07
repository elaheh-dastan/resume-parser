import os
import json
import logging
from typing import List, Dict

from sdk import OpenAIClient

logger = logging.getLogger(__name__)


class QuestionService:
    """Service for generating interview questions using LLM."""
    
    def __init__(
        self,
        api_key: str = None,
        model: str = None,
        base_url: str = None,
        text_limit: int = None
    ):
        """
        Initialize the QuestionService.
        
        Args:
            api_key: API key for the LLM service (defaults to env var OPENROUTER_API_KEY)
            model: Model name to use (defaults to env var LLM_QUESTION_MODEL or LLM_MODEL)
            base_url: Base URL for the API endpoint (defaults to env var LLM_BASE_URL)
            text_limit: Maximum text length to send to LLM (defaults to env var LLM_QUESTION_TEXT_LIMIT)
        """
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        if not self.api_key:
            logger.warning("No API key provided. Set OPENROUTER_API_KEY environment variable.")
        
        # Model name: use parameter, then LLM_QUESTION_MODEL, then LLM_MODEL, then default
        self.model = model or os.getenv("LLM_QUESTION_MODEL") or os.getenv("LLM_MODEL", "google/gemini-2.0-flash-exp:free")
        
        # Base URL: use parameter or env var or default
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://openrouter.ai/api")
        
        # Text limit: use parameter or env var or default
        if text_limit is not None:
            self.text_limit = text_limit
        else:
            text_limit_str = os.getenv("LLM_QUESTION_TEXT_LIMIT") or os.getenv("LLM_TEXT_LIMIT", "500")
            try:
                self.text_limit = int(text_limit_str)
            except ValueError:
                logger.warning(f"Invalid LLM_QUESTION_TEXT_LIMIT value '{text_limit_str}', using default 500")
                self.text_limit = 500
        
        self._client = None
    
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
    
    async def generate_questions(
        self,
        missing_skills: List[str],
        candidate_name: str = None,
        job_context: str = None
    ) -> List[str]:
        """
        Generate three bespoke technical interview questions based on missing skills.
        
        Args:
            missing_skills: List of skills the candidate is missing
            candidate_name: Optional candidate name for personalization
            job_context: Optional job posting context
            
        Returns:
            List of three technical questions
        """
        if not missing_skills:
            return [
                "Can you describe your experience with the technologies mentioned in the job posting?",
                "What projects have you worked on that are most relevant to this role?",
                "How do you approach learning new technologies?"
            ]
        
        # If no API key, use fallback questions
        if not self.api_key:
            logger.warning("No API key available, using fallback questions")
            return self._generate_fallback_questions(missing_skills)
        
        client = await self._get_client()
        
        # Build the prompt
        skills_text = ", ".join(missing_skills)
        prompt_context = f"The candidate is missing the following skills: {skills_text}."
        
        if candidate_name:
            prompt_context += f" Candidate name: {candidate_name}."
        
        if job_context:
            # Limit job context text (configurable via env var)
            prompt_context += f"\n\nJob context: {job_context[:self.text_limit]}"
        
        system_prompt = """You are an experienced technical interviewer. Your task is to generate exactly three 
        bespoke, technical interview questions tailored to assess a candidate's knowledge and experience in specific 
        missing skills. The questions should be:
        1. Technical and specific to the missing skills
        2. Practical and relevant to real-world scenarios
        3. Progressive in difficulty (one easier, one medium, one more challenging)
        4. Designed to assess both theoretical knowledge and practical application
        
        Return ONLY a JSON array of exactly 3 questions as strings, nothing else. Format: ["question1", "question2", "question3"]"""
        
        user_prompt = f"""Generate exactly three technical interview questions for a candidate who is missing these skills: {skills_text}.

        Focus on questions that will help assess:
        - Understanding of core concepts
        - Practical experience and problem-solving
        - Ability to learn and adapt

        And Try to include all missing skills in the questions so that at least one question is about each skill.

        Return a JSON array with exactly 3 questions."""
        
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]

            logger.info(f"User prompt: {user_prompt}")
            
            response = await client.chat_completions(
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )
            
            # Extract the response content
            content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            # Try to parse as JSON
            try:
                # Clean the content - remove markdown code blocks if present
                content = content.strip()
                if content.startswith("```"):
                    # Remove code block markers
                    lines = content.split("\n")
                    content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
                elif content.startswith("```json"):
                    lines = content.split("\n")
                    content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
                
                questions = json.loads(content)
                if isinstance(questions, list) and len(questions) >= 3:
                    return questions[:3]
                elif isinstance(questions, list):
                    # Pad to 3 questions if we got fewer
                    while len(questions) < 3:
                        questions.append(f"Can you explain your experience with {missing_skills[0] if missing_skills else 'this technology'}?")
                    return questions[:3]
            except json.JSONDecodeError:
                # If JSON parsing fails, try to extract questions from text
                logger.warning("Failed to parse JSON response, attempting to extract questions from text")
                questions = self._extract_questions_from_text(content, missing_skills)
                return questions
            
        except Exception as e:
            logger.error(f"Error generating questions: {str(e)}")
            # Fallback to default questions
            return self._generate_fallback_questions(missing_skills)
    
    def _extract_questions_from_text(self, text: str, missing_skills: List[str]) -> List[str]:
        """Extract questions from text response if JSON parsing fails."""
        # Try to find numbered questions or bullet points
        lines = text.split("\n")
        questions = []
        
        for line in lines:
            line = line.strip()
            # Remove numbering, bullets, etc.
            line = line.lstrip("1234567890.-) ").strip()
            if line and ("?" in line or len(line) > 20):
                questions.append(line)
                if len(questions) >= 3:
                    break
        
        # If we didn't get 3 questions, pad with fallback
        while len(questions) < 3:
            questions.extend(self._generate_fallback_questions(missing_skills))
        
        return questions[:3]
    
    def _generate_fallback_questions(self, missing_skills: List[str]) -> List[str]:
        """Generate fallback questions when LLM fails."""
        if not missing_skills:
            return [
                "Can you describe your relevant technical experience?",
                "What projects have you worked on that demonstrate your skills?",
                "How do you stay updated with new technologies?"
            ]
        
        skill = missing_skills[0]
        return [
            f"Can you explain your understanding of {skill}?",
            f"Describe a project or scenario where you would use {skill}.",
            f"How would you approach learning {skill} if you needed to use it in a project?"
        ]

