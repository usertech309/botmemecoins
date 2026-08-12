import requests

TOKEN = "COLLE_ICI_TON_NOUVEAU_TOKEN"
CHAT_ID = "COLLE_ICI_TON_CHAT_ID"

url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
data = {
    "chat_id": CHAT_ID,
    "text": "✅ Ton bot Telegram marche sur Mac"
}

r = requests.post(url, json=data, timeout=15)
print(r.text)

