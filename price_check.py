import json
import os
import re
import smtplib
import subprocess
from email.message import EmailMessage
from pathlib import Path

from playwright.sync_api import sync_playwright

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:161.0) Gecko/20100101 Firefox/161.0"
STATE = Path("prices.json")
OLD_STATE = Path("last_price.txt")

URL_1 = "https://www.privatesportshop.com/catalog/product/view/id/4688259/"
URL_2 = "https://www.staterabikes.de/p/lapierre-prorace-4.9-LPDUA470"


def get_price_1():
    found = {}

    def grab(r):
        if "prices/collection" in r.url and "entity_id=4688259&" in r.url:
            try:
                found["price"] = r.json()[0]["_specialPrice"]
            except Exception:
                pass

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(user_agent=UA)
        page.on("response", grab)
        page.goto(URL_1, wait_until="domcontentloaded", timeout=60000)
        for _ in range(30):
            if "price" in found:
                break
            page.wait_for_timeout(1000)
        browser.close()
    return found.get("price")


def get_price_2():
    html = subprocess.run(
        ["curl", "-s", "--max-time", "60", "-A", UA, URL_2],
        capture_output=True, text=True,
    ).stdout
    m = re.search(r'product:price:amount"\s*content="([^"]+)"', html)
    return m.group(1) if m else None


PRODUCTS = [
    ("munroe", "Bombtrack Munroe SG (Private Sport Shop)", URL_1, get_price_1),
    ("prorace", "Lapierre Prorace 4.9 (Statera)", URL_2, get_price_2),
]


def send(subject, body):
    addr = os.environ["GMAIL_ADDRESS"]
    pw = os.environ["GMAIL_APP_PASSWORD"]
    msg = EmailMessage()
    msg["From"] = addr
    msg["To"] = addr
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(addr, pw)
        s.send_message(msg)


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    state = {}
    if OLD_STATE.exists():
        state["munroe"] = OLD_STATE.read_text().strip()
    return state


def main():
    state = load_state()
    changes = []
    ok = 0
    for key, name, url, fn in PRODUCTS:
        try:
            price = fn()
        except Exception as e:
            print(name, "ERROR:", e)
            price = None
        print(name, "price read:", price)
        if not price:
            continue
        ok += 1
        old = state.get(key)
        if old is None:
            state[key] = price
            print(name, "baseline saved, no email.")
        elif price != old:
            changes.append(f"{name}\nVanha hinta: {old} EUR\nUusi hinta: {price} EUR\n{url}")
            state[key] = price
        else:
            print(name, "no change.")
    if changes:
        send("Hinta muuttui", "\n\n".join(changes))
        print("Email sent.")
    STATE.write_text(json.dumps(state, indent=2))
    if ok == 0:
        raise SystemExit("No prices found")


if __name__ == "__main__":
    main()
