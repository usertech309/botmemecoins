import time
import requests

TOKEN = "8724988781:AAHd61b8xXYPDwI5tN_ADbMspTVcR3FhXqE"
CHAT_ID = "5094872863"

DEX = "https://api.dexscreener.com/token-profiles/latest/v1"

seen = set()

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": CHAT_ID,
        "text": msg
    }
    requests.post(url,json=data)

while True:
    try:

        r = requests.get(DEX).json()

        for token in r:

            addr = token.get("tokenAddress")
            name = token.get("name")
            chain = token.get("chainId")

            if addr not in seen:

                seen.add(addr)

                message=f"""
🚨 NEW MEME COIN

Name : {name}
Chain : {chain}

Token :
{addr}

https://dexscreener.com/{chain}/{addr}
"""

                send(message)

        time.sleep(20)

    except:
        time.sleep(20)

