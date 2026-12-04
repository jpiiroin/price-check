import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://www.privatesportshop.com/catalog/product/view/id/4688259/"
SIZE_VALUE = "73360"  # 55cm 650B
STATE = Path("last_price.txt")


def get_price():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_selector("select[data-selector-options]", state="attached", timeout=30000)
        except Exception:
            print("DEBUG url:", page.url)
            print("DEBUG title:", page.title())
            print("DEBUG body:", page.inner_text("body")[:1500])
            browser.close()
            raise
        page.select_option("select[data-selector-options]", value=SIZE_VALUE)
        page.wait_for_selector("span[data-selector-new-price]", timeout=30000)
        page.wait_for_timeout(2000)
        text = page.inner_text("span[data-selector-new-price]")
        browser.close()
    return text.strip()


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
        raise SystemExit("Empty price")
    old = STATE.read_text().strip() if STATE.exists() else None
    if old is None:
        STATE.write_text(price)
        print("First run: baseline saved, no email.")
        return
    if price != old:
        send(
            "Hinta muuttui: Bombtrack Munroe SG 55cm",
            f"Vanha hinta: {old}\nUusi hinta: {price}\n{URL}",
        )
        STATE.write_text(price)
        print("Price changed, email sent.")
    else:
        print("No change.")


if __name__ == "__main__":
    main()
