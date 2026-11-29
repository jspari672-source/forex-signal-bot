"""
================================================================================
ADVANCE FOREX & CRYPTO ALGO SIGNAL BOT (5-MIN CONFIRMED + NON-REPAINTING)
================================================================================
"""

import sys
import time
import math
import datetime as dt
import numpy as np
import pandas as pd
import requests
import yfinance as yf

# ============================ 1. SETTINGS (CONFIGURATION) ============================
CFG = {
    "timeframe": "5m",
    "confirm_tf": "15m",
    "scan_interval_sec": 300,
    "capital_usd": 1000.0,
    "risk_per_trade": 0.01,
    "max_leverage": 10,
    "min_adx": 25.0,
    "atr_sl_mult": 1.5,
    "rr_targets": (1.5, 2.5, 4.0),
    "session_filter": True,
    "session_utc": (7, 21),
    "telegram_token": "9019385803:AAGViyUCiSHR5QhRHzGYbfIZEkMucVkL4vo",
    "telegram_chat_id": "",  # Khali chhodein - Bot khud aapka Chat ID pakad lega!
}

# ============================ 2. ALL FOREX PAIRS, METALS & COINS ============================
ASSETS = {
    "EURUSD": {"yf": "EURUSD=X", "type": "FOREX", "pip": 0.0001, "dec": 5, "info": "Euro / US Dollar"},
    "GBPUSD": {"yf": "GBPUSD=X", "type": "FOREX", "pip": 0.0001, "dec": 5, "info": "British Pound / US Dollar"},
    "USDJPY": {"yf": "USDJPY=X", "type": "FOREX", "pip": 0.01,   "dec": 3, "info": "US Dollar / Japanese Yen"},
    "AUDUSD": {"yf": "AUDUSD=X", "type": "FOREX", "pip": 0.0001, "dec": 5, "info": "Australian Dollar / US Dollar"},
    "USDCAD": {"yf": "USDCAD=X", "type": "FOREX", "pip": 0.0001, "dec": 5, "info": "US Dollar / Canadian Dollar"},
    "USDCHF": {"yf": "USDCHF=X", "type": "FOREX", "pip": 0.0001, "dec": 5, "info": "US Dollar / Swiss Franc"},
    "NZDUSD": {"yf": "NZDUSD=X", "type": "FOREX", "pip": 0.0001, "dec": 5, "info": "New Zealand Dollar / US Dollar"},
    "EURGBP": {"yf": "EURGBP=X", "type": "FOREX", "pip": 0.0001, "dec": 5, "info": "Euro / British Pound"},
    "EURJPY": {"yf": "EURJPY=X", "type": "FOREX", "pip": 0.01,   "dec": 3, "info": "Euro / Japanese Yen"},
    "GBPJPY": {"yf": "GBPJPY=X", "type": "FOREX", "pip": 0.01,   "dec": 3, "info": "British Pound / Japanese Yen"},
    "AUDJPY": {"yf": "AUDJPY=X", "type": "FOREX", "pip": 0.01,   "dec": 3, "info": "Australian Dollar / Japanese Yen"},
    "USDINR": {"yf": "USDINR=X", "type": "INR",   "pip": 0.01,   "dec": 4, "info": "US Dollar / Indian Rupee (NSE/BSE Legal)"},
    "EURINR": {"yf": "EURINR=X", "type": "INR",   "pip": 0.01,   "dec": 4, "info": "Euro / Indian Rupee (NSE/BSE Legal)"},
    "GBPINR": {"yf": "GBPINR=X", "type": "INR",   "pip": 0.01,   "dec": 4, "info": "British Pound / Indian Rupee (NSE/BSE Legal)"},
    "JPYINR": {"yf": "JPYINR=X", "type": "INR",   "pip": 0.01,   "dec": 4, "info": "Japanese Yen / Indian Rupee (NSE/BSE Legal)"},
    "XAUUSD": {"yf": "GC=F",     "type": "METAL", "pip": 0.1,    "dec": 2, "info": "Gold / US Dollar"},
    "XAGUSD": {"yf": "SI=F",     "type": "METAL", "pip": 0.01,   "dec": 3, "info": "Silver / US Dollar"},
    "BTCUSD": {"yf": "BTC-USD",  "type": "CRYPTO","pip": 1.0,    "dec": 2, "info": "Bitcoin"},
    "ETHUSD": {"yf": "ETH-USD",  "type": "CRYPTO","pip": 0.1,    "dec": 2, "info": "Ethereum"},
    "SOLUSD": {"yf": "SOL-USD",  "type": "CRYPTO","pip": 0.01,   "dec": 2, "info": "Solana"},
    "XRPUSD": {"yf": "XRP-USD",  "type": "CRYPTO","pip": 0.0001, "dec": 4, "info": "Ripple (XRP)"},
    "BNBUSD": {"yf": "BNB-USD",  "type": "CRYPTO","pip": 0.1,    "dec": 2, "info": "Binance Coin"},
    "DOGEUSD":{"yf": "DOGE-USD", "type": "CRYPTO","pip": 0.0001, "dec": 5, "info": "Dogecoin"},
}

