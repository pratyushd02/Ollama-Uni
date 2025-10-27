# ugauga_country_scraper.py
import re, sys
import requests
from bs4 import BeautifulSoup
import pandas as pd

URL = "https://grad.uga.edu/admissions/requirements/international-applications/country-specific-requirements/"

def clean(txt):
    return re.sub(r'\s+', ' ', txt).strip()

def main(out_path="uga_country_requirements.xlsx"):
    r = requests.get(URL, timeout=60)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    # Find the “Country Specific Requirements” section and then all h6 headers under it.
    # On this page, each country is an H6 (######) in the HTML.
    all_h6 = [h for h in soup.find_all(re.compile("^h[1-6]$")) if h.get_text(strip=True)]
    # Narrow to the part after the "Country Specific Requirements" H2/H3 marker
    start_idx = 0
    for i, h in enumerate(all_h6):
        if "Country Specific Requirements" in h.get_text(strip=True):
            start_idx = i + 1
            break
    country_headers = []
    for h in all_h6[start_idx:]:
        if h.name.lower() == "h6":
            country_headers.append(h)

    rows = []
    for i, h in enumerate(country_headers):
        country = clean(h.get_text())
        # Grab everything until the next H6
        content_nodes = []
        nxt = country_headers[i+1] if i+1 < len(country_headers) else None
        node = h.next_sibling
        while node and node != nxt:
            # collect meaningful text from paragraphs / lists
            if getattr(node, "get_text", None):
                text = clean(node.get_text(" ", strip=True))
                if text:
                    content_nodes.append(text)
            node = node.next_sibling

        block = "\n".join(content_nodes)

        # Extract fields
        # We map your requested columns like this:
        #   Academic Credentials = "U.S. Bachelor’s Equivalency" (plus a short proof phrase)
        #   Minimum Grades = (usually not present on UGA page) -> blank
        #   English Proficiency = lines under "TOEFL or IELTS"
        # Use tolerant regex to handle punctuation variants.
        def pull(label):
            # capture text after label until next label or end
            # labels we might encounter
            labels = [
                r"Required Academic Transcript:",
                r"Required Proof of Degree:",
                r"U\.S\. Bachelor’s Equivalency:",
                r"U\.S\. Bachelor'?s Equivalency:",
                r"TOEFL or IELTS:"
            ]
            pattern = rf"{label}\s*(.+?)(?:(?:{'|'.join(labels)})|\Z)"
            m = re.search(pattern, block, flags=re.S)
            return clean(m.group(1)) if m else ""

        transcript = pull(r"Required Academic Transcript:")
        proof = pull(r"Required Proof of Degree:")
        equivalency = pull(r"U\.S\. Bachelor’s Equivalency:") or pull(r"U\.S\. Bachelor'?s Equivalency:")
        english = pull(r"TOEFL or IELTS:")

        rows.append({
            "Country": country,
            "Link": URL,  # section anchors aren’t provided; use page URL
            "Transcript Requirement": transcript,
            "Proof of Degree": proof,
            "U.S. Bachelor's Equivalency":equivalency,
            "English Proficiency": english
        })

    df = pd.DataFrame(rows)
    # Keep only non-empty country names (defensive)
    df = df[df["Country"].str.len() > 0].reset_index(drop=True)
    df.to_excel(out_path, index=False)
    print(f"Saved {len(df)} rows -> {out_path}")

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "uga_country_requirements.xlsx"
    main(out)