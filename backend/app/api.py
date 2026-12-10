import hashlib
import json
import csv
import io
import re
from collections import Counter
from fastapi.responses import FileResponse, StreamingResponse
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database import get_db
from app.extraction.providers import configured_extraction_model_name
from app.extraction.service import extract_15_fields, extract_pdf_text, validate_pdf_bytes
from app.matching.engine import recommend
from app.models import (
    ApplicantProfile,
    Document,
    DocumentStatus,
    ExtractionResult,
    GrantProgram,
    MatchingResult,
    TenderOpportunity,
    ExpertReview,
    EvaluationRun,
    VerificationStatus,
)
from app.schemas import (
    DocumentOut,
    GrantCreate,
    GrantOut,
    MatchRequest,
    MatchRecommendation,
    ProfileCreate,
    ProfileOut,
    TenderCreate,
    VerificationUpdate,
    ExpertReviewCreate,
)

router = APIRouter()
UPLOAD_DIR = Path(get_settings().upload_dir)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
GRANT_FIELD_MAP = {
    "program_name": "program_name",
    "issuing_department": "issuing_department",
    "eligible_applicant_type": "eligible_applicant_type",
    "geographic_eligibility": "geographic_eligibility",
    "business_registration_requirements": "business_registration",
    "company_establishment_years": "establishment_years",
    "capital_requirements": "capital_requirements",
    "employee_requirements": "employee_requirements",
    "industry_eligibility": "industry_eligibility",
    "project_application_scope": "project_scope",
    "funding_amount_or_subsidy_limit": "funding_amount",
    "matching_fund_or_self_funding": "matching_fund",
    "application_start_date": "application_start",
    "application_deadline": "application_deadline",
    "required_documents_and_supporting_conditions": "required_documents",
}
FINAL_VERIFICATION_STATUSES = {
    VerificationStatus.verified,
    VerificationStatus.corrected,
    VerificationStatus.missing,
}


def _review_priority(row: ExtractionResult) -> int:
    if row.verification_status in FINAL_VERIFICATION_STATUSES:
        return 2
    if row.verification_status == VerificationStatus.uncertain:
        return 1
    return 0


def _all_fields_verified(rows: list[ExtractionResult]) -> bool:
    return (
        {row.field_name for row in rows} == set(GRANT_FIELD_MAP)
        and all(row.verification_status in FINAL_VERIFICATION_STATUSES for row in rows)
    )


def _current_extraction_rows(db: Session, document_id: Optional[str] = None) -> list[ExtractionResult]:
    query = db.query(ExtractionResult)
    if document_id is not None:
        query = query.filter(ExtractionResult.document_id == document_id)
    rows = query.order_by(ExtractionResult.extracted_at.desc(), ExtractionResult.id.desc()).all()
    current: dict[tuple[str, str], ExtractionResult] = {}
    for row in rows:
        key = (row.document_id, row.field_name)
        previous = current.get(key)
        if previous is None or _review_priority(row) > _review_priority(previous):
            current[key] = row
    return list(current.values())


def _current_grants(db: Session) -> list[GrantProgram]:
    rows = db.query(GrantProgram).order_by(GrantProgram.created_at.desc(), GrantProgram.id.desc()).all()
    current: list[GrantProgram] = []
    seen_document_ids: set[str] = set()
    for row in rows:
        if row.document_id:
            if row.document_id in seen_document_ids:
                continue
            seen_document_ids.add(row.document_id)
        current.append(row)
    return current


def _serialized_value(value: object | None) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _grant_value(field_name: str, value: object | None) -> object | None:
    if field_name != "eligible_applicant_type":
        return value
    if value is None:
        return None
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, list):
            return parsed
        return [value]
    return [str(value)]


def _apply_grant_value(grant: GrantProgram, field_name: str, value: object | None) -> None:
    grant_field = GRANT_FIELD_MAP[field_name]
    if field_name == "program_name":
        if value is not None and str(value).strip():
            grant.program_name = str(value).strip()
        return
    setattr(grant, grant_field, _grant_value(field_name, value))


