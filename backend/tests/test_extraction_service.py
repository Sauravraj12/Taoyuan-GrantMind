import fitz
import pytest

from app.extraction.service import extract_15_fields, validate_pdf_bytes
from app.schemas import Extraction15Field


SOURCE_TEXT = """[RESEARCH DEMO DOCUMENT - NOT AN OFFICIAL GOVERNMENT NOTICE]
Taoyuan GrantMind Demonstration Subsidy
Issuing Department: Research Demonstration Bureau
Eligible Applicant Type: Startup or Youth Entrepreneurship Team
Geographic Eligibility: Taoyuan
Business Registration: A registered business or qualifying team
Company Establishment: This demo has no verified age requirement
Industry Eligibility: AI, healthcare technology, digital innovation
Project Scope: AI-based development and commercialization
Funding Amount: Demo allocation only
Application Start Date: Not specified
Application Deadline: Not specified
Required Documents: Business plan and simulated supporting documents
This document is fabricated solely for software demonstration.
It must not be presented as an official subsidy or funding notice."""


def test_fallback_maps_labeled_values_and_preserves_exact_evidence(monkeypatch):
    monkeypatch.setattr("app.extraction.service.extract_with_configured_llm", lambda _: None)

    extracted = extract_15_fields(SOURCE_TEXT)

    assert len(Extraction15Field.model_fields) == 15
    assert extracted.program_name.value == "Taoyuan GrantMind Demonstration Subsidy"
    assert extracted.issuing_department.value == "Research Demonstration Bureau"
    assert extracted.eligible_applicant_type.value == ["Startup", "Youth Entrepreneurship Team"]
    assert extracted.project_application_scope.value == "AI-based development and commercialization"
    assert extracted.project_application_scope.evidence == "Project Scope: AI-based development and commercialization"
    assert extracted.application_deadline.value is None
    assert extracted.application_deadline.evidence == "Application Deadline: Not specified"
    assert extracted.capital_requirements.value is None
    assert extracted.capital_requirements.evidence is None
    assert extracted.program_name.confidence is None


def test_invalid_pdf_bytes_are_rejected():
    with pytest.raises(ValueError, match="readable PDF"):
        validate_pdf_bytes(b"not a PDF")


def test_valid_pdf_bytes_pass_validation():
    document = fitz.open()
    document.new_page()
    content = document.tobytes()
    document.close()

    validate_pdf_bytes(content)
