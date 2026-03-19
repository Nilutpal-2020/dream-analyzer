from pydantic import BaseModel, Field


class DreamAnalyzeRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="Dream description to analyze.",
    )


class DreamAnalyzeResponse(BaseModel):
    analysis: str
    model: str


class HealthResponse(BaseModel):
    status: str


class SystemPromptResponse(BaseModel):
    prompt: str


class UpdateSystemPromptRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=1,
        max_length=12000,
        description="New system prompt text.",
    )
