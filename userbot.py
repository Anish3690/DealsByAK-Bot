import json
import os
import re
from threading import Thread
from flask import Flask
from pyrogram import Client, filters
import requests

# Read secrets securely from Render Environment Variables
API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
SESSION_STRING = os.getenv("SESSION_STRING")
EARNKARO_API_KEY = os.getenv("EARNKARO_API_KEY")

# Your Channel & Affiliate Settings (already filled in)
SOURCE_CHANNELS = ["gosfdeals", "techscannerr", "PremiumDeals"]
TARGET_CHANNEL = "Ak3690"
AMAZON_TAG = "dealsbyak04-21"

# Tiny web server so Render Free Web Service stays awake 24/7
web_app = Flask("")


@web_app.route("/")
def home():
  return "DealsByAK Userbot is alive!"


def run_web():
  port = int(os.environ.get("PORT", 8080))
  web_app.run(host="0.0.0.0", port=port)


def keep_alive():
  t = Thread(target=run_web, daemon=True)
  t.start()


# Start Pyrogram using SESSION_STRING (no local .session file needed)
app = Client(
    "DealsByAKSession",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING,
    in_memory=True,
)


# Amazon Affiliate Link Converter
def convert_amazon_links(text):
  pattern = r"(https?://(?:www\.)?amazon\.in[^\s]*)"

  def replace(match):
    url = match.group(1)
    if "tag=" in url:
      return re.sub(r"tag=[^&\s]+", f"tag={AMAZON_TAG}", url)
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}tag={AMAZON_TAG}"

  return re.sub(pattern, replace, text)


# EarnKaro Link Converter (Ajio, Flipkart, Myntra, etc.)
def convert_with_earnkaro(text):
  try:
    url = "https://ekaro-api.affiliaters.in/api/converter/public"
    headers = {
        "Authorization": f"Bearer {EARNKARO_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = json.dumps({"deal": text, "convert_option": "convert_only"})
    res = requests.post(url, headers=headers, data=payload, timeout=15)
    data = res.json()
    if data.get("success") == 1:
      return data["data"]
    print(f"EarnKaro Conversion Failed: {data.get('message')}")
    return text
  except Exception as e:
    print(f"EarnKaro Error: {e}")
    return text


# Listen to new posts in SOURCE_CHANNELS and post to TARGET_CHANNEL
@app.on_message(filters.channel & filters.chat(SOURCE_CHANNELS))
async def handle_message(client, message):
  try:
    text = message.text or message.caption or ""
    text = convert_amazon_links(text)
    text = convert_with_earnkaro(text)

    if message.photo:
      await client.send_photo(
          chat_id=TARGET_CHANNEL,
          photo=message.photo.file_id,
          caption=text,
      )
    else:
      await client.send_message(
          chat_id=TARGET_CHANNEL,
          text=text,
          disable_web_page_preview=True,
      )

    print(f"Posted to @{TARGET_CHANNEL}: {text[:60]}...")
  except Exception as e:
    print(f"Error: {e}")


if __name__ == "__main__":
  keep_alive()
  print("Userbot is running 24/7. Listening for deals...")
  app.run()
