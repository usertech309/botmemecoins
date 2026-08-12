import time
import requests
from urllib.parse import quote
 
# =========================
# CONFIG
# =========================
TOKEN = "TON_TOKEN_TELEGRAM_ICI"
CHAT_ID = "TON_CHAT_ID_ICI"
POLL_SECONDS = 20
MAX_ALERTS_PER_CYCLE = 4
COOLDOWN_SECONDS = 1800  # 30 min
 
SEARCH_TERMS = [
    "solana meme",
    "solana cat",
    "solana dog",
    "solana pepe",
    "solana ai",
    "solana pump",
]
 
BLACKLIST_SYMBOLS = {
    "SOL", "USDC", "USDT", "ETH", "BTC", "WETH", "WBTC", "JUP", "RAY"
}
 
# =========================
# MODE SNIPER / WHALE
# =========================
MIN_LIQUIDITY = 4000
MAX_LIQUIDITY = 80000
MIN_VOLUME = 8000
MAX_VOLUME = 250000
MIN_TXNS = 10
MIN_BUYS = 6
MAX_AGE_SECONDS = 5400      # 90 min
MIN_PRICE_CHANGE_1H = -10   # évite coins complètement morts
MAX_PRICE_CHANGE_1H = 40    # évite coins déjà trop pumpés
 
# Pression acheteuse minimale
MIN_BUY_SELL_RATIO = 1.3
 
seen_recent = {}
search_index = 0
 
 
# =========================
# TELEGRAM
# =========================
def tg_send(text, buttons=None):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": text,
        "disable_web_page_preview": True,
    }
    if buttons:
        payload["reply_markup"] = {"inline_keyboard": buttons}
    try:
        r = requests.post(url, json=payload, timeout=15)
        print("Telegram:", r.status_code)
    except Exception as e:
        print("Erreur Telegram:", e)
 
 
# =========================
# OUTILS
# =========================
def cleanup_seen():
    now = time.time()
    expired = [k for k, ts in seen_recent.items() if now - ts > COOLDOWN_SECONDS]
    for k in expired:
        del seen_recent[k]
 
 
def make_copy_link(address):
    return f"https://t.me/share/url?url={quote(address)}"
 
 
def make_buttons(pair):
    base = pair.get("baseToken") or {}
    token_address = base.get("address") or ""
    pair_address = pair.get("pairAddress") or ""
    chain = pair.get("chainId") or "solana"
    chart_url = pair.get("url") or f"https://dexscreener.com/{chain}/{pair_address}"
    phantom_url = f"https://phantom.com/tokens/{chain}/{token_address}"
    buy_url = f"https://jup.ag/swap/SOL-{token_address}"
    copy_link = make_copy_link(token_address)
    return [
        [
            {"text": "🟢 Buy", "url": buy_url},
            {"text": "📈 Chart", "url": chart_url},
        ],
        [
            {"text": "👻 Phantom", "url": phantom_url},
            {"text": "📋 Copier adresse", "url": copy_link},
        ],
    ]
 
 
def get_age_seconds(pair):
    created_at = pair.get("pairCreatedAt", 0)
    if not created_at:
        return None
    try:
        return (time.time() * 1000 - float(created_at)) / 1000
    except Exception:
        return None
 
 
# =========================
# SCORE / SIGNAL
# =========================
def compute_score(pair):
    liquidity = float(((pair.get("liquidity") or {}).get("usd")) or 0)
    volume_h24 = float(((pair.get("volume") or {}).get("h24")) or 0)
    volume_h1 = float(((pair.get("volume") or {}).get("h1")) or 0)
    txns = ((pair.get("txns") or {}).get("h24")) or {}
    buys = int(txns.get("buys", 0) or 0)
    sells = int(txns.get("sells", 0) or 0)
    total = buys + sells
    change_1h = float(((pair.get("priceChange") or {}).get("h1")) or 0)
    change_5m = float(((pair.get("priceChange") or {}).get("m5")) or 0)
    age = get_age_seconds(pair)
 
    score = 0
 
    # Liquidité
    if liquidity >= 4000:
        score += 12
    if liquidity >= 10000:
        score += 10
    if liquidity >= 25000:
        score += 8
 
    # Volume
    if volume_h24 >= 8000:
        score += 10
    if volume_h24 >= 20000:
        score += 10
    if volume_h1 >= 3000:
        score += 10
 
    # Activité
    if total >= 10:
        score += 8
    if total >= 25:
        score += 8
    if buys >= 15:
        score += 8
 
    # Pression acheteuse / "whale pressure"
    if sells > 0 and buys > sells:
        score += 10
    if sells > 0 and buys / sells >= 1.3:
        score += 12
    if sells == 0 and buys >= 8:
        score += 12
 
    # Momentum early
    if 2 <= change_5m <= 25:
        score += 10
    if -5 <= change_1h <= 20:
        score += 8
    elif 20 < change_1h <= 40:
        score += 4
 
    # Âge
    if age is not None:
        if age <= 900:      # 15 min
            score += 12
        elif age <= 3600:   # 1h
            score += 10
        elif age <= 5400:   # 1h30
            score += 5
 
    return min(score, 100)
 
 
def get_signal(score):
    if score >= 80:
        return "🚀 WHALE ENTRY"
    if score >= 60:
        return "🟢 EARLY"
    if score >= 40:
        return "🟡 MID"
    return "🔴 SKIP"
 
 
