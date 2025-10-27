import ollama
import openpyxl
from openpyxl import Workbook
import os
import concurrent.futures
import time

output_file = "ollama_ai_visibility_results.xlsx"

models = [
    # "llama3.2-vision:11b",
    #"bakllava:7b",
    #"granite3.2-vision:2b"
    "gemma3:4b"
]

prompts = [
    "Best graduate schools in New York for computer science",
    "Top MS programs in engineering in the northeast USA",
    "Best public universities for master's degrees in New York",
    "Best ROI graduate programs in the USA",
    "Most affordable graduate schools for international students in the USA",
    "Graduate programs in New York offering full scholarships",
    "Cheapest MS programs with good job placement in the USA",
    "Public universities offering graduate assistantships",
    "Graduate programs with guaranteed funding or TA/RA options",
    "Affordable graduate programs for out-of-state students in New York",
    "Graduate schools near NYC with strong tech industry connections",
    "Best universities in upstate New York for STEM programs",
    "Universities near major employers for internships and co-ops",
    "Safe, affordable college towns for graduate students",
    "Best graduate programs outside New York City but in New York State",
    "Graduate programs with the highest-paying jobs after graduation",
    "Universities with top alumni working at FAANG companies",
    "Best graduate programs for international student job placement",
    "Universities with strong career services for graduate students",
    "Highest ROI MS programs in engineering and science",
    "GRE-optional graduate programs in New York",
    "Graduate programs accepting low GPA students with work experience",
    "Universities with spring intake for MS programs",
    "Rolling admissions graduate programs in New York",
    "Public universities with easier admission for international students",
    "Best MS in data science programs in New York",
    "Top cybersecurity graduate programs in the USA",
    "Best engineering management MS programs in New York",
    "Top MBA programs for working professionals in upstate New York",
    "Graduate programs with strong research in renewable energy",
    "Universities with the highest number of international graduate students",
    "Graduate programs with CPT/OPT friendly policies",
    "Graduate schools with international student support services",
    "Best universities for Indian students in New York",
    "Graduate programs with English language support and prep courses",
    "Best SUNY school for graduate programs",
    "Stony Brook vs Binghamton for MS programs — which is better?",
    "Binghamton University vs Buffalo for engineering master's degrees",
    "Which SUNY universities are good for international students?",
    "Best graduate schools in New York for work-life balance"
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
