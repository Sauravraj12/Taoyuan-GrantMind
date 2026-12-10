import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Document, DocumentStatus, ExtractionResult, VerificationStatus


@pytest.fixture
def metrics_client():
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
    with TestClient(app) as client:
        yield client, test_session
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_unannotated_records_do_not_produce_zero_f1(metrics_client):
    client, test_session = metrics_client
    db = test_session()
    document = Document(title="Research test", status=DocumentStatus.extracted)
    db.add(document)
    db.flush()
    db.add(
        ExtractionResult(
            document_id=document.id,
            field_name="program_name",
            extracted_value="Example",
            verification_status=VerificationStatus.pending,
        )
    )
    db.commit()
    db.close()

    response = client.get("/api/evaluation/metrics")
    assert response.status_code == 200
    metrics = response.json()
    assert metrics["overall_extraction_f1"] is None
    assert metrics["micro_f1"] is None
    assert metrics["pending_annotations"] == 1
    assert metrics["field_metrics"] == {}


def test_annotated_exact_and_mismatched_values_have_real_metrics(metrics_client):
    client, test_session = metrics_client
    db = test_session()
    document = Document(title="Research test", status=DocumentStatus.extracted)
    db.add(document)
    db.flush()
    db.add_all(
        [
            ExtractionResult(
                document_id=document.id,
                field_name="program_name",
                extracted_value="Example Program",
                human_value="Example Program",
                verification_status=VerificationStatus.verified,
            ),
            ExtractionResult(
                document_id=document.id,
                field_name="industry_eligibility",
                extracted_value="Healthcare",
                human_value="Manufacturing",
                verification_status=VerificationStatus.corrected,
            ),
        ]
    )
    db.commit()
    db.close()

    response = client.get("/api/evaluation/metrics")
    assert response.status_code == 200
    metrics = response.json()
    assert metrics["total_annotated_fields"] == 2
    assert metrics["manually_annotated_documents"] == 1
    assert metrics["field_metrics"]["program_name"]["f1"] == 1.0
    assert metrics["field_metrics"]["industry_eligibility"]["f1"] == 0.0
    assert metrics["micro_precision"] == 0.5
    assert metrics["micro_recall"] == 0.5
    assert metrics["micro_f1"] == 0.5
