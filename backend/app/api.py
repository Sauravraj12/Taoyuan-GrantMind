import hashlib
import json
import shutil
import csv
import io
from fastapi.responses import StreamingResponse
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.extraction.service import extract_15_fields, extract_pdf_text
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
UPLOAD_DIR = Path("backend/data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/health")
def health():
    return {"status": "ok", "service": "Taoyuan GrantMind API"}


@router.get("/api/system/status")
def system_status(db: Session = Depends(get_db)):
    return {
        "database": "connected",
        "grants": db.query(GrantProgram).count(),
        "documents": db.query(Document).count(),
        "profiles": db.query(ApplicantProfile).count(),
    }


@router.get("/api/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total_documents = db.query(Document).count()
    extracted_documents = db.query(Document).filter(Document.status == DocumentStatus.extracted).count()
    verified_documents = db.query(Document).filter(Document.status == DocumentStatus.verified).count()
    failed_documents = db.query(Document).filter(Document.status == DocumentStatus.failed).count()
    return {
        "total_grant_programs": db.query(GrantProgram).count(),
        "total_documents": total_documents,
        "extracted_records": db.query(ExtractionResult).count(),
        "records_awaiting_verification": db.query(ExtractionResult).filter(
            ExtractionResult.verification_status == "pending"
        ).count(),
        "active_opportunities": db.query(GrantProgram).filter(
            GrantProgram.application_deadline.is_not(None)
        ).count(),
        "document_status": {
            "extracted": extracted_documents,
            "verified": verified_documents,
            "failed": failed_documents,
            "other": max(0, total_documents - extracted_documents - verified_documents - failed_documents),
        },
        "matching_runs": db.query(MatchingResult).count(),
    }


@router.get("/api/dashboard/analytics")
def dashboard_analytics(db: Session = Depends(get_db)):
    department_rows = db.query(GrantProgram.issuing_department, func.count(GrantProgram.id)).group_by(
        GrantProgram.issuing_department
    ).all()
    industry_rows = db.query(GrantProgram.industry_eligibility, func.count(GrantProgram.id)).group_by(
        GrantProgram.industry_eligibility
    ).all()
    return {
        "grants_by_department": [
            {"name": name or "未識別 / Unidentified", "value": count}
            for name, count in department_rows
        ],
        "grants_by_industry": [
            {"name": name or "未識別 / Unidentified", "value": count}
            for name, count in industry_rows
        ],
    }


@router.post("/api/documents/upload", response_model=DocumentOut)
async def upload_document(
    title: str,
    source_url: Optional[str] = None,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF uploads are supported.")
    content = await file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(413, "PDF exceeds the 20 MB upload limit.")
    document_hash = hashlib.sha256(content).hexdigest()
    existing = db.query(Document).filter(Document.document_hash == document_hash).first()
    if existing:
        raise HTTPException(409, "This document has already been uploaded.")

    target = UPLOAD_DIR / f"{document_hash}.pdf"
    target.write_bytes(content)
    document = Document(
        title=title,
        source_url=source_url,
        original_filename=file.filename,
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


@router.post("/api/documents/{document_id}/process", response_model=DocumentOut)
def process_document(document_id: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(404, "Document not found.")
    if not document.stored_path:
        raise HTTPException(400, "Document has no stored PDF.")

    document.status = DocumentStatus.processing
    db.commit()
    try:
        text = extract_pdf_text(document.stored_path)
        document.raw_text = text
        extraction = extract_15_fields(text)
        field_map = {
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

        grant = GrantProgram(
            program_name=str(extraction.program_name.value or document.title),
            issuing_department=extraction.issuing_department.value,
            source_url=document.source_url,
            document_id=document.id,
            extraction_status="pending",
        )
        db.add(grant)
        db.flush()

        for field_name, grant_field in field_map.items():
            field = getattr(extraction, field_name)
            value = field.value
            if field_name == "eligible_applicant_type" and value is not None:
                if not isinstance(value, list):
                    value = [value]
            serialized = json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value
            db.add(ExtractionResult(
                document_id=document.id,
                grant_id=grant.id,
                field_name=field_name,
                extracted_value=serialized,
                evidence=field.evidence,
                model_name="rule-based-fallback",
                confidence=field.confidence,
            ))
            if grant_field != "program_name" and value is not None:
                setattr(grant, grant_field, serialized)

        document.status = DocumentStatus.extracted
        grant.extraction_status = "pending_verification"
        db.commit()
        db.refresh(document)
        return document
    except Exception as exc:
        document.status = DocumentStatus.failed
        document.error_message = str(exc)
        db.commit()
        raise HTTPException(500, f"Document processing failed: {exc}")


@router.get("/api/grants", response_model=list[GrantOut])
def list_grants(
    skip: int = 0,
    limit: int = 100,
    department: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(GrantProgram)
    if department:
        query = query.filter(GrantProgram.issuing_department.ilike(f"%{department}%"))
    return query.offset(skip).limit(limit).all()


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
def get_extraction(document_id: str, db: Session = Depends(get_db)):
    rows = db.query(ExtractionResult).filter(ExtractionResult.document_id == document_id).all()
    if not rows:
        raise HTTPException(404, "No extraction found for this document.")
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
    grants = db.query(GrantProgram).all()
    recommendations = recommend(profile, grants)
    output = []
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
    db.commit()
    return output


@router.get("/api/matching/top-five/{profile_id}", response_model=list[MatchRecommendation])
def top_five(profile_id: str, db: Session = Depends(get_db)):
    profile = db.query(ApplicantProfile).filter(ApplicantProfile.id == profile_id).first()
    if not profile:
        raise HTTPException(404, "Applicant profile not found.")
    grants = db.query(GrantProgram).all()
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
    rows = db.query(ExtractionResult).all()
    annotated = [
        row for row in rows
        if row.verification_status.value in {"verified", "corrected"}
        and row.human_value is not None
    ]
    field_stats: dict[str, dict[str, int]] = {}

    def normalized(value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        try:
            parsed = json.loads(value)
            return json.dumps(parsed, ensure_ascii=False, sort_keys=True, separators=(",", ":")).casefold()
        except (json.JSONDecodeError, TypeError):
            return " ".join(value.split()).casefold()

    for row in rows:
        if row not in annotated:
            continue
        stats = field_stats.setdefault(row.field_name, {"tp": 0, "fp": 0, "fn": 0, "correct": 0, "total": 0, "missing": 0})
        stats["total"] += 1
        reference = normalized(row.human_value)
        predicted = normalized(row.extracted_value)
        if reference == predicted:
            stats["tp"] += 1
            stats["correct"] += 1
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
    ranked_fields = [(name, item["f1"]) for name, item in fields.items() if item["f1"] is not None]
    highest = max(ranked_fields, key=lambda item: item[1])[0] if ranked_fields else None
    lowest = min(ranked_fields, key=lambda item: item[1])[0] if ranked_fields else None
    expert_reviews = db.query(ExpertReview).all()
    matching_metrics_available = bool(expert_reviews)
    return {
        "total_documents_evaluated": len({row.document_id for row in annotated}),
        "manually_annotated_documents": len({row.document_id for row in annotated}),
        "total_annotated_fields": len(annotated),
        "total_extraction_fields": len(rows),
        "pending_annotations": sum(row.verification_status.value == "pending" for row in rows),
        "overall_extraction_f1": round(overall_f1, 4) if overall_f1 is not None else None,
        "macro_precision": round(sum(item["precision"] for item in fields.values() if item["precision"] is not None) / max(1, sum(item["precision"] is not None for item in fields.values())), 4) if fields else None,
        "macro_recall": round(sum(item["recall"] for item in fields.values() if item["recall"] is not None) / max(1, sum(item["recall"] is not None for item in fields.values())), 4) if fields else None,
        "micro_precision": round(micro_precision, 4) if micro_precision is not None else None,
        "micro_recall": round(micro_recall, 4) if micro_recall is not None else None,
        "micro_f1": round(micro_f1, 4) if micro_f1 is not None else None,
        "highest_performing_field": highest,
        "lowest_performing_field": lowest,
        "field_metrics": fields,
        "top_five_hit_rate": None,
        "expert_relevance_rate": (
            round(sum(review.relevance == "Relevant" for review in expert_reviews) / len(expert_reviews), 4)
            if matching_metrics_available else None
        ),
        "expert_review_count": len(expert_reviews),
        "matching_evaluation_status": (
            "Expert-reviewed recommendations available"
            if matching_metrics_available else "No expert-labeled recommendations"
        ),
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
def export_annotations(format: str = "json", db: Session = Depends(get_db)):
    rows = db.query(ExtractionResult).all()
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
