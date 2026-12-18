import os
import time
import requests
import yfinance as yf
import pandas as pd
from flask import Flask
import threading

app = Flask(__name__)
@app.route('/')
def home():
    return "Bot is running!"
def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port, use_reloader=False)
threading.Thread(target=run_web, daemon=True).start()

TELEGRAM_TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

PAIRS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X"
}

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": msg})

def is_pinbar(o, h, l, c, is_bullish):
    body = abs(c - o) or 0.00001
    if is_bullish:
        return (min(o, c) - l) > body * 2 and (h - max(o, c)) < body
    else:
        return (h - max(o, c)) > body * 2 and (min(o, c) - l) < body

def is_engulfing(po, pc, o, c, is_bullish):
    if is_bullish:
        return pc < po and c > o and c > po and o < pc
    else:
        return pc > po and c < o and c < po and o > pc

print("Bot chalu - 3 Pairs...")
last_signal = {}

while True:
    for name, symbol in PAIRS.items():
        try:
            df = yf.download(symbol, period="1d", interval="5m")
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            if len(df) < 50:
                continue
            opens = df['Open'].astype(float).tolist()
            highs = df['High'].astype(float).tolist()
            lows = df['Low'].astype(float).tolist()
            closes = df['Close'].astype(float).tolist()
            recent_high = max(highs[-40:-5])
            recent_low = min(lows[-40:-5])
            o, h, l, c = opens[-1], highs[-1], lows[-1], closes[-1]
            prev_o, prev_c = opens[-2], closes[-2]
            signal = None
            if time.time() - last_signal.get(name, 0) > 300:
                if h > recent_high and c < recent_high:
                    if is_pinbar(o, h, l, c, False) or is_engulfing(prev_o, prev_c, o, c, False):
                        signal = f"DOWN SIGNAL: {name} DOWN\nPrice: {c:.5f}"
                elif l < recent_low and c > recent_low:
                    if is_pinbar(o, h, l, c, True) or is_engulfing(prev_o, prev_c, o, c, True):
                        signal = f"UP SIGNAL: {name} UP\nPrice: {c:.5f}"
                if signal:
                    send_telegram(signal)
                    last_signal[name] = time.time()
            print(f"{name} Price: {c:.5f}")
        except Exception as e:
            print(f"Error {name}:", e)
    time.sleep(60)
