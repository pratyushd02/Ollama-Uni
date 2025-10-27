import time
import pandas as pd
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# -----------------------
# Setup Selenium (for dynamic pages)
# -----------------------
options = Options()
options.add_argument("--headless")  # runs browser invisibly
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

# -----------------------
# University URLs
# -----------------------
urls = {
    "Oregon State": "https://graduate.oregonstate.edu/country-specific-academic-requirements",
    "UGA": "https://grad.uga.edu/admissions/requirements/international-applications/country-specific-requirements/",
    "USC": "https://gradadm.usc.edu/prospective-international-students/country-requirements/",
    "Georgia Tech": "https://grad.gatech.edu/admissions/international/country-specific-requirements",
    "Arizona": "https://international-admissions.arizona.edu/country-requirements",
    "Penn State": "https://gradschool.psu.edu/admissions/how-to-apply/admission-eligibility-by-country",
    "Adelphi": "https://www.adelphi.edu/admissions/international/academic-requirements-by-country/"
}

# -----------------------
# Scraping logic
# -----------------------
def fetch_text(url, use_selenium=False):
    """Fetch raw visible text from a university page."""
    try:
        if use_selenium:
            driver.get(url)
            time.sleep(3)
            html = driver.page_source
        else:
            res = requests.get(url, timeout=15)
            res.raise_for_status()
            html = res.text
        soup = BeautifulSoup(html, "lxml")
        text = soup.get_text(separator=" ", strip=True)
        return text
    except Exception as e:
        return f"Error: {e}"

# -----------------------
# Extract all
# -----------------------
data = []

for name, url in urls.items():
    print(f"Scraping {name}...")
    # Use Selenium for dynamic pages
    use_selenium = name in ["USC", "Arizona"]
    text = fetch_text(url, use_selenium)
    data.append({"University": name, "URL": url, "Raw_Text": text})
    time.sleep(2)

driver.quit()

# -----------------------
# Save raw text
# -----------------------
df = pd.DataFrame(data)
df.to_excel("bachelors_raw_texts.xlsx", index=False)
print("✅ Saved all site texts to bachelors_raw_texts.xlsx")

# -----------------------
# Optional: future processing
# -----------------------
# Once you have this, you can parse each text file to extract per-country sections
