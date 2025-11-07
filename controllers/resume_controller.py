from fastapi import HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
from typing import List

from services.base_resume_service import BaseResumeService
from services.storage_service import StorageService
from models.response_models import ResumeResponse


class ResumeController:
    """Controller for resume-related endpoints."""
    
    def __init__(self, resume_service: BaseResumeService, storage_service: StorageService, resumes_folder: Path):
        self.resume_service = resume_service
        self.storage_service = storage_service
        self.resumes_folder = resumes_folder
    
    async def get_resumes(self) -> JSONResponse:
        """GET endpoint to retrieve all resumes from the folder."""
        try:
            if not self.resumes_folder.exists():
                raise HTTPException(status_code=404, detail="Resumes folder not found")
            
            # Get all PDF files
            pdf_files = list(self.resumes_folder.glob("*.pdf"))
            
            if not pdf_files:
                return JSONResponse(content=[])
            
            # Parse each resume
            resumes = []
            for pdf_path in pdf_files:
                try:
                    # Parse resume (both services now have async interface)
                    resume_data = await self.resume_service.parse_resume(pdf_path)
                    resume_id = resume_data["resume_id"]
                    
                    # Store in cache
                    self.storage_service.set(resume_id, resume_data)
                    
                    resumes.append(resume_data)
                except Exception as e:
                    # Log error but continue with other resumes
                    print(f"Error parsing {pdf_path.name}: {str(e)}")
                    continue
            
            return JSONResponse(content=resumes)
        
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error processing resumes: {str(e)}")

