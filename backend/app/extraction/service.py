import json
from pathlib import Path

import fitz

from app.extraction.providers import extract_with_configured_llm
from app.schemas import Extraction15Field


def extract_pdf_text(path: str) -> str:
    with fitz.open(path) as document:
        text = "\n".join(page.get_text("text") for page in document)
    return text.strip()


def extract_15_fields(text: str, model_name: str = "rule-based-fallback") -> Extraction15Field:
    """Uses a configured provider when available; otherwise uses a no-guess fallback."""
    llm_result = extract_with_configured_llm(text)
    if llm_result:
        try:
            return Extraction15Field.model_validate(llm_result)
        except Exception:
            pass
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    title = lines[0][:500] if lines else None
    evidence = "\n".join(lines[:20])

    return Extraction15Field(
        program_name={"value": title, "evidence": title, "confidence": 0.25 if title else None},
        issuing_department={"value": None, "evidence": None, "confidence": None},
        eligible_applicant_type={"value": None, "evidence": None, "confidence": None},
        geographic_eligibility={"value": None, "evidence": None, "confidence": None},
        business_registration_requirements={"value": None, "evidence": None, "confidence": None},
        company_establishment_years={"value": None, "evidence": None, "confidence": None},
        capital_requirements={"value": None, "evidence": None, "confidence": None},
        employee_requirements={"value": None, "evidence": None, "confidence": None},
        industry_eligibility={"value": None, "evidence": None, "confidence": None},
        project_application_scope={"value": None, "evidence": evidence or None, "confidence": None},
        funding_amount_or_subsidy_limit={"value": None, "evidence": None, "confidence": None},
        matching_fund_or_self_funding={"value": None, "evidence": None, "confidence": None},
        application_start_date={"value": None, "evidence": None, "confidence": None},
        application_deadline={"value": None, "evidence": None, "confidence": None},
        required_documents_and_supporting_conditions={"value": None, "evidence": None, "confidence": None},
    )
