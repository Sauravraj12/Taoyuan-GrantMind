import re

import fitz

from app.extraction.providers import extract_with_configured_llm
from app.schemas import Extraction15Field


def extract_pdf_text(path: str) -> str:
    with fitz.open(path) as document:
        text = "\n".join(page.get_text("text") for page in document)
    return text.strip()


def validate_pdf_bytes(content: bytes) -> None:
    try:
        with fitz.open(stream=content, filetype="pdf") as document:
            if document.page_count == 0:
                raise ValueError("PDF contains no pages.")
    except (fitz.FileDataError, fitz.EmptyFileError) as exc:
        raise ValueError("Uploaded file is not a readable PDF.") from exc


FIELD_LABELS = {
    "issuing_department": ("issuing department", "issuing authority"),
    "eligible_applicant_type": ("eligible applicant type", "eligible applicants"),
    "geographic_eligibility": ("geographic eligibility", "eligible location"),
    "business_registration_requirements": ("business registration", "registration requirements"),
    "company_establishment_years": ("company establishment", "company age", "establishment years"),
    "capital_requirements": ("capital requirements", "registered capital"),
    "employee_requirements": ("employee requirements", "employee count"),
    "industry_eligibility": ("industry eligibility", "eligible industry"),
    "project_application_scope": ("project scope", "application scope"),
    "funding_amount_or_subsidy_limit": ("funding amount", "subsidy limit"),
    "matching_fund_or_self_funding": ("matching fund", "self-funding", "self funding"),
    "application_start_date": ("application start date", "application start"),
    "application_deadline": ("application deadline", "application end date"),
    "required_documents_and_supporting_conditions": ("required documents", "supporting conditions"),
}


def _is_unspecified(value: str) -> bool:
    return value.strip().casefold() in {
        "not specified",
        "not provided",
        "unspecified",
        "unknown",
        "n/a",
        "na",
        "none",
    }


def _applicant_types(value: str) -> list[str]:
    return [
        item.strip()
        for item in re.split(r"\s+or\s+|[,;]", value, flags=re.IGNORECASE)
        if item.strip()
    ]


def extract_15_fields(text: str) -> Extraction15Field:
    """Uses a configured provider when available; otherwise uses a no-guess fallback."""
    llm_result = extract_with_configured_llm(text)
    if llm_result:
        return Extraction15Field.model_validate(llm_result)

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    extracted: dict[str, dict[str, object | None]] = {
        field_name: {"value": None, "evidence": None, "confidence": None}
        for field_name in Extraction15Field.model_fields
    }

    labels = {
        field_name: (*field_labels, field_name.replace("_", " "))
        for field_name, field_labels in FIELD_LABELS.items()
    }
    labels["program_name"] = ("program name", "program title", "grant name")

    title_candidates: list[str] = []
    for line in lines:
        if line.startswith("[") or "not an official government notice" in line.casefold():
            continue
        if "fabricated solely for software demonstration" in line.casefold():
            continue
        if "must not be presented as an official" in line.casefold():
            continue

        matched_field = None
        matched_value = None
        for field_name, field_labels in labels.items():
            label_pattern = "|".join(re.escape(label) for label in field_labels)
            match = re.match(rf"^(?:{label_pattern})\s*:\s*(.*)$", line, re.IGNORECASE)
            if match:
                matched_field = field_name
                matched_value = match.group(1).strip()
                break

        if matched_field:
            if matched_value:
                value: object | None = None if _is_unspecified(matched_value) else matched_value
                if matched_field == "eligible_applicant_type" and value is not None:
                    value = _applicant_types(str(value))
                extracted[matched_field] = {
                    "value": value,
                    "evidence": line,
                    "confidence": None,
                }
            continue

        if ":" not in line and not title_candidates:
            title_candidates.append(line)

    if extracted["program_name"]["value"] is None and title_candidates:
        title = title_candidates[0][:500]
        extracted["program_name"] = {"value": title, "evidence": title, "confidence": None}

    return Extraction15Field.model_validate(extracted)
