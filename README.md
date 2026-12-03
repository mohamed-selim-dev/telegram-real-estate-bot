# Telegram Real-Estate Lead Bot

A Telegram bot that qualifies property buyers and renters 24/7, saves every lead to Excel and alerts the sales team instantly.

Instead of an agent answering the same questions all day, the bot collects what the agent needs before the first call.

## How the conversation works
1. **Buy or rent?** (buttons)
2. **Preferred area:** New Cairo, El Shorouk, Sheikh Zayed, October, Other
3. **Budget range**
4. **Bedrooms**
5. **Name**
6. **Phone:** one tap with "Share my number", or typed (validated)

Then the bot:
- thanks the client and confirms an agent will call
- appends the lead to **`leads.xlsx`** (date, name, phone, type, area, budget, bedrooms, Telegram username)
- sends a **🔔 New lead!** message to the sales team chat

Wrong answers are handled (the bot asks again with buttons), and `/start` restarts at any time.

## Run it
1. On Telegram, open **@BotFather** → `/newbot` → copy the token
2. Copy `config.example.json` to `config.json` and paste the token
3. Optional: put your chat id in `admin_chat_id` to receive lead alerts
4. Run:
```bash
pip install -r requirements.txt
python bot.py
```
On Windows you can also double-click `run_bot.bat`.

## Tech
Python · Telegram Bot API (long polling via `requests`) · openpyxl
No bot framework needed, so it is small, easy to read and easy to customise.

## Easy to adapt
Change the questions in the `STEPS` list and it becomes a bot for clinics (appointments), restaurants (orders), schools (registrations), car dealers, gyms…

## Need a bot for your business?
I build Telegram bots that answer customers, collect orders or bookings, and send everything straight to Excel, Google Sheets or your team chat.
