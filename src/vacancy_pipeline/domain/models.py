from pydantic import BaseModel
from typing import List, Optional


class Vacancy(BaseModel):
    file: str
    com_number: str = ""
    title: str = ""
    unit: str = ""
    location: str = ""
    grade: str = ""
    pub_from: str = ""
    pub_to: str = ""
    closing_date: Optional[str] = None
    job_id: str = ""
    management_job: str = ""
    budget: str = ""
    contact_email: str = ""
    raw_text: str = ""


class FitResult(BaseModel):
    decision: str
    score: Optional[int] = None
    matching_strengths: List[str] = []
    gaps: List[str] = []
    missing_keywords: List[str] = []
    reasoning: str = ""
    proceed_to_agent2: bool = False
