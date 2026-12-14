# requirements:
#   pip install websockets aiohttp pandas py_vollib

import asyncio
import json
from datetime import datetime, timezone
from math import ceil

import aiohttp
import websockets
import pandas as pd


WS_URL = "wss://nbstream.binance.com/eoptions/ws"   # European Options WS
REST_BASE = "https://eapi.binance.com"              # European Options REST
ASSETS = ["BTC", "ETH", "SOL", "DOGE", "BNB"]

OUTPUT_CSV = "options_live_data.csv"
WRITE_BATCH = 500           # write to CSV every N rows
IV_REFRESH_SEC = 60         # how often to refresh IV/Greeks cache via REST
REST_CONCURRENCY = 5        # REST parallelism cap
REST_DELAY_BETWEEN_REQ = 0  # extra pacing if needed (seconds)
REQUESTS_PER_MIN_LIMIT = 400

# ---- in-memory state ----
rows_buffer = []            # rows waiting to write
last_iv_greeks = {}         # symbol -> dict with iv/greeks/riskFreeInterest/expiry/strike/side
seen_symbols = set()        # grows as WS reveals symbols
lock = asyncio.Lock()

def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def parse_symbol_parts(symbol: str):
    # e.g. BTC-251226-115000-C
    base, yymmdd, strike, cp = symbol.split("-")
    return base, yymmdd, float(strike), cp

def yearfrac(yymmdd: str) -> float:
    expiry = datetime.strptime(yymmdd, "%y%m%d").replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    t = (expiry - now).days / 365.0
    return max(t, 0.001)

async def write_buffer_if_needed():
    global rows_buffer
    if len(rows_buffer) >= WRITE_BATCH:
        df = pd.DataFrame(rows_buffer)
        header = False
        try:
            # if file doesn't exist yet, write header
            with open(OUTPUT_CSV, "r"):
                pass
        except FileNotFoundError:
            header = True
        df.to_csv(OUTPUT_CSV, mode="a", header=header, index=False)
        print(f"💾 wrote {len(rows_buffer)} rows at {utc_iso()}")
        rows_buffer = []

async def fetch_mark_for_symbol(session: aiohttp.ClientSession, symbol: str) -> dict | None:
    # REST: /eapi/v1/mark?symbol=...
    url = f"{REST_BASE}/eapi/v1/mark"
    params = {"symbol": symbol}
    try:
        async with session.get(url, params=params, timeout=10) as resp:
            if resp.status != 200:
                text = await resp.text()
                print(f"REST {symbol} {resp.status}: {text[:160]}")
                return None
            data = await resp.json()
            if isinstance(data, list) and data:
                data = data[0]
            return data
    except Exception as e:
        print(f"REST error {symbol}: {e}")
        return None

async def refresh_iv_greeks_loop():
    """
    Periodically refresh all official Binance Greeks & IVs via /eapi/v1/ticker.
    Each call returns all options for one underlying — 5 calls total.
    Runs every 10 seconds, handles bans gracefully.
    """
    global last_iv_greeks
    await asyncio.sleep(3)

    REFRESH_INTERVAL = 10      # seconds
    MAX_CONSEC_ERRORS = 5
    error_streak = 0


    while True:
        now_ts = utc_iso()
        try:
            async with aiohttp.ClientSession() as session:
                for asset in ASSETS:
                    url = f"{REST_BASE}/eapi/v1/ticker"
                    params = {"underlying": f"{asset}USDT"}
                    try:
                        async with session.get(url, params=params, timeout=15) as resp:
                            if resp.status == 418:  # banned
                                text = await resp.text()
                                if "banned" in text:
                                    REFRESH_INTERVAL = 60
                                else:
                                    REFRESH_INTERVAL = 10

                                print(f"🚫 {asset} banned: {text[:120]}")
                                await asyncio.sleep(60)   # cool-down
                                continue
                            if resp.status == 429:  # rate-limited
                                text = await resp.text()
                                print(f"⚠️  {asset} rate-limit: {text[:120]}")
                                await asyncio.sleep(30)
                                continue
                            if resp.status != 200:
                                text = await resp.text()
                                print(f"REST {asset} {resp.status}: {text[:120]}")
                                continue

                            data = await resp.json()
                            if not isinstance(data, list):
                                continue

                            count = 0
                            for d in data:
                                sym = d.get("symbol")
                                if not sym:
                                    continue
                                seen_symbols.add(sym)
                                last_iv_greeks[sym] = {
                                    "timestamp_rest": now_ts,
                                    "markPrice_rest": float(d.get("markPrice", 0) or 0),
                                    "bidIV": float(d.get("bidIV", 0) or 0),
                                    "askIV": float(d.get("askIV", 0) or 0),
                                    "markIV": float(d.get("markIV", 0) or 0),
                                    "delta": float(d.get("delta", 0) or 0),
                                    "gamma": float(d.get("gamma", 0) or 0),
                                    "vega": float(d.get("vega", 0) or 0),
                                    "theta": float(d.get("theta", 0) or 0),
                                    "rho": float(d.get("rho", 0) or 0),
                                    "riskFreeInterest": float(d.get("riskFreeInterest", 0) or 0),
                                }
                                count += 1

                            print(f"✅ Refreshed {count} {asset} options at {now_ts}")

                    except asyncio.TimeoutError:
                        print(f"⏳ Timeout fetching {asset}")
                    except Exception as e:
                        print(f"REST {asset} error: {type(e).__name__}: {e}")

            error_streak = 0

        except Exception as e:
            error_streak += 1
            print(f"❌ refresh_iv_greeks_loop outer error {type(e).__name__}: {e}")
            if error_streak > MAX_CONSEC_ERRORS:
                print("⚠️  Too many consecutive errors, pausing 60 s")
                await asyncio.sleep(60)
                error_streak = 0

        await asyncio.sleep(REFRESH_INTERVAL)




