"""Aachen Ausländerbehörde (FH Studenten): a slot earlier than MINE. Read-only, never books."""
import html as H, re, random, time, urllib.request, http.cookiejar
from datetime import datetime

NAME, LABEL = "termin", "테어민"
UNTIL = "2027-01-03 23:59"
EVERY = (180, 420)
MINE = datetime(2027, 1, 4, 11, 0)
BASE = "https://termine.staedteregion-aachen.de/auslaenderamt"


def check():
    """Return a message when something is open, None when nothing is, raise when unreadable."""
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    op.addheaders = [("User-Agent", "termin-watch/1.0"), ("Accept-Language", "de-DE,de;q=0.9")]
    page = ""
    for path in ["/", "/select2?md=1", "/location?mdt=95&select_cnc=1&cnc-346=1"]:
        page = op.open(BASE + path, timeout=30).read().decode("utf-8", "replace")
        time.sleep(random.uniform(1.5, 4))
    text = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", page)))
    m = re.search(r"chster Termin ab\s*(\d{2})\.(\d{2})\.(\d{4}),?\s*(\d{1,2}):(\d{2})", text)
    if not m:
        raise RuntimeError("date not found on page")
    d, mo, y, h, mi = map(int, m.groups())
    slot = datetime(y, mo, d, h, mi)
    print("  earliest:", slot)
    if slot >= MINE:
        return None
    return (f"아헨 외국인청에 1/4 11:00보다 빠른 자리: {slot:%Y-%m-%d %H:%M}\n"
            f"확정 메일의 변경 링크로 바꾸세요.\n{BASE}/")
