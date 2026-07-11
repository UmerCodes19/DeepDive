from pydantic import BaseModel, Field
from typing import List, Optional, Literal

# Requests
class ResearchRequest(BaseModel):
    question: str
    depth: Literal["quick", "standard", "deep"] = "standard"

# Structured LLM Models
class ResearchPlan(BaseModel):
    sub_questions: List[str] = Field(description="A list of 3-5 specific, logically sequenced sub-questions to research.")

class SingleSourceSummary(BaseModel):
    text: str = Field(description="A standalone, polished 3-5 sentence plain-English summary of this specific source only.")
    key_points: List[str] = Field(description="A bulleted list of the most critical key points or findings from this source.")

class GapCheck(BaseModel):
    verdict: Literal["sufficient", "gap_found"] = Field(description="Whether the current findings are sufficient or a search gap is found.")
    note: str = Field(description="A short explanation of why the findings are sufficient or what gap was found.")
    follow_up_question: Optional[str] = Field(default=None, description="A targeted follow-up question if gap_found, otherwise null.")

class Conflict(BaseModel):
    claim: str = Field(description="The core claim where sources disagree.")
    source_a: str = Field(description="The source ID of the first conflicting source.")
    source_b: str = Field(description="The source ID of the second conflicting source.")
    note: str = Field(description="A brief explanation of how the two sources disagree.")

class ConflictsList(BaseModel):
    conflicts: List[Conflict] = Field(default_factory=list, description="A list of identified disagreements/conflicts between sources.")
