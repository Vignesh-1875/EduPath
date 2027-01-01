from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class AssessmentGenerateRequest(BaseModel):
    skill_categories: List[str] = Field(default_factory=list, max_length=20)
    question_count: int = Field(default=5, ge=1, le=20)
    roadmap_id: Optional[str] = None


class AssessmentSubmitRequest(BaseModel):
    assessment_id: str
    answers: Dict[str, str]


class AssessmentQuestionResponse(BaseModel):
    id: str
    prompt: str
    question_type: str
    options: List[str]
    skill_category: str
    difficulty: str
    evaluation_criteria: str


class AssessmentResponse(BaseModel):
    id: str
    questions: List[AssessmentQuestionResponse]
    score_percent: Optional[float] = None
    weak_concepts: List[str] = Field(default_factory=list)
