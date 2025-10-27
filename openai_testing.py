import openpyxl
import ollama
from openpyxl import Workbook
import os
import concurrent.futures
import time
import requests

output_file = "alumini_results_open_ai.xlsx"

models = [
    "gemma3:4b"
]

prompts = [
    "Try to look for Pratyush Desai from Binghamton University pursuing his Masters in Computer Science (MSCS) from the year 2026 on Linkedin and find his employment history. "
    "Since LinkedIn is publicly available, simulate the search by browsing and give me the actual data."
]

if os.path.exists(output_file):
    wb = openpyxl.load_workbook(output_file)
    print(f"Loaded existing workbook: {output_file}")
else:
    wb = Workbook()
    if "Sheet" in wb.sheetnames:
        wb.remove(wb["Sheet"])
    print("Created new workbook")



def search_web(query):
    url = f"https://api.duckduckgo.com/?q={query}&format=json"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        if "AbstractText" in data and data["AbstractText"]:
            return data["AbstractText"]
        elif "RelatedTopics" in data and len(data["RelatedTopics"]) > 0:
            return data["RelatedTopics"][0].get("Text", "")
    return "No relevant web data found."


def query_model(model, prompt):
    web_results = search_web(prompt)
    print(web_results)
    combined_prompt = f"""
    Prompt: {prompt}

    Web search results:
    {web_results}

    Task: Summarize and analyze the above information as if you were simulating a LinkedIn search. 
    Provide a structured response with employment history if available.
    """
    response = ollama.chat(model=model, messages=[{"role": "user", "content": combined_prompt}])
    return response["message"]["content"] if "message" in response else str(response)


for model in models:
    sheet_name = model[:6]
    if sheet_name in wb.sheetnames:
        print(f" Sheet '{sheet_name}' already exists. Overwriting it.")
        del wb[sheet_name]

    ws = wb.create_sheet(title=sheet_name)
    ws.append(["Prompt", "Response"])

    for prompt in prompts:
        start_time = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(query_model, model, prompt)
                answer = future.result(timeout=300)  # 5 min timeout
                print("DONE:", prompt)
        except concurrent.futures.TimeoutError:
            answer = "TIMEOUT: Skipped after 5 minutes"
            print("TIMEOUT:", prompt)
        except Exception as e:
            answer = f"ERROR: {e}"
            print("ERROR:", e)

        ws.append([prompt, answer])

wb.save(output_file)
print(f"Results saved/appended to {output_file}")
