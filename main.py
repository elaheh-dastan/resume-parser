from fastapi import FastAPI
from pathlib import Path
import os

from services.resume_service import ResumeService
from services.job_posting_service import JobPostingService
from services.matching_service import MatchingService
from services.storage_service import InMemoryStorageService
from services.neo4j_storage_service import Neo4jStorageService
from services.question_service import QuestionService
from controllers.resume_controller import ResumeController
from controllers.match_controller import MatchController
from controllers.question_controller import QuestionController
from models.request_models import MatchRequest, QuestionsRequest

# Initialize FastAPI app
app = FastAPI()

# Configuration
RESUMES_FOLDER = Path("resume-parser/samples/resumes")

# Storage backend selection (can be 'memory' or 'neo4j')
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "memory").lower()

# Initialize services
resume_service = ResumeService()
job_posting_service = JobPostingService()
matching_service = MatchingService()

# Initialize storage service based on configuration
if STORAGE_BACKEND == "neo4j":
    try:
        storage_service = Neo4jStorageService()
        print("Using Neo4j storage backend")
    except Exception as e:
        print(f"Failed to initialize Neo4j, falling back to in-memory storage: {e}")
        storage_service = InMemoryStorageService()
        print("Using in-memory storage backend (fallback)")
else:
    storage_service = InMemoryStorageService()
    print("Using in-memory storage backend")

question_service = QuestionService()

# Initialize controllers
resume_controller = ResumeController(resume_service, storage_service, RESUMES_FOLDER)
match_controller = MatchController(job_posting_service, matching_service, storage_service)
question_controller = QuestionController(
    question_service, job_posting_service, matching_service, storage_service
)


@app.get("/resumes")
async def get_resumes():
    """GET endpoint to retrieve all resumes from the folder."""
    return await resume_controller.get_resumes()


@app.post("/match")
async def match_resume(request: MatchRequest):
    """POST endpoint to match a resume against job postings."""
    return await match_controller.match_resume(request)


@app.post("/questions")
async def generate_questions(request: QuestionsRequest):
    """POST endpoint to generate interview questions for a candidate based on missing skills."""
    return await question_controller.generate_questions(request)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

