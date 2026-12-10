import re
from datetime import date

from app.models import ApplicantProfile, EligibilityStatus, GrantProgram


def _contains(text: str | None, terms: list[str]) -> bool:
    if not text:
        return False
    haystack = text.lower()
    return any(term.lower() in haystack for term in terms)


def rule_evaluate(profile: ApplicantProfile, grant: GrantProgram) -> tuple[EligibilityStatus, list[str], list[str]]:
    reasons: list[str] = []
    issues: list[str] = []

    geo = grant.geographic_eligibility
    if geo:
        location = f"{profile.business_location or ''} {profile.district or ''}".lower()
        if "taoyuan" in geo.lower() and "taoyuan" not in location:
            return EligibilityStatus.not_eligible, reasons, ["Applicant location is outside Taoyuan."]
        reasons.append("Business location is compatible with the stated geographic requirement.")
    else:
        issues.append("Geographic eligibility was not extracted or verified.")

    applicant_types = grant.eligible_applicant_type
    if applicant_types:
        normalized = {str(item).lower() for item in applicant_types}
        if profile.applicant_type.lower() not in normalized:
            if not any(alias in " ".join(normalized) for alias in [profile.applicant_type.lower()]):
                return EligibilityStatus.not_eligible, reasons, ["Applicant type is not in the listed eligible types."]
        else:
            reasons.append("Applicant type matches an explicit eligibility requirement.")
    else:
        issues.append("Applicant-type eligibility was not extracted or verified.")

    if grant.establishment_years:
        match = re.search(r"(\d+)\s*(?:year|年)", grant.establishment_years, re.IGNORECASE)
        if match and profile.establishment_date:
            age_years = (date.today() - profile.establishment_date).days // 365
            if age_years < int(match.group(1)):
                return EligibilityStatus.not_eligible, reasons, ["Company establishment age does not meet the minimum."]
            reasons.append("Company establishment age satisfies the stated requirement.")
        else:
            issues.append("Company establishment requirement needs manual review.")

    if grant.industry_eligibility:
        if _contains(grant.industry_eligibility, [profile.industry]):
            reasons.append("Industry is compatible with the grant scope.")
        else:
            issues.append("Industry compatibility needs manual review.")

    if grant.capital_requirements:
        issues.append("Capital requirement needs manual review against extracted source text.")
    if grant.employee_requirements:
        issues.append("Employee requirement needs manual review against extracted source text.")

    status = EligibilityStatus.potentially_eligible if issues else EligibilityStatus.eligible
    if issues and not reasons:
        status = EligibilityStatus.requires_manual_review
    return status, reasons, issues


def semantic_score(profile: ApplicantProfile, grant: GrantProgram) -> tuple[float, list[str]]:
    profile_text = " ".join(
        filter(None, [profile.industry, profile.business_description, profile.project_description])
    ).lower()
    grant_text = " ".join(
        filter(None, [grant.industry_eligibility, grant.project_scope, grant.program_name])
    ).lower()
    if not profile_text or not grant_text:
        return 0.0, ["Insufficient text for semantic comparison."]

    profile_tokens = set(re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", profile_text))
    grant_tokens = set(re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", grant_text))
    if not profile_tokens or not grant_tokens:
        return 0.0, ["Insufficient searchable terms."]
    overlap = len(profile_tokens & grant_tokens)
    coverage = overlap / max(1, len(grant_tokens))
    return round(min(1.0, coverage), 4), ["Semantic keyword overlap supplements rule-based eligibility."]


def recommend(profile: ApplicantProfile, grants: list[GrantProgram]) -> list[dict]:
    recommendations = []
    for grant in grants:
        eligibility, reasons, issues = rule_evaluate(profile, grant)
        semantic, semantic_reasons = semantic_score(profile, grant)
        reasons.extend(semantic_reasons)

        eligibility_component = {
            EligibilityStatus.eligible: 1.0,
            EligibilityStatus.potentially_eligible: 0.7,
            EligibilityStatus.requires_manual_review: 0.4,
            EligibilityStatus.not_eligible: 0.0,
        }[eligibility]
        score = 100 * (0.55 * eligibility_component + 0.30 * semantic + 0.15)
        if eligibility == EligibilityStatus.not_eligible:
            score = min(score, 39.0)

        recommendations.append(
            {
                "grant": grant,
                "score": round(score, 2),
                "eligibility_status": eligibility,
                "reasons": reasons,
                "issues": issues,
            }
        )
    return sorted(recommendations, key=lambda item: item["score"], reverse=True)[:5]
