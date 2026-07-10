from typing import List, Literal

from pydantic import BaseModel, Field

Sentiment = Literal["positive", "negative", "neutral", "mixed"]


class PostSentiment(BaseModel):
    """Structured sentiment classification for a single social media post."""

    post_id: str = Field(description="Must match the input post_id exactly")
    sentiment: Sentiment
    confidence: int = Field(ge=0, le=100)
    reason: str = Field(description="Short justification for the sentiment label")
    themes: List[str] = Field(description="1-3 short topic tags, e.g. 'payment failure'")


class SentimentBatchOutput(BaseModel):
    """A batch of per-post classifications returned by the model."""

    results: List[PostSentiment]


class SentimentSummary(BaseModel):
    """Qualitative rollup across all analyzed posts (counts are computed in code)."""

    top_positive_themes: List[str]
    top_negative_themes: List[str]
    key_complaints: List[str]
    key_praise: List[str]
    recommended_actions: List[str]
    overall_summary: str = Field(description="One concise paragraph of overall sentiment")