# ============================ 3. FOREX A-TO-Z KNOWLEDGE BASE ============================
GLOSSARY = {
    "forex": "Foreign Exchange: Duniya ka sabse bada currency market (roz ~$7.5 Trillion ka karobar).",
    "pip": "Percentage in Point: Price ki sabse chhoti unit. EURUSD mein 0.0001, JPY pairs mein 0.01.",
    "lot": "Trade ki matra. Standard Lot = 1,00,000 units, Mini = 10,000, Micro = 1,000.",
    "spread": "Buy (Ask) aur Sell (Bid) price ke beech ka antar. Yeh broker ki fees hoti hai.",
    "leverage": "Broker dwara diya gaya udhaar (jaise 1:10). Kam paise se bada trade hota hai, par risk bhi badhta hai.",
    "margin": "Trade kholne ke liye account mein zaroori minimum balance.",
    "stop loss (sl)": "Nuksan ko ek limit par rokne ka automatic order.",
    "take profit (tp)": "Profit target hit hote hi trade automatic band karne ka order.",
    "ema": "Exponential Moving Average: Price ka trend batane wala indicator.",
    "rsi": "Relative Strength Index (0-100): 70+ Overbought (mehanga), 30- Oversold (sasta).",
    "adx": "Average Directional Index: Trend kitna mazboot hai. 25 se upar = Strong Trend.",
    "atr": "Average True Range: Market mein kitni halchal (volatility) hai, SL isse set hota hai.",
    "repainting": "Jab indicator purana signal badal de. Is bot mein Sirf CLOSED candle use hoti hai, isliye signal kabhi nahi badlega.",
    "fema / rbi": "India mein forex trading ke kanoon. Sirf SEBI/RBI authorized brokers par INR pairs legal hain.",
}

INDIA_RULES = """
=== INDIA KE LIYE ZAROORI FOREX NIYAM (RBI / FEMA) ===
1. Resident Indian ke liye kisi bhi offshore/international app (OctaFX, Exness, XM, ya random MT4/MT5 brokers)
   par forex trade karna FEMA act ke tahat GAIR-KANOONI (illegal) hai.
2. India mein sirf SEBI-registered brokers (Zerodha, Angel One, Upstox, Dhan) ke zariye NSE/BSE par
   USDINR, EURINR, GBPINR, aur JPYINR mein hi legally trade kiya ja sakta hai.
3. Crypto ke liye India mein FIU-registered exchanges (CoinDCX, CoinSwitch, ZebPay) ka hi upyog karein.
"""

SAFETY_RULES = """
=== TRADING SAFETY RULES ===
1. Duniya ka koi bhi bot 100% accurate nahi hota. Har trade mein Stop-Loss (SL) zaroor lagayein.
2. Ek trade mein apne total paise ka 1% se zyada risk kabhi na lein.
3. Bade news (US NFP, FOMC, CPI, RBI Policy) ke waqt 30 minute pehle aur baad trade na karein.
4. Pehle kam se kam 15 din Paper Trading / Demo par iske signals test karein.
"""

# ============================ 4. AUTO CHAT-ID & TELEGRAM ALERT ============================
def get_chat_id(token):
    if CFG["telegram_chat_id"].strip():
        return CFG["telegram_chat_id"].strip()
    try:
        r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=10).json()
        for item in reversed(r.get("result", [])):
            msg = item.get("message") or item.get("edited_message") or {}
            chat = msg.get("chat", {})
            if "id" in chat:
                CFG["telegram_chat_id"] = str(chat["id"])
                return str(chat["id"])
    except Exception:
        pass
    return ""

def send_telegram(msg):
    print("\n" + msg + "\n")
    token = CFG["telegram_token"].strip()
    chat_id = get_chat_id(token)
    if not token or not chat_id:
        print("Telegram par @jspari672_forex_bot ko ek baar Start ya Hi bhejein taaki Chat ID connect ho sake.")
        return
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        requests.post(url, json={"chat_id": chat_id, "text": msg, "parse_mode": "HTML"}, timeout=10)
    except Exception as e:
        print(f"Telegram Error: {e}")

