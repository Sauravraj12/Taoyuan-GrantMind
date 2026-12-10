import fitz


def main():
    path = "data/sample_documents/grantmind_demo_document.pdf"
    document = fitz.open()
    page = document.new_page(width=595, height=842)
    text = [
        "[RESEARCH DEMO DOCUMENT - NOT AN OFFICIAL GOVERNMENT NOTICE]",
        "Taoyuan GrantMind Demonstration Subsidy",
        "Issuing Department: Research Demonstration Bureau",
        "Eligible Applicant Type: Startup or Youth Entrepreneurship Team",
        "Geographic Eligibility: Taoyuan",
        "Business Registration: A registered business or qualifying team",
        "Company Establishment: This demo has no verified age requirement",
        "Industry Eligibility: AI, healthcare technology, digital innovation",
        "Project Scope: AI-based development and commercialization",
        "Funding Amount: Demo allocation only",
        "Application Start Date: Not specified",
        "Application Deadline: Not specified",
        "Required Documents: Business plan and simulated supporting documents",
        "",
        "This document is fabricated solely for software demonstration.",
        "It must not be presented as an official subsidy or funding notice.",
    ]
    page.insert_text((50, 60), "\n".join(text), fontsize=11)
    document.save(path)
    document.close()
    print(path)


if __name__ == "__main__":
    import os
    os.makedirs("data/sample_documents", exist_ok=True)
    main()
