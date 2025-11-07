from fastapi import FastAPI
from pathlib import Path
import os

from services.resume_service import ResumeService
from services.llm_resume_service import LLMResumeService
from services.job_posting_service import JobPostingService
from services.matching_service import MatchingService
from services.llm_matching_service import LLMMatchingService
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

# Approach selection for resumes and matching (can be 'current' or 'llm')
RESUMES_APPROACH = os.getenv("RESUMES_APPROACH", "current").lower()
MATCH_APPROACH = os.getenv("MATCH_APPROACH", "current").lower()

# Initialize services based on configuration
if RESUMES_APPROACH == "llm":
    resume_service = LLMResumeService()
    print(f"Using LLM-based resume parsing (RESUMES_APPROACH={RESUMES_APPROACH})")
else:
    resume_service = ResumeService()
    print(f"Using current regex-based resume parsing (RESUMES_APPROACH={RESUMES_APPROACH})")

job_posting_service = JobPostingService()

if MATCH_APPROACH == "llm":
    matching_service = LLMMatchingService()
    print(f"Using LLM-based matching (MATCH_APPROACH={MATCH_APPROACH})")
else:
    matching_service = MatchingService()
    print(f"Using current rule-based matching (MATCH_APPROACH={MATCH_APPROACH})")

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