# ============================ 5. DATA & TECHNICAL INDICATORS ============================
def fetch_data(yf_symbol, interval="5m", period="5d"):
    try:
        df = yf.download(yf_symbol, period=period, interval=interval, progress=False, auto_adjust=True)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].dropna()
        if df.index.tz is not None:
            df.index = df.index.tz_convert("UTC").tz_localize(None)
        return df.iloc[:-1].copy()
    except Exception:
        return None

def add_indicators(df):
    c = df["close"]
    df["ema9"] = c.ewm(span=9, adjust=False).mean()
    df["ema21"] = c.ewm(span=21, adjust=False).mean()
    df["ema50"] = c.ewm(span=50, adjust=False).mean()
    df["ema200"] = c.ewm(span=200, adjust=False).mean()

    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    df["rsi"] = 100 - (100 / (1 + gain / loss.replace(0, np.nan)))

    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_sig"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_sig"]

    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - c.shift()).abs(),
        (df["low"] - c.shift()).abs()
    ], axis=1).max(axis=1)
    df["atr"] = tr.ewm(alpha=1/14, adjust=False).mean()

    up = df["high"].diff()
    dn = -df["low"].diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    pdi = 100 * pdm.ewm(alpha=1/14, adjust=False).mean() / df["atr"]
    mdi = 100 * mdm.ewm(alpha=1/14, adjust=False).mean() / df["atr"]
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    df["adx"] = dx.ewm(alpha=1/14, adjust=False).mean()

    return df

# ============================ 6. STRICT 4-LAYER SIGNAL ENGINE ============================
def analyze_pair(symbol, meta):
    df_htf = fetch_data(meta["yf"], interval=CFG["confirm_tf"], period="10d")
    if df_htf is None or len(df_htf) < 60:
        return None
    df_htf = add_indicators(df_htf)
    htf_last = df_htf.iloc[-1]

    htf_bull = htf_last["close"] > htf_last["ema50"] and htf_last["ema21"] > htf_last["ema50"]
    htf_bear = htf_last["close"] < htf_last["ema50"] and htf_last["ema21"] < htf_last["ema50"]

    if not htf_bull and not htf_bear:
        return None

    df = fetch_data(meta["yf"], interval=CFG["timeframe"], period="5d")
    if df is None or len(df) < 60:
        return None
    df = add_indicators(df)
    curr = df.iloc[-1]
    prev = df.iloc[-2]

    if pd.isna(curr["adx"]) or curr["adx"] < CFG["min_adx"]:
        return None

    direction = None
    reasons = []

    if (
        htf_bull
        and curr["close"] > curr["ema9"] > curr["ema21"] > curr["ema50"]
        and 52 <= curr["rsi"] <= 68
        and curr["macd_hist"] > 0 and curr["macd_hist"] > prev["macd_hist"]
        and curr["close"] > curr["open"]
    ):
        direction = "BUY"
        reasons = [
            "15m & 5m dono Bullish Uptrend (EMA Alignment)",
            f"Strong Trend ADX ({curr['adx']:.1f} > 25)",
            f"RSI Healthy Momentum ({curr['rsi']:.1f})",
            "MACD Histogram Rising"
        ]

    elif (
        htf_bear
        and curr["close"] < curr["ema9"] < curr["ema21"] < curr["ema50"]
        and 32 <= curr["rsi"] <= 48
        and curr["macd_hist"] < 0 and curr["macd_hist"] < prev["macd_hist"]
        and curr["close"] < curr["open"]
    ):
        direction = "SELL"
        reasons = [
            "15m & 5m dono Bearish Downtrend (EMA Alignment)",
            f"Strong Trend ADX ({curr['adx']:.1f} > 25)",
            f"RSI Bearish Momentum ({curr['rsi']:.1f})",
            "MACD Histogram Falling"
        ]

    if not direction:
        return None

    dec = meta["dec"]
    entry = round(float(curr["close"]), dec)
    sl_dist = float(curr["atr"]) * CFG["atr_sl_mult"]
    r1, r2, r3 = CFG["rr_targets"]

    if direction == "BUY":
        sl = round(entry - sl_dist, dec)
        t1 = round(entry + sl_dist * r1, dec)
        t2 = round(entry + sl_dist * r2, dec)
        t3 = round(entry + sl_dist * r3, dec)
    else:
        sl = round(entry + sl_dist, dec)
        t1 = round(entry - sl_dist * r1, dec)
        t2 = round(entry - sl_dist * r2, dec)
        t3 = round(entry - sl_dist * r3, dec)

    sl_pips = round(sl_dist / meta["pip"], 1)
    candle_time_ist = (curr.name + pd.Timedelta(hours=5, minutes=30)).strftime("%d-%b %H:%M IST")

    return {
        "symbol": symbol,
        "type": meta["type"],
        "direction": direction,
        "time_ist": candle_time_ist,
        "candle_id": str(curr.name),
        "entry": entry,
        "sl": sl,
        "sl_pips": sl_pips,
        "t1": t1,
        "t2": t2,
        "t3": t3,
        "adx": round(float(curr["adx"]), 1),
        "rsi": round(float(curr["rsi"]), 1),
        "reasons": reasons
    }

