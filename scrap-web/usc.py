# usc_country_scraper.py
# Scrapes USC Country Requirements to Excel: Country, Link, Academic Credentials, Minimum Grades, English Proficiency
# Usage:
#   pip install playwright bs4 pandas openpyxl
#   playwright install
#   python usc_country_scraper.py --out usc_country_requirements.xlsx
#   python usc_country_scraper.py --headful  # to watch it interact

import asyncio, argparse, re, json, sys
from typing import List, Tuple, Optional
import pandas as pd
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, TimeoutError as PWTimeoutError

URL = "https://gradadm.usc.edu/prospective-international-students/country-requirements/"

def clean(x: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (x or "").strip())

def split_fields(text: str):
    """Split big block into Academic, Minimum Grades (if any), English Proficiency."""
    t = text
    eng = ""
    m = re.search(r"(English(?:\s+language)?\s+proficiency.*)", t, flags=re.I|re.S)
    if m:
        eng = t[m.start():].strip()
        t = t[:m.start()].strip()
    if not eng and re.search(r"\b(TOEFL|IELTS|PTE|Duolingo)\b", t, flags=re.I):
        eng = "English proficiency test mentioned (TOEFL/IELTS/PTE/Duolingo)."
    minimum = ""
    mg = re.search(r"(minimum|required)\s+(grade|gpa|marks?)|(\bdivision\b|\bclass\b)", t, flags=re.I)
    if mg:
        # take the sentence containing this
        start = t.rfind(".", 0, mg.start()) + 1
        end = t.find(".", mg.end())
        end = (end + 1) if end != -1 else len(t)
        minimum = clean(t[start:end])
    return clean(t), clean(minimum), clean(eng)

async def dump_debug(page, tag):
    try:
        await page.screenshot(path=f"usc_debug_{tag}.png", full_page=True)
        html = await page.content()
        with open(f"usc_debug_{tag}.html", "w", encoding="utf-8") as f:
            f.write(html)
    except Exception:
        pass

async def accept_cookies(page):
    """Dismiss common cookie banners (CookieYes/Consent)."""
    candidates = [
        # CookieYes common selectors/text
        'button#cky-btn-accept',
        '#cookieyes .cky-btn-accept',
        'button[aria-label*="accept" i]',
        'button:has-text("Accept")',
        'button:has-text("I agree")',
        'button:has-text("Got it")',
    ]
    for sel in candidates:
        try:
            if await page.locator(sel).count():
                await page.locator(sel).first.click(timeout=500)
                await page.wait_for_timeout(200)
                break
        except Exception:
            pass

async def find_combobox(page):
    """Find country dropdown/combobox with a resilient selector ladder."""
    ladder = [
        'role=combobox',
        '[role="combobox"]',
        'select[name*="country" i]',
        'select[id*="country" i]',
        '[aria-haspopup="listbox"]',
        'button[aria-controls*="country" i]',
        '[data-component*="country" i]',
        '[id*="country" i]',
    ]
    for sel in ladder:
        try:
            el = await page.wait_for_selector(sel, timeout=3000, state="visible")
            if el: return el
        except PWTimeoutError:
            continue

    # last resort: find by nearby text and walk DOM
    try:
        hint = page.get_by_text("select your country", exact=False)
        if await hint.count():
            el = await hint.first.evaluate_handle("""
                (node) => {
                  let root = node.closest('main,article,section') || document;
                  return root.querySelector('select,[role="combobox"],[aria-haspopup="listbox"],button');
                }
            """)
            if el: return el
    except Exception:
        pass
    return None

async def ensure_options_locator(page, combobox):
    """Open the dropdown and return a locator for options, trying multiple patterns."""
    # open it
    try:
        try:
            await combobox.click()
        except Exception:
            await page.evaluate("(el)=>el.click()", combobox)
        await page.wait_for_timeout(250)
    except Exception:
        pass

    for sel in ('[role="option"]', 'select option', '[role="listbox"] li', '[data-listbox] li'):
        loc = page.locator(sel)
        try:
            if await loc.count() > 0:
                return loc
        except Exception:
            pass
    return None

async def get_option_texts(options_locator) -> List[Tuple[int,str]]:
    items = []
    count = await options_locator.count()
    for i in range(count):
        txt = clean(await options_locator.nth(i).inner_text())
        if not txt or txt.lower().startswith(("select","choose")):
            continue
        items.append((i, txt))
    return items

async def select_option(page, options_locator, i):
    try:
        await options_locator.nth(i).click(timeout=1200)
    except Exception:
        handle = await options_locator.nth(i).element_handle()
        if handle:
            await page.evaluate("(el)=>el.click()", handle)
    await page.wait_for_timeout(350)

