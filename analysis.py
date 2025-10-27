import pandas as pd
import re
import ollama
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet


def generate_aeo_report_pdf(file_path, model):
    universities = [
        "Binghamton", "Buffalo", "Stony Brook", "Columbia", "NYU", "Cornell",
        "Syracuse", "RIT", "SUNY", "CUNY", "RPI", "University at Albany"
    ]

    # Load Excel file
    xls = pd.ExcelFile(file_path)
    all_responses = []

    # Combine all prompts and responses into one string
    for sheet in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet)
        for _, row in df.iterrows():
            prompt = row["Prompt"]
            response = str(row["Response"])
            all_responses.append(f"Prompt: {prompt}\nResponse: {response}")

    combined_text = "\n\n".join(all_responses)

    # Build the meta prompt for LLM
    meta_prompt = f"""
You are an expert AEO (AI Engine Optimization) and graduate program analyst. 
You are given a dataset containing AI model responses to prompts about graduate programs.

Your job is to analyze ONLY the dataset provided. 
Do not rely on your own knowledge, and do not invent information that is not explicitly mentioned.

Your task is to create a structured, data-driven report covering the following sections:

1. University Mention Frequency
   - Identify which universities appear most often in the dataset.
   - Rank them by number of mentions related to flexibility (remote work, part-time options, flexible hours, reduced course loads, CPT/OPT, assistantships, etc.).
   - Include a short summary table.

2. Top Programs Offering Flexible Work Arrangements
   - From the dataset, extract which programs or departments are explicitly described as flexible.
   - Describe the type of flexibility mentioned (remote work, course load, research assistantships, etc.).

3. Binghamton University Coverage
   - Identify how often Binghamton University is mentioned.
   - Specify which prompts included Binghamton and what was said about flexibility.
   - Highlight where Binghamton was missing but competitors were present.

4. Competitor Gap Analysis
   - Identify competitors (universities that are repeatedly mentioned where Binghamton is not).
   - List what they are doing well according to the dataset (e.g., emphasizing scholarships, job placement, research opportunities, flexibility policies).

5. Actionable Recommendations for Binghamton University
   - Provide 5-7 specific, data-driven recommendations to improve Binghamton's appearance in AI-generated answers.
   - Recommendations should be tied to actual gaps or opportunities observed in the dataset (e.g., "Create dedicated page about flexible course loads for graduate students" or "Highlight RA/TA options prominently on program pages").

Format the final output as a professional executive report with:
- A short executive summary at the top (3-5 bullet points summarizing main findings).
- Clearly marked sections with headings and bullet points for readability.
- No generic advice — keep everything grounded in the data you were given.

Here is the dataset of prompts and responses to analyze:
{combined_text}
"""

    # Get model response
    response = ollama.chat(model=model, messages=[{"role": "user", "content": meta_prompt}])
    report_text = response['message']['content'] if 'message' in response else str(response)

    # Clean markdown and HTML
    cleaned_text = report_text.replace("<br>", "\n").replace("<br/>", "\n")

    # Remove markdown formatting (bold, headers, blockquotes)
    cleaned_text = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned_text)  # remove **bold**
    cleaned_text = re.sub(r"^#+\s*", "", cleaned_text, flags=re.MULTILINE)  # remove ###
    cleaned_text = re.sub(r"^>\s*", "", cleaned_text, flags=re.MULTILINE)  # remove >
    cleaned_text = re.sub(r"---+", "", cleaned_text)  # remove horizontal rules
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text)  # collapse excessive newlines

    # Create PDF
    output_file = file_path.replace(".xlsx", "_LLM_Report_Clean.pdf")
    doc = SimpleDocTemplate(output_file, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    for line in cleaned_text.split("\n"):
        if line.strip():
            story.append(Paragraph(line.strip(), styles["Normal"]))
            story.append(Spacer(1, 10))

    doc.build(story)
    print(f"✅ PDF report saved to: {output_file}")


# Example usage
generate_aeo_report_pdf("ollama_ai_visibility_results.xlsx", model="qwen3-vl:235b-cloud")
