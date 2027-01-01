from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class LearnerProfileRecord(BaseModel):
    user_id: str
    name: str
    email: str
    current_skills: List[str] = Field(default_factory=list)
    experience_level: str
    education_background: str = ""
    target_career: str
    learning_goals: List[str] = Field(default_factory=list)
    study_hours_per_day: float = Field(ge=0.25, le=16)
    preferred_learning_style: str

    model_config = ConfigDict(extra="forbid")
