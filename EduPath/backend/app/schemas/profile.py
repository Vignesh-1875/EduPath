from typing import List

from pydantic import BaseModel, EmailStr, Field


class ProfileInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    current_skills: List[str] = Field(default_factory=list, max_length=100)
    experience_level: str = Field(min_length=1, max_length=40)
    education_background: str = Field(default="", max_length=1000)
    target_career: str = Field(min_length=2, max_length=120)
    learning_goals: List[str] = Field(default_factory=list, max_length=30)
    study_hours_per_day: float = Field(ge=0.25, le=16)
    preferred_learning_style: str = Field(min_length=1, max_length=60)


class ProfileResponse(ProfileInput):
    user_id: str
