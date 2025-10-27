import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import re
import ollama
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# -----------------------
# Visualization Function
# -----------------------
def generate_aeo_charts(df_dict):
    universities = [
        "Binghamton", "Buffalo", "Stony Brook", "Columbia", "NYU", "Cornell",
        "Syracuse", "RIT", "SUNY", "CUNY", "RPI", "University at Albany"
    ]

    all_data = []
    for sheet, df in df_dict.items():
        for _, row in df.iterrows():
            response = str(row.get("Response", ""))
            prompt = row.get("Prompt", "")
            for uni in universities:
                count = len(re.findall(rf"\b{re.escape(uni)}\b", response, re.IGNORECASE))
                all_data.append({"Model": sheet, "Prompt": prompt, "University": uni, "Mentions": count})

    df_all = pd.DataFrame(all_data)

    # --- Chart 1: Total Mentions per University ---
    mentions_sum = df_all.groupby("University")["Mentions"].sum().sort_values(ascending=False)
    fig1, ax1 = plt.subplots(figsize=(10, 6))
    mentions_sum.plot(kind="bar", ax=ax1)
    ax1.set_title("Total Mentions per University (All Models)")
    ax1.set_ylabel("Number of Mentions")
    ax1.set_xlabel("University")
    ax1.tick_params(axis="x", rotation=45)
    st.pyplot(fig1)

    # --- Chart 2: Mentions per University by Model ---
    pivot_model_uni = df_all.pivot_table(index="Model", columns="University", values="Mentions", aggfunc="sum")
    fig2, ax2 = plt.subplots(figsize=(12, 6))
    pivot_model_uni.plot(kind="bar", stacked=True, ax=ax2)
    ax2.set_title("Mentions per University by Model (Stacked)")
    ax2.set_ylabel("Mentions")
    ax2.tick_params(axis="x", rotation=45)
    ax2.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    st.pyplot(fig2)

    # --- Chart 3: Heatmap ---
    pivot_prompt_uni = df_all.groupby(["Prompt", "University"])["Mentions"].sum().unstack().fillna(0)
    fig3, ax3 = plt.subplots(figsize=(12, 10))
    sns.heatmap(pivot_prompt_uni, cmap="YlGnBu", linewidths=0.5, ax=ax3)
    ax3.set_title("Heatmap: Prompts vs University Mentions")
    st.pyplot(fig3)

    # --- Chart 4: Binghamton Mentions ---
    bing_df = df_all[df_all["University"] == "Binghamton"]
    bing_coverage = bing_df.groupby("Prompt")["Mentions"].sum()
    fig4, ax4 = plt.subplots(figsize=(12, 6))
    bing_coverage.plot(kind="bar", ax=ax4)
    ax4.set_title("Binghamton Mentions by Prompt")
    ax4.set_ylabel("Mentions")
    ax4.tick_params(axis="x", rotation=90)
    st.pyplot(fig4)

    return df_all


# -----------------------
# PDF Report Generation
# -----------------------
def generate_aeo_report_pdf(df_dict, model):
    universities = [
        "Binghamton", "Buffalo", "Stony Brook", "Columbia", "NYU", "Cornell",
        "Syracuse", "RIT", "SUNY", "CUNY", "RPI", "University at Albany"
    ]

    all_responses = []
    for sheet, df in df_dict.items():
        for _, row in df.iterrows():
            prompt = row.get("Prompt", "")
            response = str(row.get("Response", ""))
            all_responses.append(f"Prompt: {prompt}\nResponse: {response}")

    combined_text = "\n\n".join(all_responses)
    meta_prompt = f"""
You are an expert AEO (AI Engine Optimization) and graduate program analyst.
You are given a dataset containing AI model responses to prompts about graduate programs.

Your job is to analyze ONLY the dataset provided. 
Do not rely on your own knowledge, and do not invent information that is not explicitly mentioned.

Your task is to create a structured, data-driven report covering the following sections:
1. University Mention Frequency
2. Top Programs Offering Flexible Work Arrangements
3. Binghamton University Coverage
4. Competitor Gap Analysis
5. Actionable Recommendations for Binghamton University

Provide an executive summary and make all insights strictly data-driven.

Here is the dataset:
{combined_text}
"""
    # Query Ollama model
    with st.spinner(f"Generating report using model `{model}`..."):
        response = ollama.chat(model=model, messages=[{"role": "user", "content": meta_prompt}])
        report_text = response.get("message", {}).get("content", str(response))

    cleaned_text = report_text.replace("<br>", "\n").replace("<br/>", "\n")

    # Create PDF in memory
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    for line in cleaned_text.split("\n"):
        if line.strip():
            story.append(Paragraph(line.strip(), styles["Normal"]))
            story.append(Spacer(1, 10))
    doc.build(story)
    buffer.seek(0)
    return buffer


# -----------------------
# Streamlit App Layout
# -----------------------
st.set_page_config(page_title="AEO Visibility Analyzer", layout="wide")
st.title("📊 AI Visibility and AEO Report Generator")

uploaded_file = st.file_uploader("Upload Excel File (AI Visibility Results)", type=["xlsx"])
model_name = st.text_input("Enter Ollama Model Name", value="gpt-oss:120b-cloud")

if uploaded_file:
    # Load all sheets
    xls = pd.ExcelFile(uploaded_file)
    df_dict = {sheet: pd.read_excel(xls, sheet_name=sheet) for sheet in xls.sheet_names}

    st.subheader("🔍 Data Overview")
    st.write("Sheets detected:", list(df_dict.keys()))
    st.dataframe(df_dict[list(df_dict.keys())[0]].head())

    st.subheader("📈 Visualizations")
    df_all = generate_aeo_charts(df_dict)

    st.subheader("🧾 Generate PDF Report")
    if st.button("Generate LLM Report"):
        pdf_buffer = generate_aeo_report_pdf(df_dict, model_name)
        st.success("Report generated successfully!")
        st.download_button(
            label="📥 Download PDF Report",
            data=pdf_buffer,
            file_name="AEO_Report.pdf",
            mime="application/pdf"
        )

else:
    st.info("Please upload an Excel file to get started.")
