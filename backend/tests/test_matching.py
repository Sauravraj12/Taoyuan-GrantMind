from datetime import date

from app.matching.engine import recommend, rule_evaluate
from app.models import ApplicantProfile, EligibilityStatus, GrantProgram


def test_taoyuan_location_can_be_not_eligible():
    profile = ApplicantProfile(
        organization_name="Test",
        applicant_type="Startup",
        business_location="Taipei",
        industry="AI",
    )
    grant = GrantProgram(program_name="Taoyuan Grant", geographic_eligibility="Taoyuan")
    status, _, issues = rule_evaluate(profile, grant)
    assert status == EligibilityStatus.not_eligible
    assert issues


def test_missing_requirements_are_uncertain_not_satisfied():
    profile = ApplicantProfile(
        organization_name="Test",
        applicant_type="Startup",
        business_location="Taoyuan",
        industry="AI",
    )
    grant = GrantProgram(program_name="Unknown Grant")
    status, _, issues = rule_evaluate(profile, grant)
    assert status in {
        EligibilityStatus.requires_manual_review,
        EligibilityStatus.potentially_eligible,
    }
    assert issues


def test_common_applicant_type_aliases_match_explicit_requirements():
    profile = ApplicantProfile(
        organization_name="Test SME",
        applicant_type="SME",
        business_location="Taoyuan City",
        industry="Manufacturing",
    )
    grant = GrantProgram(
        program_name="Taoyuan SME grant",
        geographic_eligibility="Taoyuan",
        eligible_applicant_type=["Small and Medium Enterprises"],
    )

    status, reasons, issues = rule_evaluate(profile, grant)

    assert status == EligibilityStatus.eligible
    assert any("Applicant type matches" in reason for reason in reasons)
    assert not issues


def test_matching_returns_top_five_at_most():
    profile = ApplicantProfile(
        organization_name="Test",
        applicant_type="Startup",
        business_location="Taoyuan",
        industry="Smart Manufacturing",
    )
    grants = [GrantProgram(program_name=f"Grant {index}") for index in range(8)]
    results = recommend(profile, grants)
    assert len(results) == 5
