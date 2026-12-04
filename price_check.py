import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://www.privatesportshop.com/catalog/product/view/id/4688259/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:161.0) Gecko/20100101 Firefox/161.0"
STATE = Path("last_price.txt")


def get_price():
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
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        for _ in range(30):
            if "price" in found:
                break
            page.wait_for_timeout(1000)
        browser.close()
    return found.get("price")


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


def main():
    price = get_price()
    print("Price read:", price)
    if not price:
        raise SystemExit("No price found")
    old = STATE.read_text().strip() if STATE.exists() else None
    if old is None:
        STATE.write_text(price)
        print("First run: baseline saved, no email.")
        return
    if price != old:
        send(
            "Hinta muuttui: Bombtrack Munroe SG",
            f"Vanha hinta: {old} EUR\nUusi hinta: {price} EUR\n{URL}",
        )
        STATE.write_text(price)
        print("Price changed, email sent.")
    else:
        print("No change.")


if __name__ == "__main__":
    main()