def _is_simulated_grant(grant: GrantProgram) -> bool:
    name = grant.program_name.casefold()
    source = (grant.source_url or "").casefold()
    return name.startswith(("[demo]", "[research demo")) or "demo.local" in source


def _matching_run_result_ids(run: EvaluationRun) -> list[str]:
    result_ids: list[str] = []
    if isinstance(run.metrics, list):
        for item in run.metrics:
            if isinstance(item, dict):
                values = item.get("matching_result_ids")
                if isinstance(values, list):
                    result_ids.extend(value for value in values if isinstance(value, str))
    return result_ids


@router.get("/health")
def health():
    return {"status": "ok", "service": "Taoyuan GrantMind API"}


@router.get("/api/system/status")
def system_status(db: Session = Depends(get_db)):
    return {
        "database": "connected",
        "grants": len(_current_grants(db)),
        "grant_records": db.query(GrantProgram).count(),
        "documents": db.query(Document).count(),
        "extraction_fields": len(_current_extraction_rows(db)),
        "extraction_records": db.query(ExtractionResult).count(),
        "profiles": db.query(ApplicantProfile).count(),
    }


@router.get("/api/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total_documents = db.query(Document).count()
    extracted_documents = db.query(Document).filter(Document.status == DocumentStatus.extracted).count()
    verified_documents = db.query(Document).filter(Document.status == DocumentStatus.verified).count()
    failed_documents = db.query(Document).filter(Document.status == DocumentStatus.failed).count()
    grants = _current_grants(db)
    extraction_rows = _current_extraction_rows(db)
    matching_runs = db.query(EvaluationRun).filter(EvaluationRun.run_type == "matching").all()
    tracked_result_ids = {
        result_id
        for run in matching_runs
        for result_id in _matching_run_result_ids(run)
    }
    extraction_record_count = db.query(ExtractionResult).count()
    grant_record_count = db.query(GrantProgram).count()
    matching_result_count = db.query(MatchingResult).count()
    simulated_grants = sum(_is_simulated_grant(grant) for grant in grants)
    return {
        "total_grant_programs": len(grants),
        "total_grant_records": grant_record_count,
        "duplicate_grant_records": max(0, grant_record_count - len(grants)),
        "simulated_grant_programs": simulated_grants,
        "source_unverified_grant_programs": len(grants) - simulated_grants,
        "total_documents": total_documents,
        "extracted_records": len(extraction_rows),
        "extraction_record_count": extraction_record_count,
        "duplicate_extraction_records": max(0, extraction_record_count - len(extraction_rows)),
        "records_awaiting_verification": sum(
            row.verification_status == VerificationStatus.pending for row in extraction_rows
        ),
        "records_verified": sum(
            row.verification_status in FINAL_VERIFICATION_STATUSES for row in extraction_rows
        ),
        "records_uncertain": sum(
            row.verification_status == VerificationStatus.uncertain for row in extraction_rows
        ),
        "active_opportunities": sum(grant.application_deadline is not None for grant in grants),
        "document_status": {
            "extracted": extracted_documents,
            "verified": verified_documents,
            "failed": failed_documents,
            "other": max(0, total_documents - extracted_documents - verified_documents - failed_documents),
        },
        "matching_runs": len(matching_runs),
        "matching_results": matching_result_count,
        "unattributed_matching_results": max(0, matching_result_count - len(tracked_result_ids)),
    }


@router.get("/api/dashboard/analytics")
def dashboard_analytics(db: Session = Depends(get_db)):
    grants = _current_grants(db)
    department_counts = Counter(grant.issuing_department for grant in grants)
    industry_counts = Counter(grant.industry_eligibility for grant in grants)
    return {
        "grants_by_department": [
            {"name": name or "未識別 / Unidentified", "value": count}
            for name, count in department_counts.items()
        ],
        "grants_by_industry": [
            {"name": name or "未識別 / Unidentified", "value": count}
            for name, count in industry_counts.items()
        ],
    }


@router.post("/api/documents/upload", response_model=DocumentOut)
async def upload_document(
    title: str,
    source_url: Optional[str] = None,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF uploads are supported.")
    content = await file.read()
    upload_limit = get_settings().max_upload_bytes
    if len(content) > upload_limit:
        raise HTTPException(413, f"PDF exceeds the {upload_limit // (1024 * 1024)} MB upload limit.")
    try:
        validate_pdf_bytes(content)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    document_hash = hashlib.sha256(content).hexdigest()
    existing = db.query(Document).filter(Document.document_hash == document_hash).first()
    if existing:
        raise HTTPException(409, "This document has already been uploaded.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    target = UPLOAD_DIR / f"{document_hash}.pdf"
    target.write_bytes(content)
    document = Document(
        title=title,
        source_url=source_url,
        original_filename=filename,
        stored_path=str(target),
        document_hash=document_hash,
        mime_type=file.content_type or "application/pdf",
        status=DocumentStatus.uploaded,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.get("/api/documents", response_model=list[DocumentOut])
def list_documents(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Document).offset(skip).limit(limit).all()


@router.get("/api/documents/{document_id}", response_model=DocumentOut)
def get_document(document_id: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(404, "Document not found.")
    return document


@router.get("/api/documents/{document_id}/file")
def get_document_file(document_id: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(404, "Document not found.")
    if not document.stored_path:
        raise HTTPException(404, "The source PDF is not available.")
    path = Path(document.stored_path)
    if not path.is_file():
        raise HTTPException(404, "The source PDF is no longer available.")
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=document.original_filename or f"{document.id}.pdf",
    )


@router.post("/api/documents/{document_id}/process", response_model=DocumentOut)
def process_document(document_id: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(404, "Document not found.")
    if not document.stored_path:
        raise HTTPException(400, "Document has no stored PDF.")
    if document.status == DocumentStatus.processing:
        raise HTTPException(409, "This document is already being processed.")

    document.status = DocumentStatus.processing
    document.error_message = None
    db.commit()
    try:
        text = extract_pdf_text(document.stored_path)
        if not text:
            raise ValueError("No readable text was found in the PDF; scanned PDFs require OCR.")
        document.raw_text = text
        extraction = extract_15_fields(text)
        existing_rows = {
            row.field_name: row
            for row in _current_extraction_rows(db, document.id)
        }
        grant = (
            db.query(GrantProgram)
            .filter(GrantProgram.document_id == document.id)
            .order_by(GrantProgram.created_at.desc(), GrantProgram.id.desc())
            .first()
        )
        if grant is None:
            grant = GrantProgram(
                program_name=str(extraction.program_name.value or document.title),
                source_url=document.source_url,
                document_id=document.id,
                extraction_status="pending_verification",
            )
            db.add(grant)
            db.flush()

        for field_name in GRANT_FIELD_MAP:
            field = getattr(extraction, field_name)
            row = existing_rows.get(field_name)
            if row is None:
                row = ExtractionResult(
                    document_id=document.id,
                    grant_id=grant.id,
                    field_name=field_name,
                    verification_status=VerificationStatus.pending,
                )
                db.add(row)
                existing_rows[field_name] = row

            if row.verification_status == VerificationStatus.pending:
                row.extracted_value = _serialized_value(field.value)
                row.evidence = field.evidence
                row.confidence = field.confidence
                row.model_name = configured_extraction_model_name()
                row.grant_id = row.grant_id or grant.id
                grant_value = field.value
            elif row.verification_status in FINAL_VERIFICATION_STATUSES:
                grant_value = row.human_value if row.verification_status != VerificationStatus.missing else None
            else:
                grant_value = row.extracted_value

            if row.verification_status != VerificationStatus.missing or field_name != "program_name":
                _apply_grant_value(grant, field_name, grant_value)

        db.flush()
        current_rows = _current_extraction_rows(db, document.id)
        complete = _all_fields_verified(current_rows)
        document.status = DocumentStatus.verified if complete else DocumentStatus.extracted
        grant.extraction_status = "verified" if complete else "pending_verification"
        db.commit()
        db.refresh(document)
        return document
    except Exception as exc:
        db.rollback()
        failed_document = db.query(Document).filter(Document.id == document_id).first()
        if failed_document is not None:
            failed_document.status = DocumentStatus.failed
            failed_document.error_message = str(exc)
        db.commit()
        raise HTTPException(500, f"Document processing failed: {exc}")


@router.get("/api/grants", response_model=list[GrantOut])
def list_grants(
    skip: int = 0,
    limit: int = 100,
    department: Optional[str] = None,
    include_history: bool = False,
    db: Session = Depends(get_db),
):
    if include_history:
        rows = db.query(GrantProgram).order_by(GrantProgram.created_at.desc(), GrantProgram.id.desc()).all()
    else:
        rows = _current_grants(db)
    if department:
        rows = [
            row for row in rows
            if department.casefold() in (row.issuing_department or "").casefold()
        ]
    return rows[skip:skip + limit]


@router.get("/api/grants/{grant_id}", response_model=GrantOut)
def get_grant(grant_id: str, db: Session = Depends(get_db)):
    grant = db.query(GrantProgram).filter(GrantProgram.id == grant_id).first()
    if not grant:
        raise HTTPException(404, "Grant not found.")
    return grant


@router.post("/api/grants", response_model=GrantOut)
def create_grant(payload: GrantCreate, db: Session = Depends(get_db)):
    grant = GrantProgram(**payload.model_dump())
    db.add(grant)
    db.commit()
    db.refresh(grant)
    return grant


@router.put("/api/grants/{grant_id}", response_model=GrantOut)
def update_grant(grant_id: str, payload: GrantCreate, db: Session = Depends(get_db)):
    grant = db.query(GrantProgram).filter(GrantProgram.id == grant_id).first()
    if not grant:
        raise HTTPException(404, "Grant not found.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(grant, key, value)
    db.commit()
    db.refresh(grant)
    return grant


@router.delete("/api/grants/{grant_id}", status_code=204)
def delete_grant(grant_id: str, db: Session = Depends(get_db)):
    grant = db.query(GrantProgram).filter(GrantProgram.id == grant_id).first()
    if not grant:
        raise HTTPException(404, "Grant not found.")
    db.delete(grant)
    db.commit()
    return None


@router.get("/api/extraction/{document_id}")
def get_extraction(document_id: str, include_history: bool = False, db: Session = Depends(get_db)):
    if include_history:
        rows = (
            db.query(ExtractionResult)
            .filter(ExtractionResult.document_id == document_id)
            .order_by(ExtractionResult.extracted_at.desc(), ExtractionResult.id.desc())
            .all()
        )
    else:
        rows = _current_extraction_rows(db, document_id)
    if not rows:
        raise HTTPException(404, "No extraction found for this document.")
    field_order = {field_name: index for index, field_name in enumerate(GRANT_FIELD_MAP)}
    rows.sort(key=lambda row: field_order.get(row.field_name, len(field_order)))
    return [
        {
            "id": row.id,
            "field_name": row.field_name,
            "extracted_value": row.extracted_value,
            "evidence": row.evidence,
            "model_name": row.model_name,
            "confidence": row.confidence,
            "verification_status": row.verification_status,
            "human_value": row.human_value,
        }
        for row in rows
    ]


@router.put("/api/extraction/{extraction_id}/verify")
def verify_extraction(extraction_id: str, payload: VerificationUpdate, db: Session = Depends(get_db)):
    row = db.query(ExtractionResult).filter(ExtractionResult.id == extraction_id).first()
    if not row:
        raise HTTPException(404, "Extraction result not found.")
    row.human_value = payload.human_value
    row.verification_status = payload.verification_status
    grant = (
        db.query(GrantProgram)
        .filter(GrantProgram.document_id == row.document_id)
        .order_by(GrantProgram.created_at.desc(), GrantProgram.id.desc())
        .first()
    )
    if grant is None and row.grant_id:
        grant = db.query(GrantProgram).filter(GrantProgram.id == row.grant_id).first()
    if payload.verification_status in FINAL_VERIFICATION_STATUSES:
        if grant is not None and not (
            payload.verification_status == VerificationStatus.missing and row.field_name == "program_name"
        ):
            value = None if payload.verification_status == VerificationStatus.missing else payload.human_value
            if row.field_name in GRANT_FIELD_MAP:
                _apply_grant_value(grant, row.field_name, value)
    db.flush()
    document = db.query(Document).filter(Document.id == row.document_id).first()
    current_rows = _current_extraction_rows(db, row.document_id)
    complete = _all_fields_verified(current_rows)
    if document is not None:
        document.status = DocumentStatus.verified if complete else DocumentStatus.extracted
    if grant is not None:
        grant.extraction_status = "verified" if complete else "pending_verification"
    db.commit()
    db.refresh(row)
    return {"id": row.id, "human_value": row.human_value, "verification_status": row.verification_status}


@router.post("/api/profiles", response_model=ProfileOut)
def create_profile(payload: ProfileCreate, db: Session = Depends(get_db)):
    profile = ApplicantProfile(**payload.model_dump())
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/api/profiles", response_model=list[ProfileOut])
def list_profiles(db: Session = Depends(get_db)):
    return db.query(ApplicantProfile).all()


@router.get("/api/profiles/{profile_id}", response_model=ProfileOut)
def get_profile(profile_id: str, db: Session = Depends(get_db)):
    profile = db.query(ApplicantProfile).filter(ApplicantProfile.id == profile_id).first()
    if not profile:
        raise HTTPException(404, "Profile not found.")
    return profile


@router.put("/api/profiles/{profile_id}", response_model=ProfileOut)
def update_profile(profile_id: str, payload: ProfileCreate, db: Session = Depends(get_db)):
    profile = db.query(ApplicantProfile).filter(ApplicantProfile.id == profile_id).first()
    if not profile:
        raise HTTPException(404, "Profile not found.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile


@router.post("/api/matching/recommend", response_model=list[MatchRecommendation])
def matching_recommend(payload: MatchRequest, db: Session = Depends(get_db)):
    profile = db.query(ApplicantProfile).filter(ApplicantProfile.id == payload.profile_id).first()
    if not profile:
        raise HTTPException(404, "Applicant profile not found.")
    grants = _current_grants(db)
    recommendations = recommend(profile, grants)
    output = []
    result_ids: list[str] = []
    run = EvaluationRun(run_type="matching", metrics=[])
    db.add(run)
    db.flush()
    for item in recommendations:
        grant = item["grant"]
        result = MatchingResult(
            profile_id=profile.id,
            grant_id=grant.id,
            score=item["score"],
            eligibility_status=item["eligibility_status"],
            reasons=item["reasons"],
            issues=item["issues"],
        )
        db.add(result)
        db.flush()
        result_ids.append(result.id)
        output.append(MatchRecommendation(
            result_id=result.id,
            grant_id=grant.id,
            grant_name=grant.program_name,
            issuing_department=grant.issuing_department,
            matching_score=item["score"],
            eligibility_status=item["eligibility_status"],
            matching_reasons=item["reasons"],
            potential_issues=item["issues"],
            funding_amount=grant.funding_amount,
            application_deadline=grant.application_deadline,
            required_documents=grant.required_documents,
            source_url=grant.source_url,
        ))
    run.metrics = [{"profile_id": profile.id, "matching_result_ids": result_ids}]
    db.commit()
    return output


@router.get("/api/matching/top-five/{profile_id}", response_model=list[MatchRecommendation])
def top_five(profile_id: str, db: Session = Depends(get_db)):
    profile = db.query(ApplicantProfile).filter(ApplicantProfile.id == profile_id).first()
    if not profile:
        raise HTTPException(404, "Applicant profile not found.")
    grants = _current_grants(db)
    output = []
    for item in recommend(profile, grants):
        grant = item["grant"]
        output.append(MatchRecommendation(
            result_id="deterministic-preview",
            grant_id=grant.id,
            grant_name=grant.program_name,
            issuing_department=grant.issuing_department,
            matching_score=item["score"],
            eligibility_status=item["eligibility_status"],
            matching_reasons=item["reasons"],
            potential_issues=item["issues"],
            funding_amount=grant.funding_amount,
            application_deadline=grant.application_deadline,
            required_documents=grant.required_documents,
            source_url=grant.source_url,
        ))
    return output


@router.get("/api/matching/results")
def list_matching_results(db: Session = Depends(get_db)):
    rows = db.query(MatchingResult).order_by(MatchingResult.created_at.desc()).limit(100).all()
    return [
        {
            "id": row.id,
            "profile_id": row.profile_id,
            "grant_id": row.grant_id,
            "score": row.score,
            "eligibility_status": row.eligibility_status.value,
            "reasons": row.reasons,
            "issues": row.issues,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@router.get("/api/tenders")
def list_tenders(db: Session = Depends(get_db)):
    return db.query(TenderOpportunity).all()


@router.post("/api/tenders/ingest")
def ingest_tender(payload: TenderCreate, db: Session = Depends(get_db)):
    tender = TenderOpportunity(**payload.model_dump())
    db.add(tender)
    db.commit()
    db.refresh(tender)
    return tender


@router.get("/api/evaluation/metrics")
def evaluation_metrics(db: Session = Depends(get_db)):
    rows = _current_extraction_rows(db)
    annotated = [
        row for row in rows
        if row.verification_status in FINAL_VERIFICATION_STATUSES
    ]
    field_stats: dict[str, dict[str, int]] = {}

    def normalized(field_name: str, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        if field_name == "eligible_applicant_type":
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError:
                parsed = value
            if isinstance(parsed, list):
                types = parsed
            elif isinstance(parsed, str):
                types = [
                    item.strip()
                    for item in re.split(r"\s+or\s+|[,;]", parsed, flags=re.IGNORECASE)
                    if item.strip()
                ]
            else:
                types = [value]
            return json.dumps(
                sorted(str(item).strip().casefold() for item in types),
                ensure_ascii=False,
                separators=(",", ":"),
            ) if types else None
        try:
            parsed = json.loads(value)
            if isinstance(parsed, (list, dict)):
                return json.dumps(parsed, ensure_ascii=False, sort_keys=True, separators=(",", ":")).casefold()
        except (json.JSONDecodeError, TypeError):
            pass
        return " ".join(value.split()).casefold()

    for row in annotated:
        stats = field_stats.setdefault(row.field_name, {"tp": 0, "fp": 0, "fn": 0, "correct": 0, "total": 0, "missing": 0})
        stats["total"] += 1
        reference = normalized(row.field_name, row.human_value)
        predicted = normalized(row.field_name, row.extracted_value)
        if reference == predicted:
            stats["correct"] += 1
            if reference is not None:
                stats["tp"] += 1
        else:
            if predicted is not None:
                stats["fp"] += 1
            if reference is not None:
                stats["fn"] += 1
        if predicted is None:
            stats["missing"] += 1

    fields = {}
    for name, stats in field_stats.items():
        has_positive_cases = stats["tp"] + stats["fp"] + stats["fn"] > 0
        precision = stats["tp"] / (stats["tp"] + stats["fp"]) if stats["tp"] + stats["fp"] else (0.0 if has_positive_cases else None)
        recall = stats["tp"] / (stats["tp"] + stats["fn"]) if stats["tp"] + stats["fn"] else (0.0 if has_positive_cases else None)
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision is not None and recall is not None and precision + recall
            else (0.0 if precision is not None and recall is not None else None)
        )
        fields[name] = {
            "precision": round(precision, 4) if precision is not None else None,
            "recall": round(recall, 4) if recall is not None else None,
            "f1": round(f1, 4) if f1 is not None else None,
            "accuracy": round(stats["correct"] / stats["total"], 4),
            "missing_field_rate": round(stats["missing"] / stats["total"], 4),
            "annotated_count": stats["total"],
        }

    valid_f1 = [item["f1"] for item in fields.values() if item["f1"] is not None]
    overall_f1 = sum(valid_f1) / len(valid_f1) if valid_f1 else None
    total_tp = sum(stats["tp"] for stats in field_stats.values())
    total_fp = sum(stats["fp"] for stats in field_stats.values())
    total_fn = sum(stats["fn"] for stats in field_stats.values())
    has_micro_cases = total_tp + total_fp + total_fn > 0
    micro_precision = total_tp / (total_tp + total_fp) if total_tp + total_fp else (0.0 if has_micro_cases else None)
    micro_recall = total_tp / (total_tp + total_fn) if total_tp + total_fn else (0.0 if has_micro_cases else None)
    micro_f1 = (
        2 * micro_precision * micro_recall / (micro_precision + micro_recall)
        if micro_precision is not None and micro_recall is not None and micro_precision + micro_recall
        else (0.0 if micro_precision is not None and micro_recall is not None else None)
    )
    ranked_accuracy = [(name, item["accuracy"]) for name, item in fields.items()]
    highest_accuracy = max(ranked_accuracy, key=lambda item: item[1])[0] if ranked_accuracy else None
    lowest_accuracy = min(ranked_accuracy, key=lambda item: item[1])[0] if ranked_accuracy else None
    expert_reviews = db.query(ExpertReview).all()
    review_by_result_id = {review.matching_result_id: review for review in expert_reviews}
    matching_results = {
        result.id: result for result in db.query(MatchingResult).all()
    }
    matching_runs = db.query(EvaluationRun).filter(EvaluationRun.run_type == "matching").all()
    evaluated_runs = 0
    top_five_hits = 0
    tracked_result_ids: set[str] = set()
    valid_relevance_labels = {"Relevant", "Partially Relevant", "Not Relevant"}
    for run in matching_runs:
        result_ids = _matching_run_result_ids(run)
        tracked_result_ids.update(result_ids)
        if not result_ids or any(result_id not in matching_results for result_id in result_ids):
            continue
        reviews = [review_by_result_id.get(result_id) for result_id in result_ids]
        if any(review is None or review.relevance not in valid_relevance_labels for review in reviews):
            continue
        evaluated_runs += 1
        if any(review.relevance in {"Relevant", "Partially Relevant"} for review in reviews if review):
            top_five_hits += 1
    binary_reviews = [
        review for review in expert_reviews if review.relevance in valid_relevance_labels
    ]
    unattributed_matching_results = max(0, len(matching_results) - len(tracked_result_ids))
    if not matching_runs:
        matching_status = "No recommendation batches have been recorded."
    elif evaluated_runs:
        matching_status = (
            f"Top-5 hit rate uses {evaluated_runs} complete expert-labeled batch(es); "
            f"{len(matching_runs) - evaluated_runs} batch(es) are incomplete."
        )
    else:
        matching_status = (
            "Top-5 hit rate is unavailable until every recommendation in a batch has an expert label."
        )
    if unattributed_matching_results:
        matching_status += f" {unattributed_matching_results} historical result(s) have no recorded batch."
    return {
        "total_documents_evaluated": len({row.document_id for row in annotated}),
        "manually_annotated_documents": len({row.document_id for row in annotated}),
        "total_annotated_fields": len(annotated),
        "total_extraction_fields": len(rows),
        "pending_annotations": sum(row.verification_status == VerificationStatus.pending for row in rows),
        "uncertain_annotations": sum(row.verification_status == VerificationStatus.uncertain for row in rows),
        "duplicate_extraction_records": max(0, db.query(ExtractionResult).count() - len(rows)),
        "overall_extraction_f1": round(overall_f1, 4) if overall_f1 is not None else None,
        "macro_precision": round(sum(item["precision"] for item in fields.values() if item["precision"] is not None) / max(1, sum(item["precision"] is not None for item in fields.values())), 4) if fields else None,
        "macro_recall": round(sum(item["recall"] for item in fields.values() if item["recall"] is not None) / max(1, sum(item["recall"] is not None for item in fields.values())), 4) if fields else None,
        "micro_precision": round(micro_precision, 4) if micro_precision is not None else None,
        "micro_recall": round(micro_recall, 4) if micro_recall is not None else None,
        "micro_f1": round(micro_f1, 4) if micro_f1 is not None else None,
        "highest_performing_field": highest_accuracy,
        "lowest_performing_field": lowest_accuracy,
        "highest_accuracy_field": highest_accuracy,
        "lowest_accuracy_field": lowest_accuracy,
        "field_metrics": fields,
        "top_five_hit_rate": round(top_five_hits / evaluated_runs, 4) if evaluated_runs else None,
        "expert_relevance_rate": (
            round(sum(review.relevance in {"Relevant", "Partially Relevant"} for review in binary_reviews) / len(binary_reviews), 4)
            if binary_reviews else None
        ),
        "expert_review_count": len(expert_reviews),
        "matching_runs_recorded": len(matching_runs),
        "matching_runs_evaluated": evaluated_runs,
        "matching_runs_pending": len(matching_runs) - evaluated_runs,
        "unattributed_matching_results": unattributed_matching_results,
        "matching_evaluation_status": matching_status,
    }


@router.post("/api/evaluation/matching")
def create_expert_review(payload: ExpertReviewCreate, db: Session = Depends(get_db)):
    result = db.query(MatchingResult).filter(MatchingResult.id == payload.matching_result_id).first()
    if not result:
        raise HTTPException(404, "Matching result not found.")
    review = db.query(ExpertReview).filter(ExpertReview.matching_result_id == payload.matching_result_id).first()
    if not review:
        review = ExpertReview(matching_result_id=payload.matching_result_id)
        db.add(review)
    review.relevance = payload.relevance
    review.eligibility_classification_correct = payload.eligibility_classification_correct
    review.reviewer_note = payload.reviewer_note
    db.commit()
    db.refresh(review)
    return review


@router.get("/api/evaluation/matching")
def list_expert_reviews(db: Session = Depends(get_db)):
    return db.query(ExpertReview).all()


@router.get("/api/evaluation/export")
def export_annotations(format: str = "json", include_history: bool = False, db: Session = Depends(get_db)):
    rows = (
        db.query(ExtractionResult).all()
        if include_history
        else _current_extraction_rows(db)
    )
    data = [
        {
            "document_id": row.document_id,
            "field_name": row.field_name,
            "extracted_value": row.extracted_value,
            "evidence": row.evidence,
            "human_value": row.human_value,
            "verification_status": row.verification_status.value,
            "model_name": row.model_name,
            "confidence": row.confidence,
        }
        for row in rows
    ]
    if format.lower() == "csv":
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(data[0].keys()) if data else [
            "document_id", "field_name", "extracted_value", "evidence", "human_value",
            "verification_status", "model_name", "confidence",
        ])
        writer.writeheader()
        writer.writerows(data)
        return StreamingResponse(
            io.BytesIO(buffer.getvalue().encode("utf-8-sig")),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=grantmind_annotations.csv"},
        )
    return StreamingResponse(
        io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=grantmind_annotations.json"},
    )
