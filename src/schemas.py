from typing import List, Optional
from pydantic import BaseModel, Field


class TeamMember(BaseModel):
    name: str = Field(..., description="Full name of leadership or team member")
    role: str = Field(..., description="Title or role, e.g., CEO, CTO, Co-Founder")
    linkedin_url: Optional[str] = Field(
        default=None, description="LinkedIn profile URL if found or verified"
    )


class CompanyEnrichment(BaseModel):
    domain: str
    company_overview: str = Field(
        ..., description="Concise 2-sentence summary of what the company does"
    )
    target_audience_icp: str = Field(
        ..., description="Ideal Customer Profile, e.g., Developers building backend APIs"
    )
    contact_emails: List[str] = Field(
        default_factory=list, description="Public emails like contact@, sales@, support@"
    )
    key_leadership: List[TeamMember] = Field(default_factory=list)
    data_confidence_score: float = Field(
        ..., ge=0.0, le=1.0, description="Quality/completeness score from 0.0 to 1.0"
    )
    pages_crawled: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0