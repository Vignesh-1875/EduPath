from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ResourceLink(BaseModel):
    title: str
    url: str


class LearningTask(BaseModel):
    id: str
    title: str
    description: str
    skill_category: str
    difficulty: Literal["beginner", "intermediate", "advanced"]
    estimated_duration_hours: float = Field(gt=0)
    resource_links: List[ResourceLink] = Field(default_factory=list)
    completion_status: Literal["pending", "completed"] = "pending"
    week: int = Field(ge=1)
    day: int = Field(ge=1, le=7)
    objective: str
    practice_exercise: str
    mini_project: Optional[str] = None


class LearningPlanRecord(BaseModel):
    user_id: str
    target_career: str
    estimated_completion_weeks: int
    weekly_roadmap: List[dict]
    tasks: List[LearningTask]
    status: str = "active"
    generation_note: str = ""

    model_config = ConfigDict(extra="forbid")
