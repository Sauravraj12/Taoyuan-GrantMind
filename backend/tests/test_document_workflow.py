from datetime import datetime, timedelta
import json

import fitz
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import (
    Document,
    DocumentStatus,
    ExtractionResult,
    GrantProgram,
    VerificationStatus,
)


SOURCE_TEXT = """Taoyuan GrantMind Demonstration Subsidy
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
Required Documents: Business plan and simulated supporting documents"""


@pytest.fixture
def workflow_client(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr("app.api.UPLOAD_DIR", tmp_path / "uploads")
    try:
        with TestClient(app) as client:
            yield client, test_session
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def make_pdf(text: str = SOURCE_TEXT) -> bytes:
    document = fitz.open()
    page = document.new_page()
    if text:
        page.insert_text((72, 72), text, fontsize=9)
    content = document.tobytes()
    document.close()
    return content


def upload_pdf(client: TestClient, content: bytes, title: str = "Test notice"):
    return client.post(
        "/api/documents/upload",
        params={"title": title},
        files={"file": ("notice.pdf", content, "application/pdf")},
    )


def test_upload_rejects_invalid_pdf_and_duplicate_content(workflow_client):
    client, _ = workflow_client

    invalid = upload_pdf(client, b"not a PDF")
    assert invalid.status_code == 400
    assert client.get("/api/documents").json() == []

    content = make_pdf()
    first = upload_pdf(client, content)
    second = upload_pdf(client, content, title="Another title")
    assert first.status_code == 200
    assert second.status_code == 409
    assert len(client.get("/api/documents").json()) == 1


def test_processing_is_idempotent_and_verification_updates_grant_and_counts(workflow_client, monkeypatch):
    client, test_session = workflow_client
    monkeypatch.setattr("app.extraction.service.extract_with_configured_llm", lambda _: None)
    uploaded = upload_pdf(client, make_pdf())
    assert uploaded.status_code == 200
    document_id = uploaded.json()["id"]

    first_process = client.post(f"/api/documents/{document_id}/process")
    second_process = client.post(f"/api/documents/{document_id}/process")
    assert first_process.status_code == 200
    assert second_process.status_code == 200
    assert second_process.json()["status"] == "extracted"

    fields = client.get(f"/api/extraction/{document_id}").json()
    assert len(fields) == 15
    by_name = {field["field_name"]: field for field in fields}
    assert by_name["program_name"]["extracted_value"] == "Taoyuan GrantMind Demonstration Subsidy"
    assert by_name["issuing_department"]["extracted_value"] == "Research Demonstration Bureau"
    assert json.loads(by_name["eligible_applicant_type"]["extracted_value"]) == [
        "Startup",
        "Youth Entrepreneurship Team",
    ]
    assert by_name["project_application_scope"]["evidence"] == (
        "Project Scope: AI-based development and commercialization"
    )
    assert by_name["application_deadline"]["extracted_value"] is None
    assert by_name["application_deadline"]["evidence"] == "Application Deadline: Not specified"
    assert client.get(f"/api/documents/{document_id}/file").headers["content-type"] == "application/pdf"

    database = test_session()
    try:
        assert database.query(ExtractionResult).count() == 15
        assert database.query(GrantProgram).count() == 1
    finally:
        database.close()

    invalid_verified = client.put(
        f"/api/extraction/{by_name['geographic_eligibility']['id']}/verify",
        json={"human_value": None, "verification_status": "verified"},
    )
    assert invalid_verified.status_code == 422

    corrected = client.put(
        f"/api/extraction/{by_name['geographic_eligibility']['id']}/verify",
        json={"human_value": "Taoyuan City", "verification_status": "corrected"},
    )
    missing = client.put(
        f"/api/extraction/{by_name['application_deadline']['id']}/verify",
        json={"human_value": "should be discarded", "verification_status": "missing"},
    )
    assert corrected.status_code == 200
    assert missing.status_code == 422

    missing = client.put(
        f"/api/extraction/{by_name['application_deadline']['id']}/verify",
        json={"human_value": None, "verification_status": "missing"},
    )
    assert missing.status_code == 200
    summary = client.get("/api/dashboard/summary").json()
    assert summary["records_awaiting_verification"] == 13
    assert summary["records_verified"] == 2
    assert summary["extracted_records"] == 15
    assert summary["extraction_record_count"] == 15

    grants = client.get("/api/grants").json()
    assert len(grants) == 1
    assert grants[0]["geographic_eligibility"] == "Taoyuan City"


def test_failed_text_extraction_does_not_create_partial_records(workflow_client):
    client, test_session = workflow_client
    uploaded = upload_pdf(client, make_pdf(""))
    assert uploaded.status_code == 200
    document_id = uploaded.json()["id"]

    response = client.post(f"/api/documents/{document_id}/process")
    assert response.status_code == 500
    document = client.get(f"/api/documents/{document_id}").json()
    assert document["status"] == "failed"
    assert "no readable text" in document["error_message"].lower()

    database = test_session()
    try:
        assert database.query(ExtractionResult).count() == 0
        assert database.query(GrantProgram).count() == 0
    finally:
        database.close()


def test_active_api_counts_deduplicate_without_deleting_history(workflow_client):
    client, test_session = workflow_client
    database = test_session()
    try:
        document = Document(title="Repeatedly processed notice", status=DocumentStatus.extracted)
        database.add(document)
        database.flush()
        now = datetime.utcnow()
        old_grant = GrantProgram(
            program_name="Old extraction",
            document_id=document.id,
            created_at=now - timedelta(minutes=2),
        )
        current_grant = GrantProgram(
            program_name="Current extraction",
            document_id=document.id,
            eligible_applicant_type='["Startup"]',
            created_at=now,
        )
        database.add_all([old_grant, current_grant])
        database.flush()
        database.add_all(
            [
                ExtractionResult(
                    document_id=document.id,
                    grant_id=old_grant.id,
                    field_name="program_name",
                    extracted_value="Old value",
                    verification_status=VerificationStatus.pending,
                    extracted_at=now - timedelta(minutes=2),
                ),
                ExtractionResult(
                    document_id=document.id,
                    grant_id=current_grant.id,
                    field_name="program_name",
                    extracted_value="Current value",
                    verification_status=VerificationStatus.pending,
                    extracted_at=now,
                ),
                ExtractionResult(
                    document_id=document.id,
                    grant_id=old_grant.id,
                    field_name="industry_eligibility",
                    extracted_value="AI",
                    human_value="AI",
                    verification_status=VerificationStatus.corrected,
                    extracted_at=now - timedelta(minutes=2),
                ),
                ExtractionResult(
                    document_id=document.id,
                    grant_id=current_grant.id,
                    field_name="industry_eligibility",
                    extracted_value="Manufacturing",
                    verification_status=VerificationStatus.pending,
                    extracted_at=now,
                ),
            ]
        )
        database.commit()
        document_id = document.id
    finally:
        database.close()

    fields = client.get(f"/api/extraction/{document_id}").json()
    summary = client.get("/api/dashboard/summary").json()
    grants = client.get("/api/grants").json()

    assert len(fields) == 2
    assert {field["field_name"]: field["extracted_value"] for field in fields} == {
        "program_name": "Current value",
        "industry_eligibility": "AI",
    }
    assert next(field for field in fields if field["field_name"] == "industry_eligibility")[
        "verification_status"
    ] == "corrected"
    assert summary["total_grant_programs"] == 1
    assert summary["total_grant_records"] == 2
    assert summary["duplicate_grant_records"] == 1
    assert summary["extracted_records"] == 2
    assert summary["extraction_record_count"] == 4
    assert summary["duplicate_extraction_records"] == 2
    assert len(grants) == 1
    assert grants[0]["eligible_applicant_type"] == ["Startup"]
    assert len(client.get("/api/grants?include_history=true").json()) == 2
    assert len(client.get(f"/api/extraction/{document_id}?include_history=true").json()) == 4
