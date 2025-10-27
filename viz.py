import pandas as pd
import matplotlib.pyplot as plt
import re
import seaborn as sns

def generate_aeo_charts(file_path):
    universities = [
        "Binghamton", "Buffalo", "Stony Brook", "Columbia", "NYU", "Cornell",
        "Syracuse", "RIT", "SUNY", "CUNY", "RPI", "University at Albany"
    ]

    xls = pd.ExcelFile(file_path)
    all_data = []

    for sheet in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet)
        for _, row in df.iterrows():
            response = str(row["Response"])
            prompt = row["Prompt"]
            for uni in universities:
                count = len(re.findall(rf"\b{re.escape(uni)}\b", response, re.IGNORECASE))
                all_data.append({"Model": sheet, "Prompt": prompt, "University": uni, "Mentions": count})

    df_all = pd.DataFrame(all_data)

    mentions_sum = df_all.groupby("University")["Mentions"].sum().sort_values(ascending=False)
    plt.figure(figsize=(10, 6))
    mentions_sum.plot(kind="bar")
    plt.title("Total Mentions per University (All Models)")
    plt.ylabel("Number of Mentions")
    plt.xlabel("University")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

    pivot_model_uni = df_all.pivot_table(index="Model", columns="University", values="Mentions", aggfunc="sum")
    pivot_model_uni.plot(kind="bar", stacked=True, figsize=(12, 6))
    plt.title("Mentions per University by Model (Stacked)")
    plt.ylabel("Mentions")
    plt.xticks(rotation=45)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.show()

    pivot_prompt_uni = df_all.groupby(["Prompt", "University"])["Mentions"].sum().unstack().fillna(0)
    plt.figure(figsize=(12, 10))
    sns.heatmap(pivot_prompt_uni, cmap="YlGnBu", linewidths=0.5)
    plt.title("Heatmap: Prompts vs University Mentions")
    plt.xlabel("University")
    plt.ylabel("Prompt")
    plt.tight_layout()
    plt.show()

    bing_df = df_all[df_all["University"] == "Binghamton"]
    bing_coverage = bing_df.groupby("Prompt")["Mentions"].sum()
    plt.figure(figsize=(12, 6))
    bing_coverage.plot(kind="bar")
    plt.title("Binghamton Mentions by Prompt")
    plt.ylabel("Mentions")
    plt.xticks(rotation=90)
    plt.tight_layout()
    plt.show()

generate_aeo_charts("ollama_ai_visibility_results.xlsx")
