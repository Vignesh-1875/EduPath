from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AssessmentQuestion(BaseModel):
    id: str
    prompt: str
    question_type: str
    options: List[str] = Field(default_factory=list)
    expected_answer: Optional[str] = None
    evaluation_criteria: str
    skill_category: str
    difficulty: str


class AssessmentRecord(BaseModel):
    user_id: str
    roadmap_id: Optional[str] = None
    questions: List[AssessmentQuestion]
    answers: dict = Field(default_factory=dict)
    score_percent: Optional[float] = None
    weak_concepts: List[str] = Field(default_factory=list)

    model_config = ConfigDict(extra="forbid")