# =========================
# FORMAT MESSAGE
# =========================
def format_message(pair):
    base = pair.get("baseToken") or {}
    txns = ((pair.get("txns") or {}).get("h24")) or {}
    name = base.get("name") or "Unknown"
    symbol = base.get("symbol") or "?"
    token_address = base.get("address") or "N/A"
    price = pair.get("priceUsd") or "N/A"
    liquidity = float(((pair.get("liquidity") or {}).get("usd")) or 0)
    volume_h24 = float(((pair.get("volume") or {}).get("h24")) or 0)
    volume_h1 = float(((pair.get("volume") or {}).get("h1")) or 0)
    buys = int(txns.get("buys", 0) or 0)
    sells = int(txns.get("sells", 0) or 0)
    total = buys + sells
    change_1h = float(((pair.get("priceChange") or {}).get("h1")) or 0)
    change_5m = float(((pair.get("priceChange") or {}).get("m5")) or 0)
    age = get_age_seconds(pair)
    age_text = f"{int(age // 60)} min" if age is not None else "N/A"
    score = compute_score(pair)
    signal = get_signal(score)
    url = pair.get("url") or "N/A"
 
    return (
        "🚨 SNIPER MEME COIN\n\n"
        f"Nom : {name}\n"
        f"Symbole : {symbol}\n"
        f"Prix : ${price}\n"
        f"Liquidité : ${liquidity:,.0f}\n"
        f"Volume 24h : ${volume_h24:,.0f}\n"
        f"Volume 1h : ${volume_h1:,.0f}\n"
        f"Buys 24h : {buys}\n"
        f"Sells 24h : {sells}\n"
        f"Transactions : {total}\n"
        f"Perf 5m : {change_5m}%\n"
        f"Perf 1h : {change_1h}%\n"
        f"Âge : {age_text}\n"
        f"Score : {score}/100\n"
        f"Signal : {signal}\n"
        f"Token : {token_address}\n"
        f"Lien : {url}"
    )
 
 
# =========================
# FETCH DATA
# =========================
def fetch_pairs(term):
    url = f"https://api.dexscreener.com/latest/dex/search?q={quote(term)}"
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json()
        return data.get("pairs", [])
    except Exception as e:
        print("Erreur requête:", e)
        return []
 
 
# =========================
# FILTRES
# =========================
def is_valid(pair):
    base = pair.get("baseToken") or {}
    symbol = (base.get("symbol") or "").upper().strip()
    name = (base.get("name") or "").strip()
 
    if not symbol or not name:
        return False
    if symbol in BLACKLIST_SYMBOLS:
        return False
 
    liquidity = float(((pair.get("liquidity") or {}).get("usd")) or 0)
    volume_h24 = float(((pair.get("volume") or {}).get("h24")) or 0)
    volume_h1 = float(((pair.get("volume") or {}).get("h1")) or 0)
    txns = ((pair.get("txns") or {}).get("h24")) or {}
    buys = int(txns.get("buys", 0) or 0)
    sells = int(txns.get("sells", 0) or 0)
    total = buys + sells
    change_1h = float(((pair.get("priceChange") or {}).get("h1")) or 0)
    change_5m = float(((pair.get("priceChange") or {}).get("m5")) or 0)
    age = get_age_seconds(pair)
    fdv = float(pair.get("fdv") or 0)
 
    # Liquidité / volume
    if liquidity < MIN_LIQUIDITY or liquidity > MAX_LIQUIDITY:
        return False
    if volume_h24 < MIN_VOLUME or volume_h24 > MAX_VOLUME:
        return False
    if volume_h1 < 3000:
        return False
 
    # Activité minimale
    if total < MIN_TXNS:
        return False
    if buys < MIN_BUYS:
        return False
 
    # Timing
    if change_1h < MIN_PRICE_CHANGE_1H:
        return False
    if change_1h > MAX_PRICE_CHANGE_1H:
        return False
    if change_5m < 2:
        return False
    if change_5m > 25:
        return False
    if age is not None and age > MAX_AGE_SECONDS:
        return False
 
    # Pression acheteuse
    if sells > 0:
        ratio = buys / sells
        if ratio < MIN_BUY_SELL_RATIO:
            return False
    else:
        if buys < 8:
            return False
 
    # Anti-rug simple
    if fdv > 0:
        if liquidity / fdv < 0.02:
            return False
 
    return True
 
 
# =========================
# SCAN
# =========================
def scan():
    global search_index
    cleanup_seen()
 
    term = SEARCH_TERMS[search_index % len(SEARCH_TERMS)]
    search_index += 1
 
    print(f"Recherche: {term}")
    pairs = fetch_pairs(term)
    print(f"{len(pairs)} résultats")
 
    sent = 0
    for pair in pairs[:80]:
        if sent >= MAX_ALERTS_PER_CYCLE:
            break
 
        if not is_valid(pair):
            continue
 
        base = pair.get("baseToken") or {}
        token_address = base.get("address") or ""
        if not token_address:
            continue
 
        if token_address in seen_recent:
            continue
 
        msg = format_message(pair)
        buttons = make_buttons(pair)
        tg_send(msg, buttons=buttons)
 
        seen_recent[token_address] = time.time()
        sent += 1
        print("ALERTE ENVOYÉE :", base.get("symbol") or "?")
 
    print(f"Alertes envoyées ce cycle : {sent}")
 
 
# =========================
# MAIN
# =========================
def main():
    tg_send("✅ Bot sniper whale lancé")
    while True:
        print("Scan Dexscreener...")
        try:
            scan()
        except Exception as e:
            print("Erreur boucle principale:", e)
        print(f"Pause {POLL_SECONDS} secondes...\n")
        time.sleep(POLL_SECONDS)
 
 
if __name__ == "__main__":
    main()