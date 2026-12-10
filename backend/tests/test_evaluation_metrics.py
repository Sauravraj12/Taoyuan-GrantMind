import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import (
    ApplicantProfile,
    Document,
    DocumentStatus,
    EligibilityStatus,
    EvaluationRun,
    ExpertReview,
    ExtractionResult,
    GrantProgram,
    MatchingResult,
    VerificationStatus,
)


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
    assert metrics["overall_extraction_f1"] == 0.5
    assert metrics["micro_precision"] == 0.5
    assert metrics["micro_recall"] == 0.5
    assert metrics["micro_f1"] == 0.5
    assert metrics["highest_accuracy_field"] == "program_name"
    assert metrics["lowest_accuracy_field"] == "industry_eligibility"


def test_missing_annotations_are_ground_truth_for_absent_values(metrics_client):
    client, test_session = metrics_client
    db = test_session()
    document = Document(title="Research test", status=DocumentStatus.extracted)
    db.add(document)
    db.flush()
    db.add(
        ExtractionResult(
            document_id=document.id,
            field_name="application_deadline",
            extracted_value=None,
            human_value=None,
            verification_status=VerificationStatus.missing,
        )
    )
    db.commit()
    db.close()

    metrics = client.get("/api/evaluation/metrics").json()
    assert metrics["total_annotated_fields"] == 1
    assert metrics["field_metrics"]["application_deadline"]["accuracy"] == 1.0
    assert metrics["field_metrics"]["application_deadline"]["f1"] is None
    assert metrics["overall_extraction_f1"] is None


def test_top_five_hit_rate_requires_complete_run_labels(metrics_client):
    client, test_session = metrics_client
    db = test_session()
    profile = ApplicantProfile(
        organization_name="Research profile",
        applicant_type="Startup",
        industry="AI",
    )
    grant = GrantProgram(program_name="Research grant")
    db.add_all([profile, grant])
    db.flush()

    results = [
        MatchingResult(
            profile_id=profile.id,
            grant_id=grant.id,
            score=90 - index,
            eligibility_status=EligibilityStatus.potentially_eligible,
            reasons=[],
            issues=[],
        )
        for index in range(3)
    ]
    db.add_all(results)
    db.flush()
    complete_run = EvaluationRun(
        run_type="matching",
        metrics=[{"profile_id": profile.id, "matching_result_ids": [results[0].id, results[1].id]}],
    )
    incomplete_run = EvaluationRun(
        run_type="matching",
        metrics=[{"profile_id": profile.id, "matching_result_ids": [results[2].id]}],
    )
    db.add_all([complete_run, incomplete_run])
    db.add_all(
        [
            ExpertReview(matching_result_id=results[0].id, relevance="Partially Relevant"),
            ExpertReview(matching_result_id=results[1].id, relevance="Not Relevant"),
            ExpertReview(matching_result_id=results[2].id, relevance="Requires Review"),
        ]
    )
    db.commit()
    db.close()

    metrics = client.get("/api/evaluation/metrics").json()
    assert metrics["top_five_hit_rate"] == 1.0
    assert metrics["matching_runs_recorded"] == 2
    assert metrics["matching_runs_evaluated"] == 1
    assert metrics["matching_runs_pending"] == 1
    assert metrics["expert_review_count"] == 3


def test_recommendation_endpoint_records_batch_for_expert_evaluation(metrics_client):
    client, test_session = metrics_client
    db = test_session()
    profile = ApplicantProfile(
        organization_name="Research profile",
        applicant_type="Startup",
        business_location="Taoyuan",
        industry="AI",
    )
    grant = GrantProgram(
        program_name="Research grant",
        geographic_eligibility="Taoyuan",
        eligible_applicant_type=["Startup"],
    )
    db.add_all([profile, grant])
    db.commit()
    profile_id = profile.id
    db.close()

    response = client.post("/api/matching/recommend", json={"profile_id": profile_id})
    assert response.status_code == 200
    recommendations = response.json()
    assert len(recommendations) == 1

    review_response = client.post(
        "/api/evaluation/matching",
        json={
            "matching_result_id": recommendations[0]["result_id"],
            "relevance": "Not Relevant",
        },
    )
    assert review_response.status_code == 200
    metrics = client.get("/api/evaluation/metrics").json()
    summary = client.get("/api/dashboard/summary").json()
    assert metrics["top_five_hit_rate"] == 0.0
    assert metrics["matching_runs_evaluated"] == 1
    assert summary["matching_runs"] == 1
    assert summary["matching_results"] == 1
    assert summary["unattributed_matching_results"] == 0
