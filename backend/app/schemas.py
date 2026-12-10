from datetime import date, datetime
import json
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models import DocumentStatus, EligibilityStatus, VerificationStatus


class DocumentOut(BaseModel):
    id: str
    title: str
    source_url: Optional[str] = None
    original_filename: Optional[str] = None
    mime_type: Optional[str] = None
    department: Optional[str] = None
    publication_date: Optional[date] = None
    status: DocumentStatus
    error_message: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class GrantCreate(BaseModel):
    program_name: str = Field(min_length=1)
    issuing_department: Optional[str] = None
    source_url: Optional[str] = None
    eligible_applicant_type: Optional[list[str]] = None
    geographic_eligibility: Optional[str] = None
    business_registration: Optional[str] = None
    establishment_years: Optional[str] = None
    capital_requirements: Optional[str] = None
    employee_requirements: Optional[str] = None
    industry_eligibility: Optional[str] = None
    project_scope: Optional[str] = None
    funding_amount: Optional[str] = None
    matching_fund: Optional[str] = None
    application_start: Optional[str] = None
    application_deadline: Optional[str] = None
    required_documents: Optional[str] = None


class GrantOut(GrantCreate):
    id: str
    document_id: Optional[str] = None
    extraction_status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("eligible_applicant_type", mode="before")
    @classmethod
    def parse_legacy_applicant_types(cls, value: Any) -> Any:
        if not isinstance(value, str):
            return value
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, list):
            return parsed
        return [value] if value.strip() else None


class ProfileCreate(BaseModel):
    organization_name: str = Field(min_length=1)
    applicant_type: str = Field(min_length=1)
    business_location: Optional[str] = None
    district: Optional[str] = None
    establishment_date: Optional[date] = None
    registered_capital: Optional[float] = None
    employee_count: Optional[int] = Field(default=None, ge=0)
    industry: str = Field(min_length=1)
    business_description: Optional[str] = None
    project_description: Optional[str] = None
    funding_requirement: Optional[str] = None
    intended_application_period: Optional[str] = None
    is_simulated: bool = False


class ProfileOut(ProfileCreate):
    id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ExtractionField(BaseModel):
    value: Any = None
    evidence: Optional[str] = None
    confidence: Optional[float] = None
    verification_status: VerificationStatus = VerificationStatus.pending


class Extraction15Field(BaseModel):
    program_name: ExtractionField = ExtractionField()
    issuing_department: ExtractionField = ExtractionField()
    eligible_applicant_type: ExtractionField = ExtractionField()
    geographic_eligibility: ExtractionField = ExtractionField()
    business_registration_requirements: ExtractionField = ExtractionField()
    company_establishment_years: ExtractionField = ExtractionField()
    capital_requirements: ExtractionField = ExtractionField()
    employee_requirements: ExtractionField = ExtractionField()
    industry_eligibility: ExtractionField = ExtractionField()
    project_application_scope: ExtractionField = ExtractionField()
    funding_amount_or_subsidy_limit: ExtractionField = ExtractionField()
    matching_fund_or_self_funding: ExtractionField = ExtractionField()
    application_start_date: ExtractionField = ExtractionField()
    application_deadline: ExtractionField = ExtractionField()
    required_documents_and_supporting_conditions: ExtractionField = ExtractionField()


class ExtractionRun(BaseModel):
    document_id: str
    model_name: Optional[str] = None


class VerificationUpdate(BaseModel):
    human_value: Optional[str] = None
    verification_status: VerificationStatus

    @model_validator(mode="after")
    def validate_status_value(self) -> "VerificationUpdate":
        if self.human_value is not None:
            self.human_value = self.human_value.strip() or None
        if self.verification_status in {VerificationStatus.verified, VerificationStatus.corrected}:
            if self.human_value is None:
                raise ValueError("Verified and corrected fields require a human value.")
        if self.verification_status == VerificationStatus.missing and self.human_value is not None:
            raise ValueError("Missing fields must not include a human value.")
        return self


class MatchRequest(BaseModel):
    profile_id: str


class MatchRecommendation(BaseModel):
    result_id: str
    grant_id: str
    grant_name: str
    issuing_department: Optional[str] = None
    matching_score: float
    eligibility_status: EligibilityStatus
    matching_reasons: list[str]
    potential_issues: list[str]
    funding_amount: Optional[str] = None
    application_deadline: Optional[str] = None
    required_documents: Optional[str] = None
    source_url: Optional[str] = None


class TenderCreate(BaseModel):
    title: str
    issuing_authority: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    location: Optional[str] = None
    deadline: Optional[str] = None
    estimated_budget: Optional[str] = None
    source_url: Optional[str] = None


class ExpertReviewCreate(BaseModel):
    matching_result_id: str
    relevance: str = Field(pattern="^(Relevant|Partially Relevant|Not Relevant|Requires Review)$")
    eligibility_classification_correct: Optional[bool] = None
    reviewer_note: Optional[str] = None
