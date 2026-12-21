"""Aachen Ausländerbehörde (FH Studenten) earliest-slot watcher. Read-only, never books.
One run keeps checking every 3-7 minutes (random) for about 50 minutes.
If the 'Nächster Termin ab' date is earlier than MINE, it sends one mail per new slot.
Mail settings come from repository secrets: GMAIL_USER, GMAIL_APP_PASSWORD, MAIL_TO.
"""
import html as H, os, re, sys, random, time, smtplib, ssl, urllib.request, http.cookiejar
from datetime import datetime
from email.mime.text import MIMEText

MINE = datetime(2027, 1, 4, 11, 0)
STOP_AFTER = datetime(2027, 1, 3, 23, 59)
RUN_SECONDS = 50 * 60
BASE = "https://termine.staedteregion-aachen.de/auslaenderamt"
STATE = "state/last.txt"


def earliest():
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
        return None
    d, mo, y, h, mi = map(int, m.groups())
    return datetime(y, mo, d, h, mi)


def send(key):
    body = (f"아헨 외국인청 FH Studenten에 지금 예약(1/4 11:00)보다 빠른 자리가 보여요: {key}\n\n"
            "확정 메일의 변경 링크로 직접 들어가서 바꾸세요 (새로 예약하면 중복이라 안 됨).\n"
            f"확인 페이지: {BASE}/\n")
    user, pw = os.environ.get("GMAIL_USER"), os.environ.get("GMAIL_APP_PASSWORD")
    to = [a.strip() for a in os.environ.get("MAIL_TO", "").split(",") if a.strip()]
    print(body)
    if not (user and pw and to):
        print("mail secrets missing"); return False
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = f"[테어민] 빠른 자리 {key}"
    msg["From"], msg["To"] = user, ", ".join(to)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as s:
        s.login(user, pw); s.sendmail(user, to, msg.as_string())
    print("mail sent"); return True


if datetime.now() > STOP_AFTER:
    print("watch period over"); sys.exit(0)
if os.environ.get("TEST_MAIL") == "1":
    send("테스트 메일 — 진짜 자리 아님"); sys.exit(0)

last = open(STATE).read().strip() if os.path.exists(STATE) else ""
start, found = time.time(), False
while time.time() - start < RUN_SECONDS:
    try:
        slot = earliest()
        print(datetime.now().strftime("%H:%M"), "earliest:", slot)
        if slot and slot < MINE:
            key = slot.strftime("%Y-%m-%d %H:%M")
            if key != last:
                send(key); found = True; last = key
                os.makedirs("state", exist_ok=True)
                open(STATE, "w").write(key)
    except Exception as e:
        print("check failed:", e)
    time.sleep(random.randint(180, 420))
sys.exit(1 if found else 0)
