from datetime import date

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Inches, Pt


document = Document()
section = document.sections[0]
section.top_margin = Inches(0.7)
section.bottom_margin = Inches(0.7)
section.left_margin = Inches(0.75)
section.right_margin = Inches(0.75)

styles = document.styles
styles["Normal"].font.name = "Aptos"
styles["Normal"].font.size = Pt(10)

title = document.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run("Taoyuan GrantMind Research Project")
run.bold = True
run.font.size = Pt(18)

subtitle = document.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
subtitle.add_run("Data Summary for Professor / Research Presentation").italic = True

date_paragraph = document.add_paragraph()
date_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
date_paragraph.add_run(f"Report date: {date.today().isoformat()}").italic = True


def add_heading(text):
    paragraph = document.add_heading(text, level=1)
    paragraph.runs[0].font.size = Pt(13)


def add_bullet(text):
    document.add_paragraph(text, style="List Bullet")


def add_table(headers, rows):
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = header
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(9)
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = str(value)
            for paragraph in cells[index].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(9)


add_heading("Copy-Ready Abstract")
abstract = document.add_paragraph(
    "The system contains five subsidy/grant records. Two records belong to the "
    "Taoyuan Economic Development Bureau, one belongs to the Taoyuan Youth Affairs "
    "Bureau, and two are unidentified research-demo entries. No Labor Affairs Bureau "
    "record is currently included. One research PDF was uploaded and processed, "
    "generating 30 extraction fields, but all 30 fields remain pending human verification."
)
abstract.add_run(
    " Therefore, the overall 15-field extraction F1, precision, recall, highest-accuracy "
    "field, and lowest-accuracy field are currently unavailable."
)
abstract.add_run(
    " The matching system recorded 30 matching runs and 9 simulated applicant profiles."
)
abstract.add_run(
    " It provides three simulated profile categories: AI biomedical startup, youth "
    "design team, and smart manufacturing SME."
)
abstract.add_run(
    " The average Top-5 matching query response time was 0.044 seconds."
)
abstract.add_run(
    " Because expert relevance annotations have not been completed, the Top-5 hit "
    "rate is also unavailable."
)

add_heading("1. Subsidy and Grant Data Warehouse")
add_table(
    ["Item", "Available value"],
    [
        ("Total subsidy/grant records", "5"),
        ("Economic Development Bureau records", "2"),
        ("Youth Affairs Bureau records", "1"),
        ("Labor Affairs Bureau records", "0"),
        ("Unidentified or demo grant records", "2"),
        ("Uploaded documents", "1"),
        ("Extracted documents", "1"),
        ("Extraction fields generated", "30"),
        ("Fields awaiting human verification", "30"),
        ("Human-annotated fields", "0"),
    ],
)

add_heading("Available Grant Records")
add_bullet(
    "[DEMO] Taoyuan AI Innovation Startup Grant — Economic Development Bureau"
)
add_bullet(
    "[DEMO] Youth Creative Design Team Support — Youth Affairs Bureau"
)
add_bullet(
    "[DEMO] Smart Manufacturing Transformation Grant — Economic Development Bureau"
)
add_bullet(
    "Two additional research-demo records are identified as [RESEARCH DEMO DOCUMENT "
    "- NOT AN OFFICIAL GOVERNMENT NOTICE]."
)
document.add_paragraph(
    "Important: demo sources use demo.local/not-an-official-source and must not be "
    "reported as official or approved government opportunities."
)

add_heading("2. Extraction and Manual Annotation Evaluation")
add_table(
    ["Metric", "Available value", "Status"],
    [
        ("Manually annotated documents", "0", "Not yet evaluated"),
        ("Human-annotated fields", "0", "Not yet evaluated"),
        ("Pending fields", "30", "Awaiting verification"),
        ("Overall 15-field F1", "Unavailable", "No human standard answers"),
        ("Macro precision", "Unavailable", "No human standard answers"),
        ("Macro recall", "Unavailable", "No human standard answers"),
        ("Micro precision", "Unavailable", "No human standard answers"),
        ("Micro recall", "Unavailable", "No human standard answers"),
        ("Micro F1", "Unavailable", "No human standard answers"),
        ("Highest-accuracy field", "Unavailable", "No annotated sample"),
        ("Lowest-accuracy field", "Unavailable", "No annotated sample"),
    ],
)