def format_signal(sig):
    emoji = "🟢" if sig["direction"] == "BUY" else "🔴"
    return (
        f"{emoji} <b>CONFIRMED {sig['direction']} SIGNAL: {sig['symbol']}</b> ({sig['type']})\n"
        f"⏰ Candle Time: {sig['time_ist']} (Closed & Locked)\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 <b>Entry:</b> {sig['entry']}\n"
        f"🛑 <b>Stop-Loss:</b> {sig['sl']} ({sig['sl_pips']} pips)\n"
        f"✅ <b>Target 1:</b> {sig['t1']}\n"
        f"✅ <b>Target 2:</b> {sig['t2']}\n"
        f"✅ <b>Target 3:</b> {sig['t3']}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 <b>Confirmations:</b>\n"
        + "\n".join([f"  • {r}" for r in sig["reasons"]])
    )

# ============================ 7. MAIN BOT LOOP & CLI ============================
def is_market_open(asset_type):
    now_utc = dt.datetime.now(dt.timezone.utc)
    if asset_type == "CRYPTO":
        return True
    if now_utc.weekday() == 5:
        return False
    if now_utc.weekday() == 6 and now_utc.hour < 22:
        return False
    if asset_type == "INR":
        return 3 <= now_utc.hour <= 11
    if CFG["session_filter"]:
        start_h, end_h = CFG["session_utc"]
        return start_h <= now_utc.hour < end_h
    return True

def run_scanner(once=False):
    sent_signals = set()
    print(f"🚀 Algo Scanner Started | Timeframe: {CFG['timeframe']} | Confirm: {CFG['confirm_tf']}")
    while True:
        now_ist = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).strftime("%H:%M:%S IST")
        print(f"\n[{now_ist}] Scanning {len(ASSETS)} pairs & coins...")
        found = 0
        for sym, meta in ASSETS.items():
            if not is_market_open(meta["type"]):
                continue
            sig = analyze_pair(sym, meta)
            if sig:
                unique_key = f"{sym}_{sig['candle_id']}"
                if unique_key not in sent_signals:
                    sent_signals.add(unique_key)
                    send_telegram(format_signal(sig))
                    found += 1
        if found == 0:
            print("Koi 100% strict confirmation wala signal abhi nahi mila (Fake setups skipped).")
        if once:
            break
        time.sleep(CFG["scan_interval_sec"])

if __name__ == "__main__":
    cmd = sys.argv[1].lower() if len(sys.argv) > 1 else "test"
    if cmd == "run":
        run_scanner(once=False)
    elif cmd == "test":
        run_scanner(once=True)
    elif cmd == "learn":
        for k, v in GLOSSARY.items():
            print(f"• {k.upper()}: {v}")
    elif cmd == "pairs":
        for k, v in ASSETS.items():
            print(f"• {k:<8} [{v['type']:<6}] : {v['info']}")
    elif cmd == "india":
        print(INDIA_RULES)
    elif cmd == "rules":
        print(SAFETY_RULES)
    else:
        run_scanner(once=True)
if __name__ == "__main__":
    send_telegram("✅ <b>Bot Connected!</b> Market scan ho raha hai...")
    cmd = sys.argv[1].lower() if len(sys.argv) > 1 else "test"
    if cmd == "run":
        run_scanner(once=False)
    elif cmd == "test":
        run_scanner(once=True)
    elif cmd == "learn":
        for k, v in GLOSSARY.items():
            print(f"• {k.upper()}: {v}")
    elif cmd == "pairs":
        for k, v in ASSETS.items():
            print(f"• {k:<8} [{v['type']:<6}] : {v['info']}")
    elif cmd == "india":
        print(INDIA_RULES)
    elif cmd == "rules":
        print(SAFETY_RULES)
    else:
        run_scanner(once=True)
