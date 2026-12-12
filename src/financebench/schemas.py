"""Structured outputs the LLM must return, and the record saved for each question."""
from pydantic import BaseModel, Field, model_validator

# Pydantic sends class docstrings to the model as part of the schema, so notes here are comments.


class EvidenceItem(BaseModel):
    value: str
    unit: str | None = None
    period: str | None = None
    line_item: str | None = None
    doc: str
    page: int = Field(ge=1)
    quote: str = Field(min_length=1)


# Answer with citations: used when the model is given filing text.
class FinalAnswer(BaseModel):
    answer: str = Field(min_length=1)
    found: bool  # False = the text does not contain the answer
    calculation: str | None = None
    evidence: list[EvidenceItem] = []
    answer_value: float | None = None  # filled for numeric answers, read by the numeric scorer
    answer_unit: str | None = None

    @model_validator(mode="after")
    def found_needs_evidence(self):
        if self.found and not self.evidence:
            raise ValueError("found=True requires at least one evidence item")
        return self


# Closed book: there is no document to cite, so no evidence field.
class ClosedBookAnswer(BaseModel):
    answer: str = Field(min_length=1)
    found: bool
    calculation: str | None = None
    answer_value: float | None = None
    answer_unit: str | None = None


# One line of runs/<name>.jsonl
class RunRecord(BaseModel):
    id: str
    split: str
    system: str
    question: str
    answer: str
    found: bool
    calculation: str | None = None
    evidence: list[EvidenceItem] = []
    answer_value: float | None = None
    answer_unit: str | None = None
    retrieved: list[dict] = []  # RAG only: chunk id, pages and scores, best first
    timings: dict[str, float] = {}  # seconds per stage
    model: str
    tokens_in: int
    tokens_out: int
    cached_tokens: int
    cost: float
    latency_s: float
