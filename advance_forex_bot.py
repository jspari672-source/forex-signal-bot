import sys
import datetime as dt
import numpy as np
import pandas as pd
import requests
import yfinance as yf

CFG = {
    "timeframe": "5m",
    "confirm_tf": "15m",
    "min_adx": 20.0,
    "atr_sl_mult": 1.5,
    "rr_targets": (1.5, 2.5, 4.0),
    "session_filter": False,
    "telegram_token": "9019385803:AAGViyUCiSHR5QhRHzGYbfIZEkMucVkL4vo",
    "telegram_chat_id": "8614440597",
}

ASSETS = {
    "EURUSD": {"yf": "EURUSD=X", "type": "FOREX", "pip": 0.0001, "dec": 5},
    "GBPUSD": {"yf": "GBPUSD=X", "type": "FOREX", "pip": 0.0001, "dec": 5},
    "USDJPY": {"yf": "USDJPY=X", "type": "FOREX", "pip": 0.01,   "dec": 3},
    "AUDUSD": {"yf": "AUDUSD=X", "type": "FOREX", "pip": 0.0001, "dec": 5},
    "USDCAD": {"yf": "USDCAD=X", "type": "FOREX", "pip": 0.0001, "dec": 5},
    "USDCHF": {"yf": "USDCHF=X", "type": "FOREX", "pip": 0.0001, "dec": 5},
    "NZDUSD": {"yf": "NZDUSD=X", "type": "FOREX", "pip": 0.0001, "dec": 5},
    "EURGBP": {"yf": "EURGBP=X", "type": "FOREX", "pip": 0.0001, "dec": 5},
    "EURJPY": {"yf": "EURJPY=X", "type": "FOREX", "pip": 0.01,   "dec": 3},
    "GBPJPY": {"yf": "GBPJPY=X", "type": "FOREX", "pip": 0.01,   "dec": 3},
    "AUDJPY": {"yf": "AUDJPY=X", "type": "FOREX", "pip": 0.01,   "dec": 3},
    "USDINR": {"yf": "USDINR=X", "type": "INR",   "pip": 0.01,   "dec": 4},
    "EURINR": {"yf": "EURINR=X", "type": "INR",   "pip": 0.01,   "dec": 4},
    "GBPINR": {"yf": "GBPINR=X", "type": "INR",   "pip": 0.01,   "dec": 4},
    "JPYINR": {"yf": "JPYINR=X", "type": "INR",   "pip": 0.01,   "dec": 4},
    "XAUUSD": {"yf": "GC=F",     "type": "METAL", "pip": 0.1,    "dec": 2},
    "XAGUSD": {"yf": "SI=F",     "type": "METAL", "pip": 0.01,   "dec": 3},
    "BTCUSD": {"yf": "BTC-USD",  "type": "CRYPTO","pip": 1.0,    "dec": 2},
    "ETHUSD": {"yf": "ETH-USD",  "type": "CRYPTO","pip": 0.1,    "dec": 2},
    "SOLUSD": {"yf": "SOL-USD",  "type": "CRYPTO","pip": 0.01,   "dec": 2},
    "XRPUSD": {"yf": "XRP-USD",  "type": "CRYPTO","pip": 0.0001, "dec": 4},
    "BNBUSD": {"yf": "BNB-USD",  "type": "CRYPTO","pip": 0.1,    "dec": 2},
    "DOGEUSD":{"yf": "DOGE-USD", "type": "CRYPTO","pip": 0.0001, "dec": 5},
}

def send_telegram(msg):
    print(msg)
    url = f"https://api.telegram.org/bot{CFG['telegram_token']}/sendMessage"
    try:
        requests.post(url, json={"chat_id": CFG["telegram_chat_id"], "text": msg, "parse_mode": "HTML"}, timeout=10)
    except Exception as e:
        print("Telegram Error:", e)

