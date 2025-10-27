import pandas as pd
import re
import ollama
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import os

def generate_comparative_aeo_report(file_paths, model="qwen3-vl:235b-cloud"):
    all_data = []
    
    for file_path in file_paths:
        uni_name = os.path.basename(file_path).split("_")[0].replace(".xlsx", "")
        xls = pd.ExcelFile(file_path)
        all_responses = []

        for sheet in xls.sheet_names:
            df = pd.read_excel(xls, sheet_name=sheet)
            for _, row in df.iterrows():
                prompt = row.get("Prompt", "")
                response = str(row.get("Response", ""))
                all_responses.append(f"University: {uni_name}\nPrompt: {prompt}\nResponse: {response}")
        
        all_data.extend(all_responses)
    
    combined_text = "\n\n".join(all_data)

    # Build the meta prompt
    meta_prompt = f"""
You are an expert in higher-education content design and international admissions communication. 
You are given datasets containing **webpage text content scraped from multiple universities' official websites**. 
Each dataset corresponds to how a university presents its **Terminology and Country-Specific Requirements for International Applicants**.

Your goal is to compare how different universities organize, describe, and communicate these requirements.

---

### Produce a structured, data-driven report with these sections:

## Executive Summary
- 3–5 concise takeaways summarizing how universities differ in presenting country-specific admission information.
- Highlight best practices and notable strengths across institutions.

## Section 1: Information Structure and Organization
- Compare how each university structures its country-specific content (e.g., by alphabetical list, table format, grouped by region, single page vs. multiple pages).
- Note clarity, ease of navigation, and presence of definitions or explanations.

## Section 2: Terminology Usage and Clarity
- Identify key admission-related terms used (e.g., “transcripts,” “degree equivalency,” “certified translation,” “grading scale”).
- Compare how consistently and clearly these terms are defined or explained across universities.

## Section 3: Country Coverage and Detail Level
- Identify which countries are explicitly mentioned by each university.
- Highlight differences in how detailed the requirements are (e.g., some list credential equivalents; others provide only summaries or general instructions).

## Section 4: Tone, Accessibility, and Readability
- Compare writing tone (formal, student-friendly, policy-oriented).
- Note readability, helpfulness, and whether the content feels approachable for international students.

## Section 5: Comparative Gaps and Strengths
- Highlight which universities provide the most comprehensive or transparent country-specific information.
- Note missing or ambiguous areas that could confuse applicants.
- Show unique features or layout ideas one university uses effectively.

## Section 6: Recommendations for Binghamton University
- Based on the observed data, provide **7–10 concrete recommendations**
  for how Binghamton University can design or enhance its own “Country-Specific Requirements” webpage.
- Focus on structure, terminology, tone, and clarity — not general admissions strategy.
- Example recommendations:
  - “Organize country listings alphabetically with an expandable table.”
  - “Include a glossary defining terms like 'official transcript' and 'degree equivalency.'”
  - “Add guidance notes for translation and certification requirements.”
  - “Provide links to sample credential comparisons.”

---

**Important Guidelines**
- Use only the text data provided — do not invent or rely on outside knowledge.
- Write with an executive and analytical tone.
- Avoid references to funding, research, or CPT/OPT — focus solely on **terminology and international credential presentation**.

Here is the scraped content to analyze:
{combined_text}
"""



    # Get model response
    response = ollama.chat(model=model, messages=[{"role": "user", "content": meta_prompt}])
    report_text = response['message']['content'] if 'message' in response else str(response)

    # Clean markdown and HTML
    cleaned_text = re.sub(r"<br\s*/?>", "\n", report_text)
    cleaned_text = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned_text)
    cleaned_text = re.sub(r"^#+\s*", "", cleaned_text, flags=re.MULTILINE)
    cleaned_text = re.sub(r"^>\s*", "", cleaned_text, flags=re.MULTILINE)
    cleaned_text = re.sub(r"---+", "", cleaned_text)
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text)

    # Create PDF
    output_file = "University_Comparative_Report.pdf"
    doc = SimpleDocTemplate(output_file, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    for line in cleaned_text.split("\n"):
        if line.strip():
            story.append(Paragraph(line.strip(), styles["Normal"]))
            story.append(Spacer(1, 10))

    doc.build(story)
    print(f"✅ Comparative PDF report saved to: {output_file}")


generate_comparative_aeo_report([
    "psu_country_requirements.xlsx",
    "uga_country_requirements.xlsx",
    "adelphi_country_requirements.xlsx",
    "arizona_country_requirements.xlsx",
    "gatech_country_requirements.xlsx",
    "oregon_state_country_requirements.xlsx"
])
