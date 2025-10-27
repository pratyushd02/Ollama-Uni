# psu_country_scraper_fixed.py
# Scrapes PSU "Admission Eligibility by Country"
# Columns: Country | Link | Academic Credentials | Minimum Grades | English Proficiency

import asyncio, argparse, re, sys
import pandas as pd
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

URL = "https://gradschool.psu.edu/admissions/how-to-apply/admission-eligibility-by-country"

def clean(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())

FOOTER_GUARDS = [
    "Kern Graduate Building", "Helpful Links", "Legal Statements",
    "The Pennsylvania State University ©"
]

def slice_country_block(full_text: str, country: str) -> str:
    """
    Narrow the page text down to the specific country's block.
    Strategy:
      1) Find the canonical marker line that starts the block.
      2) Cut off at the first footer guard or next country-like heading.
    """
    t = full_text

    # Start anchor: "{Country} Admission requirements listed below..."
    start_pat = rf"{re.escape(country)}\s+Admission requirements listed below are seen most often"
    m = re.search(start_pat, t, flags=re.I)
    if not m:
        # fallback: second occurrence of the country (first is in the big options list)
        hits = [m.start() for m in re.finditer(re.escape(country), t, flags=re.I)]
        if len(hits) >= 2:
            start = hits[1]
        elif hits:
            start = hits[0]
        else:
            return ""  # give up cleanly
    else:
        start = m.start()

    sub = t[start:]

    # End anchor: first footer guard or massive “Helpful Links” section
    ends = []
    for g in FOOTER_GUARDS:
        mm = re.search(re.escape(g), sub)
        if mm:
            ends.append(mm.start())
    end = min(ends) if ends else len(sub)
    return sub[:end].strip()

def parse_fields(block: str) -> tuple[str, str, str]:
    """
    From the sliced block, pull:
      - Academic Credentials: after 'Degree Requirements and Academic Credentials:' up to the next label or end
      - Minimum Grades: include any 'ECTS Credits Required' (PSU doesn't post GPA-by-country here)
      - English Proficiency: from 'TOEFL/IELTS Required: ...'
    """
    # Normalize line breaks to work line-wise
    # Keep punctuation so we don't smash sentences.
    lines = [clean(x) for x in re.split(r"[\r\n]+", block) if clean(x)]
    text = "\n".join(lines)

    # Academic credentials
    acad = ""
    m = re.search(r"Degree Requirements and Academic Credentials:\s*(.+?)(?:\n[A-Z][^\n:]{0,80}:\s*|$)", text, flags=re.S)
    if m:
        acad = clean(m.group(1))

    # English proficiency (explicit Yes/No)
    eng = ""
    m = re.search(r"TOEFL/IELTS Required:\s*(Yes|No)\b.*", text, flags=re.I)
    if m:
        eng = f"TOEFL/IELTS Required: {m.group(1).title()}"

    # Minimum grades — PSU page usually doesn’t have GPA per country; include ECTS when present.
    min_grades = ""
    ects = re.search(r"ECTS Credits Required:\s*([0-9]+)", text, flags=re.I)
    if ects:
        min_grades = f"ECTS Credits Required: {ects.group(1)}"

    return acad, min_grades, eng

async def get_selector(page):
    # The page has a big searchable dropdown; prefer a real <select>, fallback to ARIA combobox.
    candidates = [
        'select[name*="country" i]',
        'select[id*="country" i]',
        'select',
        '[role="combobox"]',
        '[aria-haspopup="listbox"]',
        'input[role="combobox"]',
    ]
    for sel in candidates:
        loc = page.locator(sel)
        if await loc.count():
            if await loc.first.is_visible():
                tag = await loc.first.evaluate("el => el.tagName.toLowerCase()")
                return loc.first, (tag == "select")
    return None, False

async def get_options(page, sel, is_select):
    items = []
    if is_select:
        opts = sel.locator("option")
        n = await opts.count()
        for i in range(n):
            o = opts.nth(i)
            label = clean(await o.inner_text())
            value = (await o.get_attribute("value")) or label
            if not label or label.lower().startswith(("choose", "select", "—", "-")):
                continue
            items.append((value, label))
    else:
        await sel.click()
        await page.wait_for_timeout(150)
        opts = page.locator('[role="option"]')
        n = await opts.count()
        for i in range(n):
            label = clean(await opts.nth(i).inner_text())
            if not label or label.lower().startswith(("choose", "select")):
                continue
            items.append((label, label))
    return items

async def select_option(page, sel, is_select, value_or_label):
    base = await page.locator("main, article, body").first.inner_text()
    if is_select:
        try:
            await sel.select_option(value_or_label)
        except:
            el = await sel.element_handle()
            await page.evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('change',{bubbles:true}))}", el, value_or_label)
    else:
        await sel.click()
        opt = page.get_by_role("option", name=value_or_label)
        await opt.first.click()
    # wait for content length to change
    for _ in range(25):
        await page.wait_for_timeout(120)
        now = await page.locator("main, article, body").first.inner_text()
        if len(now) != len(base):
            break

async def run(out_path: str, headful: bool):
    rows = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=not headful)
        page = await browser.new_page()
        await page.goto(URL, wait_until="networkidle")
        await page.wait_for_timeout(700)

        sel, is_select = await get_selector(page)
        if not sel:
            raise RuntimeError("Could not find the country selector on PSU page.")

        options = await get_options(page, sel, is_select)
        if not options:
            raise RuntimeError("Found selector but no options.")

        for value, country in options:
            await select_option(page, sel, is_select, value)
            await page.wait_for_timeout(250)

            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")
            # Use the main content area to avoid nav/menus
            container = soup.select_one("main") or soup
            full_text = clean(container.get_text("\n", strip=True))

            block = slice_country_block(full_text, country)
            if not block:
                # if we fail to slice, skip rather than pollute cells with entire page
                continue

            academic, minimum, english = parse_fields(block)
            if not (academic or minimum or english):
                continue

            rows.append({
                "Country": country,
                "Link": URL,
                "Academic Credentials": academic,
                "Minimum Grades": minimum,
                "English Proficiency": english
            })

        await browser.close()

    if not rows:
        raise RuntimeError("Parsed 0 rows (selector changed or markers missing). Run with --headful and share a snippet.")

    df = pd.DataFrame(rows).drop_duplicates(subset=["Country"]).reset_index(drop=True)
    df.to_excel(out_path, index=False)
    print(f"Saved {len(df)} countries -> {out_path}")

def parse_args():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="psu_country_requirements.xlsx")
    ap.add_argument("--headful", action="store_true")
    return ap.parse_args()

if __name__ == "__main__":
    args = parse_args()
    try:
        asyncio.run(run(args.out, headful=args.headful))
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)