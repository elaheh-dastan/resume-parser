from fastapi import HTTPException
from fastapi.responses import JSONResponse

from services.question_service import QuestionService
from services.job_posting_service import JobPostingService
from services.matching_service import MatchingService
from services.storage_service import StorageService
from models.request_models import QuestionsRequest
from models.response_models import QuestionsResponse


class QuestionController:
    """Controller for question generation endpoints."""
    
    def __init__(
        self,
        question_service: QuestionService,
        job_posting_service: JobPostingService,
        matching_service: MatchingService,
        storage_service: StorageService
    ):
        self.question_service = question_service
        self.job_posting_service = job_posting_service
        self.matching_service = matching_service
        self.storage_service = storage_service
    
    async def generate_questions(self, request: QuestionsRequest) -> JSONResponse:
        """
        POST endpoint to generate interview questions for a candidate based on missing skills.
        
        Args:
            request: QuestionsRequest containing resume_id and url
            
        Returns:
            JSONResponse with url and questions array
        """
        try:
            # Get resume from cache
            resume = self.storage_service.get(request.resume_id)
            if not resume:
                raise HTTPException(
                    status_code=404,
                    detail=f"Resume with ID {request.resume_id} not found"
                )
            
            resume_skills = resume.get("skills", [])
            candidate_name = resume.get("full_name")
            
            # Fetch job posting
            job_text = await self.job_posting_service.fetch_job_posting(request.url)
            if not job_text:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unable to fetch job posting from URL: {request.url}"
                )
            
            # Extract job requirements
            job_requirements = self.job_posting_service.extract_job_requirements(job_text)
            
            # Get missing skills
            missing_skills = await self.matching_service.get_missing_skills(resume_skills, job_requirements)
            
            # Generate questions using LLM
            questions = await self.question_service.generate_questions(
                missing_skills=missing_skills,
                candidate_name=candidate_name,
                job_context=job_text[:1000]  # First 1000 chars for context
            )
            
            # Ensure we have exactly 3 questions
            while len(questions) < 3:
                questions.append(
                    f"Can you describe your experience with {missing_skills[0] if missing_skills else 'the required technologies'}?"
                )
            questions = questions[:3]
            
            response = QuestionsResponse(
                url=request.url,
                questions=questions
            )
            
            return JSONResponse(content=response.model_dump())
        
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error generating questions: {str(e)}"
            )

