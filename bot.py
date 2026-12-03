"""
Real-Estate Lead Bot for Telegram
---------------------------------
A Telegram bot that talks to property buyers/renters, asks a few quick
questions (buy or rent, area, budget, bedrooms, name, phone), saves every
lead to Excel and instantly notifies the sales team.

Only needs `requests` and `openpyxl`, no bot framework.

Setup:
    1. Talk to @BotFather on Telegram -> /newbot -> copy the token
    2. Put the token (and optionally your own chat id) in config.json
    3. python bot.py
"""

import json
import logging
import re
import time
from datetime import datetime
from pathlib import Path

import requests
from openpyxl import Workbook, load_workbook

BASE_DIR = Path(__file__).parent
CONFIG = json.loads((BASE_DIR / "config.json").read_text(encoding="utf-8"))
API = f"https://api.telegram.org/bot{CONFIG['token']}/"
LEADS_FILE = BASE_DIR / CONFIG.get("leads_file", "leads.xlsx")
ADMIN_CHAT_ID = CONFIG.get("admin_chat_id")  # where new leads are announced

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)s  %(message)s")
log = logging.getLogger("bot")

# ---- The conversation: each step asks one question ------------------------
STEPS = [
    {"key": "type", "ask": "Are you looking to buy or rent? 🏠", "options": ["Buy", "Rent"]},
    {"key": "area", "ask": "Which area do you prefer?",
     "options": ["New Cairo", "El Shorouk", "Sheikh Zayed", "October", "Other"]},
    {"key": "budget", "ask": "What is your budget?",
     "options": ["Under 2M EGP", "2M - 5M EGP", "5M - 10M EGP", "Over 10M EGP"]},
    {"key": "bedrooms", "ask": "How many bedrooms?", "options": ["1", "2", "3", "4+"]},
    {"key": "name", "ask": "Great! What is your name?", "options": None},
    {"key": "phone", "ask": "Last step: your phone number so our agent can call you 📞",
     "options": None, "phone_button": True},
]
FIELDS = ["Date", "Name", "Phone", "Type", "Area", "Budget", "Bedrooms", "Telegram user"]

sessions = {}  # chat_id -> {"step": int, "answers": {...}}


# ---- Telegram API helpers -------------------------------------------------
def call(method, **params):
    response = requests.post(API + method, json=params, timeout=40)
    response.raise_for_status()
    return response.json()


def send(chat_id, text, options=None, phone_button=False):
    if phone_button:
        markup = {"keyboard": [[{"text": "📱 Share my number", "request_contact": True}]],
                  "resize_keyboard": True, "one_time_keyboard": True}
    elif options:
        rows = [options[i:i + 2] for i in range(0, len(options), 2)]
        markup = {"keyboard": [[{"text": o} for o in row] for row in rows],
                  "resize_keyboard": True, "one_time_keyboard": True}
    else:
        markup = {"remove_keyboard": True}
    call("sendMessage", chat_id=chat_id, text=text, reply_markup=markup)


# ---- Lead storage ---------------------------------------------------------
def save_lead(lead):
    if LEADS_FILE.exists():
        wb = load_workbook(LEADS_FILE)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Leads"
        ws.append(FIELDS)
    ws.append([lead.get(f, "") for f in FIELDS])
    wb.save(LEADS_FILE)
    log.info("Lead saved: %s (%s)", lead["Name"], lead["Phone"])


def valid_phone(text):
    digits = re.sub(r"\D", "", text or "")
    return 10 <= len(digits) <= 15


# ---- Conversation logic ---------------------------------------------------
def handle(message):
    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()
    user = message.get("from", {})

    if text in ("/start", "/restart") or chat_id not in sessions:
        sessions[chat_id] = {"step": 0, "answers": {}}
        send(chat_id, "Welcome to Selim Properties! 👋\nI'll ask you 6 quick questions "
                      "to find the right property for you.")
        ask(chat_id)
        return

    session = sessions[chat_id]
    step = STEPS[session["step"]]

    # Phone can come from the "share contact" button or typed manually
    if step["key"] == "phone":
        text = message.get("contact", {}).get("phone_number") or text
        if not valid_phone(text):
            send(chat_id, "Please send a valid phone number (e.g. 01012345678).", phone_button=True)
            return
    elif step["options"] and text not in step["options"]:
        send(chat_id, "Please choose one of the buttons below 👇", step["options"])
        return
    elif not text:
        send(chat_id, "Please type your answer.")
        return

    session["answers"][step["key"]] = text
    session["step"] += 1

    if session["step"] < len(STEPS):
        ask(chat_id)
    else:
        finish(chat_id, session["answers"], user)


def ask(chat_id):
    step = STEPS[sessions[chat_id]["step"]]
    send(chat_id, step["ask"], step["options"], step.get("phone_button", False))


def finish(chat_id, a, user):
    lead = {
        "Date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Name": a["name"], "Phone": a["phone"], "Type": a["type"], "Area": a["area"],
        "Budget": a["budget"], "Bedrooms": a["bedrooms"],
        "Telegram user": "@" + user["username"] if user.get("username") else str(chat_id),
    }
    save_lead(lead)
    send(chat_id, f"Thank you {a['name']}! ✅\nOne of our agents will call you on "
                  f"{a['phone']} very soon with matching properties.\n\nSend /start to search again.")
    if ADMIN_CHAT_ID:
        summary = "\n".join(f"{k}: {v}" for k, v in lead.items())
        call("sendMessage", chat_id=ADMIN_CHAT_ID, text="🔔 New lead!\n" + summary)
    sessions.pop(chat_id, None)


# ---- Main loop (long polling) ---------------------------------------------
def main():
    me = call("getMe")["result"]
    log.info("Bot @%s is running. Press Ctrl+C to stop.", me["username"])
    offset = None
    while True:
        try:
            updates = call("getUpdates", timeout=30, offset=offset)["result"]
            for update in updates:
                offset = update["update_id"] + 1
                if "message" in update:
                    handle(update["message"])
        except requests.RequestException as error:
            log.warning("Network problem: %s, retrying in 5s", error)
            time.sleep(5)


if __name__ == "__main__":
    main()