add_heading("The 15 Extraction Fields")
fields = [
    "program_name",
    "issuing_department",
    "eligible_applicant_type",
    "geographic_eligibility",
    "business_registration",
    "establishment_years",
    "capital_requirements",
    "employee_requirements",
    "industry_eligibility",
    "project_scope",
    "funding_amount",
    "matching_fund",
    "application_start",
    "application_deadline",
    "required_documents",
]
for field in fields:
    add_bullet(field)

add_heading("Required Evaluation Method")
document.add_paragraph(
    "The research team should manually annotate application notices as standard "
    "answers. For each field, precision, recall, accuracy, F1, and missing-field rate "
    "should be calculated, followed by an error analysis for mismatches, missing values, "
    "and incorrect extraction."
)
add_bullet("Verified and corrected annotations may be entered from the Human Verification page.")
add_bullet("The system can export field annotations in CSV or JSON format.")
add_bullet("Only verified or corrected values produce extraction evaluation metrics.")

add_heading("3. Simulated Applicant Profiles")
add_table(
    ["Profile type", "Industry", "Project description"],
    [
        ("AI Biomedical Startup", "AI and Healthcare Technology", "AI-based healthcare technology development"),
        ("Youth Design Team", "Design and Creative Industry", "Digital design and creative services"),
        ("Smart Manufacturing SME", "Smart Manufacturing", "Industrial automation and digital transformation"),
    ],
)
document.add_paragraph(
    "These are clearly labeled simulated research profiles and must not be presented "
    "as real enterprise applicants."
)
document.add_paragraph(
    "Matching runs recorded in the database: 30."
)

add_heading("4. Matching and Response-Time Data")
add_table(
    ["Metric", "Measured or available value"],
    [
        ("Profiles benchmarked", "3"),
        ("Average Top-5 query response time", "0.044 seconds"),
        ("Minimum measured response time", "0.031 seconds"),
        ("Maximum measured response time", "0.067 seconds"),
        ("Top-5 hit rate", "Unavailable"),
        ("Expert relevance reviews", "0"),
    ],
)
document.add_paragraph(
    "Top-5 hit rate cannot be calculated until experts provide complete relevance "
    "labels such as Relevant, Partially Relevant, or Not Relevant for the recommendation "
    "set."
)

add_heading("5. Honest Reporting Statements")
add_bullet(
    "Do not report 0% for F1 or hit rate. Zero indicates a false result; unavailable "
    "means evaluation data has not yet been collected."
)
add_bullet(
    "Do not describe the grant records as official government data unless source "
    "documents and issuing authorities have been verified."
)
add_bullet(
    "Do not describe matching scores as approval probabilities. They are research "
    "ranking signals."
)

add_heading("Suggested Professor Text")
text = document.add_paragraph()
text.add_run(
    "The project has a functional data warehouse, extraction pipeline, verification "
    "workflow, and recommendation engine. Its first 15-field extraction evaluation "
    "requires a manually annotated reference set. At present, 30 extraction fields "
    "are pending human verification, and no human annotation or expert relevance "
    "ground truth has been recorded. Therefore, F1 and Top-5 hit rate are reported as "
    "unavailable, not zero."
)

add_heading("Recommended Next Steps")
add_bullet("Annotate at least one complete official application notice.")
add_bullet("Annotate all 15 extraction fields with standard answers.")
add_bullet("Repeat the annotation process across representative documents.")
add_bullet("Add expert relevance labels for matching recommendations.")
add_bullet("Export the completed metrics and include screenshots of Figures 1–5.")

document.save(r"G:\Teep Project\Taoyuan GrantMind\Professor_Project_Data_Report.docx")