async def ws_consumer():
    """
    Connect once; subscribe to <ASSET>@markPrice for each asset.
    Each WS message is an array of { e, E, s, mp } for that underlying.
    We enrich using cached IV/Greeks from REST and write rows.
    """
    global rows_buffer
    subscribe_payload = {
        "method": "SUBSCRIBE",
        "params": [f"{a}@markPrice" for a in ASSETS],
        "id": 1,
    }

    while True:
        try:
            async with websockets.connect(WS_URL, ping_interval=300) as ws:
                print("✅ WS connected", utc_iso())
                await ws.send(json.dumps(subscribe_payload))
                print("📡 Subscribed to:", ", ".join(ASSETS))

                # ensure CSV header exists
                # ensure CSV header exists
                header_cols = [
                    "timestamp", "symbol", "underlying", "expiry", "strikePrice", "side",
                    "markPrice",
                    "bidIV", "askIV", "markIV", "delta", "gamma", "vega", "theta", "rho", "riskFreeInterest"
                ]
                try:
                    with open(OUTPUT_CSV, "r"):
                        pass
                except FileNotFoundError:
                    pd.DataFrame(columns=header_cols).to_csv(OUTPUT_CSV, index=False)

                async for raw in ws:
                    # Combined payload style for option markPrice is an array of dicts
                    try:
                        payload = json.loads(raw)
                    except json.JSONDecodeError:
                        continue

                    # Some messages are ack ({"result":null,"id":1}); skip
                    if isinstance(payload, dict) and "result" in payload:
                        continue

                    if not isinstance(payload, list):
                        # defensive: some servers wrap as {"stream":..., "data":[...]}
                        if isinstance(payload, dict) and "data" in payload and isinstance(payload["data"], list):
                            payload = payload["data"]
                        else:
                            continue

                    now = utc_iso()
                    for item in payload:
                        if item.get("e") != "markPrice":
                            continue
                        symbol = item.get("s")
                        mp_str = item.get("mp")
                        if not symbol or mp_str is None:
                            continue

                        seen_symbols.add(symbol)
                        mark_price = float(mp_str)

                        base, yymmdd, K, cp = parse_symbol_parts(symbol)
                        side = "CALL" if cp.upper() == "C" else "PUT"

                        # enrich with latest cached iv/greeks
                        cached = last_iv_greeks.get(symbol, {})
                        print(f'🔔 {now} got greeks: {cached}')

                        row = {
                            "timestamp": now,
                            "symbol": symbol,
                            "underlying": base,
                            "expiry": f"20{yymmdd[:2]}-{yymmdd[2:4]}-{yymmdd[4:]}",
                            "strikePrice": K,
                            "side": side,
                            "markPrice": mark_price,
                            "bidIV": cached.get("bidIV"),
                            "askIV": cached.get("askIV"),
                            "markIV": cached.get("markIV"),
                            "delta": cached.get("delta"),
                            "gamma": cached.get("gamma"),
                            "vega": cached.get("vega"),
                            "theta": cached.get("theta"),
                            "rho": cached.get("rho"),
                            "riskFreeInterest": cached.get("riskFreeInterest"),
                        }

                        rows_buffer.append(row)

                    # write occasionally
                    await write_buffer_if_needed()

        except Exception as e:
            print("WS error, reconnecting in 5s:", e)
            await asyncio.sleep(5)

async def main():
    # kick off two tasks: WS consumer + periodic REST refresher
    await asyncio.gather(
        ws_consumer(),
        refresh_iv_greeks_loop(),
    )

if __name__ == "__main__":
    asyncio.run(main())
