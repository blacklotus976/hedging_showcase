# ws_ticker_simple.py
# Streams Binance European Options @ticker events via a single connection.
# Auto-batches subscriptions to avoid 1008 "payload too long" disconnects.
# Requirements: pip install aiohttp pandas websockets

import asyncio, json, os, aiohttp, websockets, pandas as pd
from datetime import datetime, timezone

ASSETS = ["BTC", "ETH", "SOL", "DOGE", "BNB"]
REST_BASE = "https://eapi.binance.com"
WS_URL = "wss://nbstream.binance.com/eoptions/ws"
OUTPUT = "ws_ticker_simple.csv"

MAX_BATCH = 200      # number of tickers to subscribe per message
BATCH_SIZE = 500     # rows before writing to disk

rows = []

def utc_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

async def write_if_needed(force=False):
    global rows
    if len(rows) >= BATCH_SIZE or (force and rows):
        try:
            df = pd.DataFrame(rows)
            header = not os.path.exists(OUTPUT)
            df.to_csv(OUTPUT, mode="a", index=False, header=header)
            print(f"💾 wrote {len(rows)} rows → {OUTPUT} @ {utc_iso()}")
            rows = []
        except Exception as e:
            print(f"⚠️ write error: {e}")

def parse_symbol(symbol):
    try:
        base, yymmdd, strike, cp = symbol.split("-")
        expiry = f"20{yymmdd[:2]}-{yymmdd[2:4]}-{yymmdd[4:]}"
        side = "CALL" if cp.upper() == "C" else "PUT"
        return base, expiry, float(strike), side
    except Exception:
        return None, None, None, None

async def get_all_tickers():
    """Collect all option symbols for all assets."""
    all_symbols = []
    async with aiohttp.ClientSession() as s:
        for asset in ASSETS:
            try:
                url = f"{REST_BASE}/eapi/v1/exchangeInfo"
                async with s.get(url, timeout=20) as r:
                    data = await r.json()
                    syms = [x["symbol"] for x in data["optionSymbols"]
                            if x["underlying"] == f"{asset}USDT"]
                    print(f"🧩 {asset}: {len(syms)} option tickers")
                    all_symbols.extend(syms)
            except Exception as e:
                print(f"⚠️ failed to load {asset}: {e}")
            await asyncio.sleep(0.5)
    return all_symbols

async def ws_consumer(symbols):
    """Single persistent WS connection for all tickers."""
    reconnects = 0
    while True:
        try:
            async with websockets.connect(WS_URL, ping_interval=300) as ws:
                reconnects += 1
                print(f"✅ Connected to Binance WS ({len(symbols)} symbols) [{reconnects}] @ {utc_iso()}")

                # Subscribe in batches
                for i in range(0, len(symbols), MAX_BATCH):
                    batch = [f"{s.lower()}@ticker" for s in symbols[i:i+MAX_BATCH]]
                    payload = {"method": "SUBSCRIBE", "params": batch, "id": i//MAX_BATCH + 1}
                    await ws.send(json.dumps(payload))
                    await asyncio.sleep(0.3)  # small delay between subscription packets
                print(f"📡 Subscribed to {len(symbols)} tickers in {ceil(len(symbols)/MAX_BATCH)} batches")

                async for msg in ws:
                    try:
                        data = json.loads(msg)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(data, dict) and "result" in data:
                        continue
                    if not isinstance(data, dict) or data.get("e") != "24hrTicker":
                        continue

                    s = data.get("s")
                    b, e, k, side = parse_symbol(s)
                    if not b:
                        continue
                    now = utc_iso()
                    rows.append({
                        "timestamp": now,
                        "symbol": s,
                        "underlying": b,
                        "expiry": e,
                        "strikePrice": k,
                        "side": side,
                        "lastPrice": data.get("c"),
                        "priceChange": data.get("p"),
                        "priceChangePercent": data.get("P"),
                        "volume": data.get("v"),
                        "quoteVolume": data.get("q"),
                        "openInterest": data.get("oi"),
                    })
                    await write_if_needed()

        except Exception as e:
            print(f"⚠️ WS error, reconnecting in 5s: {e}")
            await write_if_needed(force=True)
            await asyncio.sleep(5)

async def main():
    print(f"🚀 Starting Binance Ticker Streamer @ {utc_iso()}")
    symbols = await get_all_tickers()
    print(f"📊 Total symbols: {len(symbols)}")
    await ws_consumer(symbols)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 stopped manually.")