def fetch_data(yf_symbol, interval="5m", period="5d"):
    try:
        df = yf.download(yf_symbol, period=period, interval=interval, progress=False, auto_adjust=True)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna()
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

    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    df["rsi"] = 100 - (100 / (1 + gain / loss.replace(0, np.nan)))

    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    df["macd_hist"] = (ema12 - ema26) - (ema12 - ema26).ewm(span=9, adjust=False).mean()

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

def analyze_pair(symbol, meta):
    df_htf = fetch_data(meta["yf"], interval=CFG["confirm_tf"], period="10d")
    if df_htf is None or len(df_htf) < 60:
        return None
    df_htf = add_indicators(df_htf)
    htf = df_htf.iloc[-1]

    htf_bull = htf["close"] > htf["ema50"] and htf["ema21"] > htf["ema50"]
    htf_bear = htf["close"] < htf["ema50"] and htf["ema21"] < htf["ema50"]
    if not htf_bull and not htf_bear:
        return None

    df = fetch_data(meta["yf"], interval=CFG["timeframe"], period="5d")
    if df is None or len(df) < 60:
        return None
    df = add_indicators(df)
    curr, prev = df.iloc[-1], df.iloc[-2]

    if pd.isna(curr["adx"]) or curr["adx"] < CFG["min_adx"]:
        return None

    direction = None
    if (htf_bull and curr["close"] > curr["ema9"] > curr["ema21"] > curr["ema50"]
        and 50 <= curr["rsi"] <= 70 and curr["macd_hist"] > 0 and curr["macd_hist"] > prev["macd_hist"]
        and curr["close"] > curr["open"]):
        direction = "BUY"
    elif (htf_bear and curr["close"] < curr["ema9"] < curr["ema21"] < curr["ema50"]
          and 30 <= curr["rsi"] <= 50 and curr["macd_hist"] < 0 and curr["macd_hist"] < prev["macd_hist"]
          and curr["close"] < curr["open"]):
        direction = "SELL"

    if not direction:
        return None

    dec = meta["dec"]
    entry = round(float(curr["close"]), dec)
    sl_dist = float(curr["atr"]) * CFG["atr_sl_mult"]
    r1, r2, r3 = CFG["rr_targets"]

    if direction == "BUY":
        sl, t1, t2, t3 = round(entry - sl_dist, dec), round(entry + sl_dist * r1, dec), round(entry + sl_dist * r2, dec), round(entry + sl_dist * r3, dec)
    else:
        sl, t1, t2, t3 = round(entry + sl_dist, dec), round(entry - sl_dist * r1, dec), round(entry - sl_dist * r2, dec), round(entry - sl_dist * r3, dec)

    time_ist = (curr.name + pd.Timedelta(hours=5, minutes=30)).strftime("%d-%b %H:%M IST")
    emoji = "🟢" if direction == "BUY" else "🔴"
    return (
        f"{emoji} <b>CONFIRMED {direction}: {symbol}</b> ({meta['type']})\n"
        f"⏰ {time_ist} (Closed Candle)\n"
        f"🎯 <b>Entry:</b> {entry}\n"
        f"🛑 <b>SL:</b> {sl} ({round(sl_dist / meta['pip'], 1)} pips)\n"
        f"✅ <b>T1:</b> {t1} | <b>T2:</b> {t2} | <b>T3:</b> {t3}\n"
        f"📊 ADX: {curr['adx']:.1f} | RSI: {curr['rsi']:.1f}"
    )

def is_market_open(asset_type):
    now_utc = dt.datetime.now(dt.timezone.utc)
    if asset_type == "CRYPTO":
        return True
    if now_utc.weekday() == 5 or (now_utc.weekday() == 6 and now_utc.hour < 22):
        return False
    if asset_type == "INR":
        return 3 <= now_utc.hour <= 11
    return True

def run_scanner():
    found = 0
    for sym, meta in ASSETS.items():
        if not is_market_open(meta["type"]):
            continue
        msg = analyze_pair(sym, meta)
        if msg:
            send_telegram(msg)
            found += 1
    if found == 0:
        print("No confirmed signal right now.")

if __name__ == "__main__":
    run_scanner()
