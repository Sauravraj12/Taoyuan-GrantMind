import json
import os
import sys

import httpx


BACKEND = os.getenv("GRANTMIND_BACKEND_URL", "http://127.0.0.1:8000")


def post(path: str, payload: dict):
    response = httpx.post(f"{BACKEND}{path}", json=payload, timeout=30)
    response.raise_for_status()
    return response.json()


def main():
    grants = [
        {
            "program_name": "[DEMO] Taoyuan AI Innovation Startup Grant",
            "issuing_department": "Taoyuan Economic Development Bureau",
            "source_url": "https://demo.local/not-an-official-source",
            "eligible_applicant_type": ["Startup", "SME"],
            "geographic_eligibility": "Taoyuan",
            "industry_eligibility": "AI, healthcare technology, digital innovation",
            "project_scope": "AI-based healthcare technology development and commercialization",
            "funding_amount": "Demo allocation only",
            "application_deadline": "Demo period",
            "required_documents": "Research demo: business plan and simulated budget",
        },
        {
            "program_name": "[DEMO] Youth Creative Design Team Support",
            "issuing_department": "Taoyuan Youth Affairs Bureau",
            "source_url": "https://demo.local/not-an-official-source",
            "eligible_applicant_type": ["Youth Entrepreneurship Team"],
            "geographic_eligibility": "Taoyuan",
            "industry_eligibility": "Design and creative industry",
            "project_scope": "Digital design, creative services, branding",
            "funding_amount": "Demo allocation only",
            "application_deadline": "Demo period",
            "required_documents": "Research demo: team profile and project proposal",
        },
        {
            "program_name": "[DEMO] Smart Manufacturing Transformation Grant",
            "issuing_department": "Taoyuan Economic Development Bureau",
            "source_url": "https://demo.local/not-an-official-source",
            "eligible_applicant_type": ["Small and Medium Enterprise"],
            "geographic_eligibility": "Taoyuan",
            "industry_eligibility": "Smart manufacturing, industrial automation",
            "project_scope": "Industrial automation and digital transformation",
            "funding_amount": "Demo allocation only",
            "application_deadline": "Demo period",
            "required_documents": "Research demo: registration record and project plan",
        },
    ]
    for grant in grants:
        post("/api/grants", grant)

    profiles = [
        {
            "organization_name": "Simulated AI Biomedical Startup",
            "applicant_type": "Startup",
            "business_location": "Taoyuan",
            "district": "Taoyuan District",
            "industry": "AI and Healthcare Technology",
            "business_description": "AI healthcare software startup",
            "project_description": "AI-based healthcare technology development",
            "is_simulated": True,
        },
        {
            "organization_name": "Simulated Youth Design Team",
            "applicant_type": "Youth Entrepreneurship Team",
            "business_location": "Taoyuan",
            "district": "Zhongli District",
            "industry": "Design and Creative Industry",
            "business_description": "Digital design team",
            "project_description": "Digital design and creative services",
            "is_simulated": True,
        },
        {
            "organization_name": "Simulated Smart Manufacturing SME",
            "applicant_type": "Small and Medium Enterprise",
            "business_location": "Taoyuan",
            "district": "Guishan District",
            "industry": "Smart Manufacturing",
            "business_description": "Industrial equipment manufacturer",
            "project_description": "Industrial automation and digital transformation",
            "is_simulated": True,
        },
    ]
    created = [post("/api/profiles", profile) for profile in profiles]
    print(json.dumps({"demo_grants_seeded": len(grants), "simulated_profiles_seeded": len(created)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
