# adelphi_country_scraper_all_areas.py
# Scrapes all regions from:
# https://www.adelphi.edu/admissions/international/academic-requirements-by-country/
# Output: Country | Link | Academic Credentials | Minimum Grades | English Proficiency

import asyncio, re, sys, argparse
import pandas as pd
from bs4 import BeautifulSoup, Tag, NavigableString
from playwright.async_api import async_playwright

URL = "https://www.adelphi.edu/admissions/international/academic-requirements-by-country/"

def clean(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())

BOILERPLATE_PAT = re.compile(
    r"Adelphi uses a variety of resources to determine degree and grade equivalencies\..*?(notice\.)?$",
    re.I
)

def dedup_lines(text: str) -> str:
    lines = [l.strip() for l in re.split(r"[\r\n]+", text) if l.strip()]
    out, seen = [], set()
    for l in lines:
        l2 = BOILERPLATE_PAT.sub("", l).strip(" -")
        if not l2: 
            continue
        if l2 not in seen:
            seen.add(l2); out.append(l2)
    return "\n".join(out)

def join_lines(lines):
    uniq, seen = [], set()
    for x in lines:
        x = clean(x)
        if x and x not in seen:
            seen.add(x); uniq.append(x)
    return "\n".join(uniq)

def collect_until_next_h2(start: Tag):
    buf = []
    node = start.next_sibling
    while node:
        if isinstance(node, NavigableString):
            node = node.next_sibling
            continue
        if isinstance(node, Tag) and node.name.lower() == "h2":
            break
        buf.append(node)
        node = node.next_sibling
    wrapper = start.__class__(name="div")
    for n in buf:
        wrapper.append(n)
    return wrapper

def pick_block_text(container: Tag, label_regex: str):
    patt = re.compile(label_regex, re.I)
    for tag in container.find_all(["p","h3","h4","h5","strong"]):
        txt = clean(tag.get_text(" ", strip=True))
        if patt.match(txt):
            bullets = []
            nxt = tag.find_next_sibling()
            took_list = False
            while nxt and isinstance(nxt, Tag) and nxt.name in {"ul","ol"}:
                for li in nxt.find_all("li"):
                    bullets.append(clean(li.get_text(" ", strip=True)))
                took_list = True
                nxt = nxt.find_next_sibling()
            if took_list:
                return bullets
            after = re.sub(label_regex, "", txt, flags=re.I).strip(": -")
            return [after] if after else []
    for li in container.find_all("li"):
        t = clean(li.get_text(" ", strip=True))
        if patt.match(t):
            after = re.sub(label_regex, "", t, flags=re.I).strip(": -")
            return [after] if after else []
    return []

def extract_grad_pref(container: Tag):
    grad_scopes = []
    for h in container.find_all(["h3","h4","h5"]):
        if re.search(r"\bGraduate\b", h.get_text(" ", strip=True), re.I):
            box = h.__class__(name="div")
            sib = h.next_sibling
            while sib and not (isinstance(sib, Tag) and sib.name in {"h3","h4","h5"}):
                if isinstance(sib, Tag):
                    box.append(sib)
                sib = sib.next_sibling
            grad_scopes.append(box)
    scopes = grad_scopes or [container]
    for scope in scopes:
        acad = pick_block_text(scope, r"^\s*Academic credentials")
        grades = pick_block_text(scope, r"^\s*Minimum grades")
        if acad or grades:
            return join_lines(acad), join_lines(grades)
    # UG fallback
    for h in container.find_all(["h3","h4","h5"]):
        if re.search(r"\bUndergraduate\b", h.get_text(" ", strip=True), re.I):
            box = h.__class__(name="div")
            sib = h.next_sibling
            while sib and not (isinstance(sib, Tag) and sib.name in {"h3","h4","h5"}):
                if isinstance(sib, Tag):
                    box.append(sib)
                sib = sib.next_sibling
            acad = pick_block_text(box, r"^\s*(Academic credentials|Required Documentation|Required Certification)")
            grades = pick_block_text(box, r"^\s*(Minimum grades|Minimum Overall Grade Required)")
            return join_lines(acad), join_lines(grades)
    return "", ""

async def select_area(page, area_label: str):
    """
    The page has a 'Choose Area' select/combobox controlling what countries are rendered.
    This selects the area and waits for the country list to change.
    """
    # try a native <select> first
    sel = page.locator('select')
    if await sel.count():
        # find the one whose label mentions Choose Area
        target = sel.first
        # remember length before
        pre = await page.locator("main").inner_html()
        try:
            await target.select_option(label=area_label)
        except:
            # fallback: JS dispatch
            el = await target.element_handle()
            await page.evaluate("(el, lbl)=>{ for (const o of el.options){ if(o.label.includes(lbl)){ el.value=o.value; break; } } el.dispatchEvent(new Event('change',{bubbles:true})); }", el, area_label)
        for _ in range(30):
            await page.wait_for_timeout(150)
            post = await page.locator("main").inner_html()
            if len(post) != len(pre):
                break
        return

    # ARIA combobox fallback
    cb = page.get_by_role("combobox")
    if await cb.count():
        pre = await page.locator("main").inner_html()
        await cb.first.click()
        opt = page.get_by_role("option", name=area_label)
        await opt.first.click()
        for _ in range(30):
            await page.wait_for_timeout(150)
            post = await page.locator("main").inner_html()
            if len(post) != len(pre):
                break
        return

async def run(out_path: str, headful: bool):
    rows = []
    AREAS = ["Africa and the Middle East", "Americas", "Asia", "Europe", "Oceania"]

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=not headful)
        page = await browser.new_page()
        await page.goto(URL, wait_until="networkidle")
        await page.wait_for_timeout(800)

        for area in AREAS:
            await select_area(page, area)
            await page.wait_for_timeout(250)

            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")
            main = soup.select_one("main") or soup

            # Countries are rendered as H2 within this area
            for h2 in main.find_all("h2"):
                country = clean(h2.get_text())
                if not country or len(country) <= 1:
                    continue
                # skip the page title or non-country headings
                if "Academic Requirements by Country" in country:
                    continue

                section = collect_until_next_h2(h2)
                acad, grades = extract_grad_pref(section)
                if not (acad or grades):
                    continue

                rows.append({
                    "Country": country,
                    "Link": URL,
                    "Academic Credentials": dedup_lines(acad),
                    "Minimum Grades": dedup_lines(grades),
                    "English Proficiency": ""  # Adelphi lists this separately (global), not by country
                })

        await browser.close()

    if not rows:
        raise SystemExit("Parsed 0 rows — selectors may have changed. Try --headful and confirm the dropdown.")

    # de-dup in case a country appears in multiple areas by mistake
    df = pd.DataFrame(rows).drop_duplicates(subset=["Country"]).reset_index(drop=True)
    df.to_excel(out_path, index=False)
    print(f"Saved {len(df)} countries -> {out_path}")

def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="adelphi_country_requirements.xlsx")
    ap.add_argument("--headful", action="store_true")
    return ap.parse_args()

if __name__ == "__main__":
    args = parse_args()
    try:
        asyncio.run(run(args.out, headful=args.headful))
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)