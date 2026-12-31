"""Berlinische Galerie: online time slots for one date. Read-only, never books."""
import os, re

NAME, LABEL = "bg", "베를리니셰 갈러리 1/3"
UNTIL = "2027-01-03 15:00"
EVERY = (600, 900)
DATE = "2027-01-03"
URL = "https://berlinischegalerie.de/tickets/"


def check():
    """Return a message when the date is selectable, None when sold out, raise when unreadable."""
    from playwright.sync_api import sync_playwright
    proxy = os.environ.get("HTTPS_PROXY")
    with sync_playwright() as p:
        b = p.chromium.launch(proxy={"server": proxy} if proxy else None,
                              executable_path=os.environ.get("CHROME"))
        try:
            page = b.new_page()
            page.goto(URL, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(3000)
            page.evaluate("() => document.querySelector('.cookiebanner')?.remove()")
            page.get_by_text(re.compile(r"^\s*\w\w\., \d\d\.\d\d\.20\d\d\s*$")).first.click(force=True, timeout=15000)
            page.locator(f'button[data-date="{DATE}"]').first.wait_for(timeout=15000)
            page.wait_for_timeout(3000)
            days = page.evaluate("""() => [...document.querySelectorAll('button[data-date]')]
                .map(e => [e.dataset.date, !e.disabled])""")
            open_days = {d for d, ok in days if ok}
            print("  open days:", sorted(open_days)[:6])
            # if no day at all is selectable, the calendar did not load properly
            if not open_days:
                raise RuntimeError("calendar has no selectable day")
            if DATE not in open_days:
                return None
            return f"베를리니셰 갈러리 {DATE} 온라인 시간표가 열렸어요. 바로 예약하세요 (1/3 무료).\n{URL}"
        finally:
            b.close()
