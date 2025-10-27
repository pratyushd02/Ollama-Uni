# uniOfArizona_graduate.py
# Scrapes only the GRADUATE section of each country page from:
# https://international-admissions.arizona.edu/country-requirements?country=<Country>
#
# Columns: Country | Link | Required Certification (if completed secondary/high school) | Proof of English Proficiency
#
# Usage:
#   pip install requests bs4 pandas openpyxl
#   python uniOfArizona_graduate.py

import re
import sys
from urllib.parse import quote_plus
import requests
from bs4 import BeautifulSoup, Tag
import pandas as pd

BASE_URL = "https://international-admissions.arizona.edu/country-requirements"

# ---- Add more countries as needed ----
COUNTRIES = ["India", "Mexico", "South Korea", "China", "Brazil", "Canada", "Nigeria"]

def clean(txt: str | None) -> str:
    return re.sub(r"\s+", " ", (txt or "").strip())

def extract_graduate_section(soup: BeautifulSoup) -> Tag | None:
    """
    Locate the <h2> or <h3> titled 'Graduate' (case-insensitive)
    and collect everything until the next <h2>/<h3>.
    """
    grad_header = None
    for tag in soup.find_all(["h2","h3","h4"]):
        if re.search(r"\bGraduate\b", tag.get_text(" ", strip=True), re.I):
            grad_header = tag
            break
    if not grad_header:
        return None

    # Gather elements after this heading until next major header
    content = []
    node = grad_header.next_sibling
    while node:
        if isinstance(node, Tag) and node.name in ["h2","h3","h4"]:
            break
        content.append(node)
        node = node.next_sibling

    container = soup.new_tag("div")
    for n in content:
        if n: container.append(n)
    return container

def find_value_by_label(soup: BeautifulSoup, label_regex: str) -> str:
    patt = re.compile(label_regex, re.I)

    # Look for paragraphs or bold labels like "Required Certification"
    for tag in soup.find_all(["p","li","strong","b"]):
        text = clean(tag.get_text(" ", strip=True))
        if patt.search(text):
            # capture entire paragraph or list item
            parent_text = clean(tag.parent.get_text(" ", strip=True)) if tag.parent else text
            if len(parent_text) > len(text) + 10:
                return parent_text
            return text
    # fallback: full text search
    text = clean(soup.get_text(" ", strip=True))
    m = re.search(rf"{label_regex}[:\s]*(.+?)(?=[A-Z][a-z]+\s*:|$)", text, re.I)
    if m:
        return clean(m.group(1))
    return ""

def fetch_country_grad(country: str) -> dict:
    url = f"{BASE_URL}?country={quote_plus(country)}"
    print(f"Fetching {country} ...")
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
    except Exception as e:
        print(f"⚠️ Failed {country}: {e}")
        return {"Country": country, "Link": url,
                "Required Certification (if completed secondary/high school)": "",
                "Proof of English Proficiency": ""}

    soup = BeautifulSoup(r.text, "html.parser")
    main = soup.select_one("main") or soup
    grad_section = extract_graduate_section(main)
    if not grad_section:
        return {"Country": country, "Link": url,
                "Required Certification (if completed secondary/high school)": "",
                "Proof of English Proficiency": ""}

    required_cert = find_value_by_label(grad_section, r"Required Certification")
    english_prof = find_value_by_label(grad_section, r"Proof of English Proficiency|English Proficiency")

    return {
        "Country": country,
        "Link": url,
        "Required Certification (if completed secondary/high school)": required_cert,
        "Proof of English Proficiency": english_prof
    }

def main(out_path="arizona_graduate_requirements.xlsx"):
    data = [fetch_country_grad(c) for c in COUNTRIES]
    df = pd.DataFrame(data)
    df.to_excel(out_path, index=False)
    print(f"✅ Saved {len(df)} rows -> {out_path}")

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "arizona_graduate_requirements.xlsx"
    main(out)