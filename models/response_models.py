from pydantic import BaseModel
from typing import List, Dict, Optional


class Skill(BaseModel):
    name: str
    years_used: Optional[int] = None


class Project(BaseModel):
    name: str
    summary: str


class ResumeResponse(BaseModel):
    resume_id: str
    file_name: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    years_experience_total: Optional[int] = None
    skills: List[Skill] = []
    projects: List[Project] = []
    education: Optional[str] = None
    languages: Optional[str] = None
    summary_text: Optional[str] = None


class MatchResult(BaseModel):
    url: str
    match_score: float
    missing_skills: List[str]
    explanation: str


class MatchResponse(BaseModel):
    matches: List[MatchResult]


class QuestionsResponse(BaseModel):
    url: str
    questions: List[str]

