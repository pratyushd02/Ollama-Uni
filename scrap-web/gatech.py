# gatech_country_scraper_allrows.py
import re, sys
import requests
from bs4 import BeautifulSoup, NavigableString, Tag
import pandas as pd

URL = "https://grad.gatech.edu/admissions/international/country-specific-requirements"

def clean(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())

def norm(s: str) -> str:
    return re.sub(r"[^a-z]", "", (s or "").lower())

QUAL_KEYS = {"qualifications"}
LENGTH_KEYS = {"lengthofstudyrepresented", "lengthofstudy", "lengthofstudyrep"}

def text_of(cell: Tag) -> str:
    if not cell:
        return ""
    items = [clean(x.get_text(" ", strip=True)) for x in cell.find_all(["li","p"])]
    if items:
        return "; ".join([x for x in items if x])
    return clean(cell.get_text(" ", strip=True))

def find_country_tables(curr_h3: Tag, until_tags={"h2","h3"}) -> list[Tag]:
    out = []
    for sib in curr_h3.next_siblings:
        if isinstance(sib, NavigableString):
            continue
        if not isinstance(sib, Tag):
            continue
        if sib.name in until_tags:
            break
        if sib.name == "table":
            out.append(sib)
        else:
            out.extend(sib.find_all("table"))
    return out

def parse_country_table_all_rows(t: Tag) -> dict:
    """
    Reads the header row to detect columns, then concatenates ALL data rows.
    Returns joined strings for both columns aligned by row.
    """
    # 1) header cells
    header_row = t.find("thead").find("tr") if t.find("thead") else t.find("tr")
    headers = [clean(th.get_text(" ", strip=True)) for th in (header_row.find_all(["th","td"]) if header_row else [])]
    header_keys = [norm(h) for h in headers]

    # find index of quals and length columns
    try:
        q_idx = next(i for i,k in enumerate(header_keys) if k in QUAL_KEYS)
    except StopIteration:
        q_idx = None
    try:
        l_idx = next(i for i,k in enumerate(header_keys) if k in LENGTH_KEYS)
    except StopIteration:
        l_idx = None

    # 2) data rows
    data_rows = []
    # prefer tbody rows if present; else rows after header
    if t.find("tbody"):
        data_rows = t.find("tbody").find_all("tr")
    else:
        data_rows = []
        row = header_row.find_next("tr") if header_row else None
        while row:
            data_rows.append(row)
            row = row.find_next_sibling("tr")

    quals_list, length_list = [], []
    for tr in data_rows:
        cells = tr.find_all(["td","th"])
        if not cells:
            continue
        # pull by index if we identified columns; otherwise best-effort 1st/2nd col
        q_text = text_of(cells[q_idx]) if q_idx is not None and q_idx < len(cells) else (text_of(cells[0]) if len(cells) >= 1 else "")
        l_text = text_of(cells[l_idx]) if l_idx is not None and l_idx < len(cells) else (text_of(cells[1]) if len(cells) >= 2 else "")
        if q_text or l_text:
            quals_list.append(q_text)
            length_list.append(l_text)

    # join per row with newline or semicolon — Excel friendly
    quals_joined = "\n".join(quals_list).strip()
    length_joined = "\n".join(length_list).strip()

    return {
        "Qualifications": quals_joined,
        "Length of Study represented": length_joined
    }

def main(out_path="gatech_country_requirements.xlsx"):
    r = requests.get(URL, timeout=60)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    # Countries are H3s under the Country-Specific section
    headers = [h for h in soup.find_all(re.compile("^h[1-6]$")) if h.get_text(strip=True)]
    start_idx = 0
    for i, h in enumerate(headers):
        if "Country-Specific Requirements" in h.get_text(strip=True):
            start_idx = i + 1
            break
    country_h3s = [h for h in headers[start_idx:] if h.name.lower() == "h3"]

    rows = []
    for h in country_h3s:
        country = clean(h.get_text())
        if not country:
            continue

        tables = find_country_tables(h)
        quals = ""
        length = ""

        for t in tables:
            parsed = parse_country_table_all_rows(t)
            # accept first table that yields some content
            if parsed["Qualifications"] or parsed["Length of Study represented"]:
                quals = parsed["Qualifications"]
                length = parsed["Length of Study represented"]
                break

        rows.append({
            "Country": country,
            "Link": URL,
            "Qualifications": quals,
            "Length of Study represented": length
        })

    df = pd.DataFrame(rows)
    # Drop headings like "A", "B" if they slipped in
    df = df[df["Country"].str.len() > 1].reset_index(drop=True)
    df.to_excel(out_path, index=False)
    print(f"Saved {len(df)} rows -> {out_path}")

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "gatech_country_requirements.xlsx"
    main(out)