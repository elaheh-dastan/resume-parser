from fastapi import HTTPException
from fastapi.responses import JSONResponse
from typing import List

from services.job_posting_service import JobPostingService
from services.base_matching_service import BaseMatchingService
from services.storage_service import StorageService
from models.request_models import MatchRequest
from models.response_models import MatchResponse, MatchResult


class MatchController:
    """Controller for matching-related endpoints."""
    
    def __init__(
        self,
        job_posting_service: JobPostingService,
        matching_service: BaseMatchingService,
        storage_service: StorageService
    ):
        self.job_posting_service = job_posting_service
        self.matching_service = matching_service
        self.storage_service = storage_service
    
    async def match_resume(self, request: MatchRequest) -> JSONResponse:
        """POST endpoint to match a resume against job postings."""
        try:
            # Get resume from cache
            resume = self.storage_service.get(request.resume_id)
            if not resume:
                raise HTTPException(
                    status_code=404,
                    detail=f"Resume with ID {request.resume_id} not found"
                )
            
            resume_skills = resume.get("skills", [])
            resume_text = resume.get("summary_text", "")  # For LLM context
            
            # Process each URL
            matches = []
            for url in request.urls:
                try:
                    # Fetch job posting
                    job_text = await self.job_posting_service.fetch_job_posting(url)
                    
                    if not job_text:
                        # If fetch failed, create a low-score match
                        matches.append({
                            "url": url,
                            "match_score": 0.0,
                            "missing_skills": [],
                            "explanation": "Unable to fetch job posting content."
                        })
                        continue
                    
                    # Extract job requirements
                    job_requirements = self.job_posting_service.extract_job_requirements(job_text)
                    
                    # Calculate match score (both services now have async interface)
                    match_score = await self.matching_service.calculate_match_score(
                        resume_skills, job_requirements, resume_text, job_text
                    )
                    
                    # Get missing skills (both services now have async interface)
                    missing_skills = await self.matching_service.get_missing_skills(
                        resume_skills, job_requirements, resume_text, job_text
                    )
                    
                    # Generate explanation (both services now have async interface)
                    explanation = await self.matching_service.generate_explanation(
                        resume_skills, job_requirements, match_score, resume_text, job_text
                    )
                    
                    matches.append({
                        "url": url,
                        "match_score": round(match_score, 3),
                        "missing_skills": missing_skills,
                        "explanation": explanation
                    })
                    
                except Exception as e:
                    print(f"Error processing URL {url}: {str(e)}")
                    matches.append({
                        "url": url,
                        "match_score": 0.0,
                        "missing_skills": [],
                        "explanation": f"Error processing job posting: {str(e)}"
                    })
            
            # Sort by match_score descending
            matches.sort(key=lambda x: x["match_score"], reverse=True)
            
            # Return exactly 3 matches (or all matches if less than 3 URLs provided)
            # If we have more than 3 URLs, return top 3
            # If we have less than 3 URLs, return all matches (but pad to 3 if needed)
            top_matches = matches[:3]
            
            # Ensure exactly 3 matches are returned
            while len(top_matches) < 3:
                top_matches.append({
                    "url": "",
                    "match_score": 0.0,
                    "missing_skills": [],
                    "explanation": "No additional matches available."
                })
            
            return JSONResponse(content={"matches": top_matches})
        
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error matching resume: {str(e)}")

