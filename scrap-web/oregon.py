from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time

# Setup Chrome options
options = Options()
options.add_argument("--headless")
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

url = "https://graduate.oregonstate.edu/country-specific-academic-requirements"
driver.get(url)
time.sleep(5)

# Get all country links
country_links = driver.find_elements(By.CSS_SELECTOR, ".views-row a")

data = []
for i, link in enumerate(country_links): 
    country_name = link.text.strip()
    country_url = link.get_attribute("href")
    print(f"[{i+1}] Fetching {country_name} -> {country_url}")

    driver.get(country_url)
    time.sleep(3)

    def extract(selector):
        try:
            elems = driver.find_elements(By.CSS_SELECTOR, selector + " .field__item")
            return "\n".join([e.text.strip() for e in elems if e.text.strip()])
        except:
            return ""

    academic_credentials = "\n".join(filter(None, [
        extract(".field--name-field-country-alt-degree-1"),
        extract(".field--name-field-country-prof-statement"),
        extract(".field--name-field-country-3yeardegree")
    ]))

    grades = "\n".join(filter(None, [
        extract(".field--name-field-country-gpa-1"),
        extract(".field--name-field-country-grading-scales")
    ]))

    english = extract(".field--name-field-country-english-reqs")

    data.append({
        "Country": country_name,
        "Link": country_url,
        "Academic Credentials": academic_credentials,
        "Minimum Grades": grades,
        "English Proficiency": english
    })

    # Go back to country list
    driver.back()
    time.sleep(2)

driver.quit()

# Save to Excel
df = pd.DataFrame(data)
df.to_excel("oregon_state_country_requirements.xlsx", index=False)
print("✅ Data saved to oregon_state_country_requirements.xlx")
