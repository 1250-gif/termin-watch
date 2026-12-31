"""Shared read-only watcher. Each file in jobs/ is one thing to watch (NAME, LABEL, UNTIL, EVERY, check()).
Mail: once when something opens, once after 3 failures in a row, once when it works again.
Mail settings come from repository secrets: GMAIL_USER, GMAIL_APP_PASSWORD, MAIL_TO.
"""
import importlib, json, os, pathlib, random, smtplib, ssl, sys, time, traceback
from datetime import datetime
from email.mime.text import MIMEText
from zoneinfo import ZoneInfo

RUN_SECONDS = 50 * 60
FAILS_BEFORE_ALERT = 3
STATE = pathlib.Path("state")


def now():
    return datetime.now(ZoneInfo("Europe/Berlin"))


def send(subject, body):
    user, pw = os.environ.get("GMAIL_USER"), os.environ.get("GMAIL_APP_PASSWORD")
    to = [a.strip() for a in os.environ.get("MAIL_TO", "").split(",") if a.strip()]
    if not (user and pw and to):
        raise RuntimeError("mail secrets missing")
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"], msg["From"], msg["To"] = subject, user, ", ".join(to)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30) as s:
        s.login(user, pw)
        s.sendmail(user, to, msg.as_string())
    print("  mail sent:", subject)


def jobs():
    return [importlib.import_module("jobs." + f.stem) for f in sorted(pathlib.Path("jobs").glob("*.py"))]


def active(job):
    return now().strftime("%Y-%m-%d %H:%M") <= job.UNTIL


def run_once(job, prefix="", check=None):
    """One check. A mail that cannot be sent stays pending and makes the run fail."""
    STATE.mkdir(exist_ok=True)
    path = STATE / f"{job.NAME}.json"
    st = json.loads(path.read_text()) if path.exists() else {"fails": 0, "alerted": False, "last": ""}
    print(now().strftime("%m-%d %H:%M"), job.NAME)
    try:
        found = (check or job.check)()
    except Exception as e:
        traceback.print_exc(limit=1)
        st["fails"] += 1
        path.write_text(json.dumps(st))
        if st["fails"] >= FAILS_BEFORE_ALERT and not st["alerted"]:
            send(f"{prefix}[감시 고장] {job.LABEL}", f"연속 {st['fails']}번 확인에 실패했어요. 고쳐질 때까지 직접 확인해 주세요.\n마지막 오류: {type(e).__name__}: {str(e)[:300]}")
            st["alerted"] = True
            path.write_text(json.dumps(st))
        return False
    if st["alerted"]:
        send(f"{prefix}[감시 복구] {job.LABEL}", "다시 정상으로 확인하고 있어요.")
    st["fails"], st["alerted"] = 0, False
    if found and found != st["last"]:
        send(f"{prefix}[빈자리] {job.LABEL}", found)
    st["last"] = found or ""
    path.write_text(json.dumps(st))
    return True


def test():
    """Send the three kinds of mail through the real code path, then read every real site once."""
    global STATE
    STATE = pathlib.Path("/tmp/watch-test")

    class Fake:
        NAME, LABEL = "test", "시험 (진짜 아님)"

    def broken():
        raise RuntimeError("일부러 낸 시험 오류")

    for _ in range(3):
        run_once(Fake, "(시험) ", broken)
    run_once(Fake, "(시험) ", lambda: "시험용 빈자리 알림이에요. 진짜 자리 아님.")
    for job in jobs():
        try:
            result = job.check()
            print("REAL", job.NAME, "OK:", "open" if result else "nothing open")
        except Exception as e:
            print("REAL", job.NAME, "FAILED:", type(e).__name__, str(e)[:200])


def main():
    start, due = time.time(), {}
    while time.time() - start < RUN_SECONDS:
        live = [j for j in jobs() if active(j)]
        if not live:
            print("nothing left to watch")
            return
        for job in live:
            if time.time() >= due.get(job.NAME, 0):
                run_once(job)
                due[job.NAME] = time.time() + random.randint(*job.EVERY)
        time.sleep(20)


if __name__ == "__main__":
    if "--pending" in sys.argv:
        sys.exit(0 if any(active(j) for j in jobs()) else 1)
    test() if os.environ.get("TEST_MAIL") == "1" else main()
