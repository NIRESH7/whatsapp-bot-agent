import os
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_ID = os.getenv("PHONE_NUMBER_ID")
RECIPIENT = "919345034653"  # User's number from screenshot

print(f"DEBUG: Token: {TOKEN[:10]}...")
print(f"DEBUG: Phone ID: {PHONE_ID}")
print(f"DEBUG: Sending to: {RECIPIENT}")

url = f"https://graph.facebook.com/v17.0/{PHONE_ID}/messages"
headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}
payload = {
    "messaging_product": "whatsapp",
    "to": RECIPIENT,
    "type": "text",
    "text": {"body": "🔔 TEST MESSAGE FROM YOUR BOT! If you see this, your Credentials are CORRECT."}
}

response = requests.post(url, json=payload, headers=headers)

print(f"Status Code: {response.status_code}")
print(f"Response: {response.text}")
