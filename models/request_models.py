from pydantic import BaseModel
from typing import List


class MatchRequest(BaseModel):
    resume_id: str
    urls: List[str]


class QuestionsRequest(BaseModel):
    resume_id: str
    url: str

