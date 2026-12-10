import enum
import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import JSON, Date, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.utcnow()


def uuid_str() -> str:
    return str(uuid.uuid4())


class DocumentStatus(str, enum.Enum):
    uploaded = "uploaded"
    processing = "processing"
    extracted = "extracted"
    verified = "verified"
    failed = "failed"


class VerificationStatus(str, enum.Enum):
    pending = "pending"
    verified = "verified"
    corrected = "corrected"
    missing = "missing"
    uncertain = "uncertain"


class EligibilityStatus(str, enum.Enum):
    eligible = "eligible"
    potentially_eligible = "potentially_eligible"
    not_eligible = "not_eligible"
    requires_manual_review = "requires_manual_review"


class GovernmentDepartment(Base):
    __tablename__ = "government_departments"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    name_zh: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class OfficialSource(Base):
    __tablename__ = "official_sources"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(255))
    url: Mapped[str] = mapped_column(Text)
    department_id: Mapped[Optional[str]] = mapped_column(ForeignKey("government_departments.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    title: Mapped[str] = mapped_column(String(500))
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    original_filename: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    stored_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    document_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    publication_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[DocumentStatus] = mapped_column(Enum(DocumentStatus), default=DocumentStatus.uploaded)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)


class GrantProgram(Base):
    __tablename__ = "grant_programs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    program_name: Mapped[str] = mapped_column(String(500))
    issuing_department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("documents.id"), nullable=True)
    eligible_applicant_type: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    geographic_eligibility: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    business_registration: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    establishment_years: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    capital_requirements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    employee_requirements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    industry_eligibility: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    project_scope: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    funding_amount: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    matching_fund: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    application_start: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    application_deadline: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    required_documents: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(30), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)


class ExtractionResult(Base):
    __tablename__ = "extraction_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    grant_id: Mapped[Optional[str]] = mapped_column(ForeignKey("grant_programs.id"), nullable=True)
    field_name: Mapped[str] = mapped_column(String(100))
    extracted_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    prompt_version: Mapped[str] = mapped_column(String(50), default="1.0")
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(Enum(VerificationStatus), default=VerificationStatus.pending)
    human_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extracted_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ApplicantProfile(Base):
    __tablename__ = "applicant_profiles"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    organization_name: Mapped[str] = mapped_column(String(255))
    applicant_type: Mapped[str] = mapped_column(String(100))
    business_location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    establishment_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    registered_capital: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    employee_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    industry: Mapped[str] = mapped_column(String(255))
    business_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    project_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    funding_requirement: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    intended_application_period: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)


class MatchingResult(Base):
    __tablename__ = "matching_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    profile_id: Mapped[str] = mapped_column(ForeignKey("applicant_profiles.id"))
    grant_id: Mapped[str] = mapped_column(ForeignKey("grant_programs.id"))
    score: Mapped[float] = mapped_column(Float)
    eligibility_status: Mapped[EligibilityStatus] = mapped_column(Enum(EligibilityStatus))
    reasons: Mapped[list] = mapped_column(JSON)
    issues: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class TenderOpportunity(Base):
    __tablename__ = "tender_opportunities"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    title: Mapped[str] = mapped_column(String(500))
    issuing_authority: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    requirements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    deadline: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    estimated_budget: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ProcessingLog(Base):
    __tablename__ = "processing_logs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("documents.id"), nullable=True)
    stage: Mapped[str] = mapped_column(String(100))
    success: Mapped[bool] = mapped_column(default=True)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ExpertReview(Base):
    __tablename__ = "expert_reviews"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    matching_result_id: Mapped[str] = mapped_column(ForeignKey("matching_results.id"), unique=True)
    relevance: Mapped[str] = mapped_column(String(30))
    eligibility_classification_correct: Mapped[Optional[bool]] = mapped_column(nullable=True)
    reviewer_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=uuid_str)
    run_type: Mapped[str] = mapped_column(String(50))
    metrics: Mapped[list] = mapped_column(JSON)
    prompt_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    model_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    processing_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    token_usage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