async def extract_visible_block(page) -> str:
    """Extract the visible country block text."""
    candidates = [
        'section[aria-labelledby*="country" i]',
        'main .entry-content',
        'article .entry-content',
        'article',
        'main section',
        '.entry-content',
    ]
    html = ""
    for sel in candidates:
        loc = page.locator(sel).first
        try:
            if await loc.count():
                inner = await loc.inner_html()
                if inner and len(inner) > 600:
                    html = inner
                    break
        except Exception:
            pass
    if not html:
        html = await page.content()

    soup = BeautifulSoup(html, "html.parser")
    parts = []
    for el in soup.find_all(["p","li","h3","h4","h5"]):
        t = clean(el.get_text(" ", strip=True))
        if t:
            parts.append(t)
    return clean(" ".join(parts))

async def sniff_json(page):
    """Capture any JSON payloads; return best guess mapping {country -> text} if found."""
    payloads = []

    def _on_response(resp):
        try:
            ct = resp.headers.get("content-type", "")
            if "application/json" in ct:
                payloads.append(resp)
        except Exception:
            pass

    page.on("response", _on_response)
    return payloads  # caller will parse after interactions

def json_to_rows(payload_texts: List[str]):
    rows = []
    for txt in payload_texts:
        try:
            data = json.loads(txt)
        except Exception:
            continue
        # heuristic scan for country->html/text
        stack = [data]
        while stack:
            cur = stack.pop()
            if isinstance(cur, dict):
                # candidate if many keys look like proper nouns/countries
                if len(cur) >= 5 and sum(1 for k in cur.keys() if isinstance(k, str) and len(k) > 2) >= 5:
                    for k, v in cur.items():
                        if isinstance(v, (str, dict)):
                            body = ""
                            if isinstance(v, str):
                                body = clean(re.sub(r"<[^>]+>", " ", v))
                            else:
                                body = clean(re.sub(r"<[^>]+>", " ", (v.get("content") or v.get("html") or "")))
                            if len(body) > 80 and re.search(r"(transcript|diploma|certificate|TOEFL|IELTS|PTE|English)", body, flags=re.I):
                                academic, minimum, english = split_fields(body)
                                rows.append({
                                    "Country": k,
                                    "Link": URL,
                                    "Academic Credentials": academic,
                                    "Minimum Grades": minimum,
                                    "English Proficiency": english
                                })
                stack.extend(cur.values())
            elif isinstance(cur, list):
                stack.extend(cur)
    return rows

async def run(out_path: str, headful: bool):
    rows = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=not headful, slow_mo=0)
        page = await browser.new_page(user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36"))
        sniff_handles = await sniff_json(page)

        await page.goto(URL, wait_until="networkidle")
        await accept_cookies(page)
        await page.wait_for_timeout(800)  # hydration time

        combobox = await find_combobox(page)
        if not combobox:
            await dump_debug(page, "no_combobox")
            raise RuntimeError("Could not find the country selector; see usc_debug_no_combobox.*")

        options_locator = await ensure_options_locator(page, combobox)
        if not options_locator:
            await dump_debug(page, "no_options")
            raise RuntimeError("Found selector but no options; see usc_debug_no_options.*")

        options = await get_option_texts(options_locator)
        if not options:
            await dump_debug(page, "empty_options")
            raise RuntimeError("Options had no usable text; see usc_debug_empty_options.*")

        # iterate through countries
        for idx, country in options:
            # re-open menu if closed
            if await options_locator.count() == 0:
                try:
                    await combobox.click()
                    await page.wait_for_timeout(150)
                    options_locator = await ensure_options_locator(page, combobox)
                    if not options_locator:
                        continue
                except Exception:
                    pass

            await select_option(page, options_locator, idx)
            block = await extract_visible_block(page)
            academic, minimum, english = split_fields(block)
            rows.append({
                "Country": country,
                "Link": URL,
                "Academic Credentials": academic,
                "Minimum Grades": minimum,
                "English Proficiency": english
            })

        # Try to parse any captured JSON (may be faster/more precise).
        json_texts = []
        for resp in sniff_handles:
            try:
                ct = resp.headers.get("content-type","")
                if "application/json" in ct:
                    json_texts.append(await resp.text())
            except Exception:
                pass
        sniff_rows = json_to_rows(json_texts)
        if sniff_rows:
            # prefer sniffed rows if they look complete; merge by Country
            by_country = {r["Country"]: r for r in rows}
            for r in sniff_rows:
                by_country[r["Country"]] = r
            rows = list(by_country.values())

        await browser.close()

    df = pd.DataFrame(rows).drop_duplicates(subset=["Country"]).reset_index(drop=True)
    df.to_excel(out_path, index=False)
    print(f"Saved {len(df)} countries -> {out_path}")

def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="usc_country_requirements.xlsx")
    ap.add_argument("--headful", action="store_true")
    return ap.parse_args()

if __name__ == "__main__":
    args = parse_args()
    try:
        asyncio.run(run(args.out, headful=args.headful))
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)