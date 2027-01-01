from typing import Dict, List

from pydantic import BaseModel, Field

from app.services.ai_service import generate_structured


class MentorDraft(BaseModel):
    answer: str = Field(min_length=1, max_length=6000)


async def mentor_reply(message: str, context: Dict, history: List[dict]) -> str:
    prompt = (
        "Answer the learner's question using only the supplied context. Be specific, supportive, "
        "and transparent when information is missing. Do not invent progress or resources. "
        "Return JSON {\"answer\":\"...\"}. Context: " + str(context)
        + " Recent conversation: " + str(history[-6:])
        + " Question: " + message
    )
    response = await generate_structured(prompt, MentorDraft)
    if response:
        return response.answer
    completed = context.get("completed_tasks", 0)
    pending = context.get("pending_tasks", 0)
    return (
        "I can help you connect this question to your current learning plan. "
        "Your roadmap has " + str(completed) + " completed and " + str(pending)
        + " pending tasks. For a tailored explanation, tell me which skill or task you are working on; "
        "I don't have enough configured AI context to safely infer details that aren't in your profile."
    )
