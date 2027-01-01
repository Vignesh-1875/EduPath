from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.learning_plan import LearningTask


class RoadmapResponse(BaseModel):
    id: str
    user_id: str
    target_career: str
    estimated_completion_weeks: int
    weekly_roadmap: List[dict]
    tasks: List[LearningTask]
    status: str
    generation_note: str


class TaskCompletionRequest(BaseModel):
    completed: bool = True
    reflection: Optional[str] = Field(default=None, max_length=1000)
