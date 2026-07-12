from pydantic import BaseModel, Field


class CitationSchema(BaseModel):
    source_id: str
    title: str
    url: str = ""
    support: str = Field(description="Short description of what this source supports")


class TutorAnswerSchema(BaseModel):
    answer: str
    misconception_or_gap: str
    prerequisite: str = ""
    next_check: str
    citations: list[CitationSchema]
    answer_key_dispute: bool = False
    safety_redirect: bool = False


class LessonSchema(BaseModel):
    title: str
    evidence_note: str
    must_know: list[str]
    worked_reasoning: str
    common_trap: str
    retrieval_prompt: str
    deeper_links: list[CitationSchema]
    safety_redirect: bool = False
