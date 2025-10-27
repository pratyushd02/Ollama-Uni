import ollama
import openpyxl
from openpyxl import Workbook
import os
import concurrent.futures
import time

output_file = "alumini_results.xlsx"

models = [
    "gemma3:4b",
    "sam860/lucy:1.7b",
    "gpt-oss:120b-cloud",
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

def query_model(model, prompt):
    return ollama.chat(model=model, messages=[{"role": "user", "content": prompt}])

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
                response = future.result(timeout=300)  # 300 sec = 5 mins
                answer = response['message']['content'] if 'message' in response else str(response)
                print("DONE: ",prompt)
        except concurrent.futures.TimeoutError:
            answer = "TIMEOUT: Skipped after 5 minutes"
            print("TIMEOUT:", prompt)
        except Exception as e:
            answer = f"ERROR: {e}"
            print("ERROR:",e)

        ws.append([prompt, answer])

wb.save(output_file)
print(f"Results saved/appended to {output_file}")
