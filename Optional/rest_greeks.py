# rest_greeks.py
# Collects IV + Greeks for all Binance European Options, safely throttled & fault-tolerant.
# Requires: pip install aiohttp pandas

import aiohttp
import asyncio
import pandas as pd
from datetime import datetime, timezone
import os
import traceback

ASSETS = ["BTC", "ETH", "SOL", "DOGE", "BNB"]
BASE = "https://eapi.binance.com"
OUTFILE = "greeks_snapshot.csv"

# Throttling parameters
SAFE_GAP = 12      # seconds between asset requests -> ~5 per min total
CYCLE_DELAY = 60   # seconds between full snapshot cycles

def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

async def fetch_greeks(session: aiohttp.ClientSession, asset: str):
    """Fetch Greeks snapshot for all options of one asset (e.g., BTC)."""
    url = f"{BASE}/eapi/v1/mark"
    params = {"underlying": f"{asset}USDT"}

    try:
        async with session.get(url, params=params, timeout=20) as resp:
            if resp.status != 200:
                txt = await resp.text()
                print(f"⚠️ {asset} {resp.status}: {txt[:160]}")
                return []
            try:
                data = await resp.json()
            except Exception:
                txt = await resp.text()
                print(f"⚠️ {asset}: invalid JSON response {txt[:200]}")
                return []
    except asyncio.TimeoutError:
        print(f"⏱️ {asset}: request timed out")
        return []
    except aiohttp.ClientError as e:
        print(f"🌐 {asset}: network error {type(e).__name__} - {e}")
        return []
    except Exception as e:
        print(f"❌ {asset}: unexpected error {type(e).__name__} - {e}")
        traceback.print_exc()
        return []

    if not isinstance(data, list):
        print(f"⚠️ {asset}: unexpected payload type {type(data)}")
        return []

    now = utc_iso()
    out = []
    for d in data:
        try:
            out.append({
                "timestamp": now,
                "underlying": d.get("underlying") or asset,
                "symbol": d.get("symbol"),
                "markPrice": d.get("markPrice"),
                "bidIV": d.get("bidIV"),
                "askIV": d.get("askIV"),
                "markIV": d.get("markIV"),
                "delta": d.get("delta"),
                "gamma": d.get("gamma"),
                "vega": d.get("vega"),
                "theta": d.get("theta"),
                "rho": d.get("rho") if d.get("rho") is not None else "undefined",
                "riskFreeInterest": d.get("riskFreeInterest"),
            })
        except Exception as e:
            print(f"⚠️ {asset}: error parsing record: {e}")
            continue

    print(f"✅ {asset}: {len(out)} contracts @ {now}")
    return out


async def write_snapshot(rows: list):
    """Safely write collected data to CSV."""
    if not rows:
        return
    try:
        df = pd.DataFrame(rows)
        os.makedirs(os.path.dirname(OUTFILE) or ".", exist_ok=True)
        header = not os.path.exists(OUTFILE)
        df.to_csv(OUTFILE, mode="a", index=False, header=header)
        print(f"💾 Wrote {len(df)} rows → {OUTFILE} @ {utc_iso()}")
    except Exception as e:
        print(f"⚠️ Write error: {e}")
        traceback.print_exc()


async def main():
    print(f"🚀 Starting Greek snapshot collector @ {utc_iso()}")
    os.makedirs(os.path.dirname(OUTFILE) or ".", exist_ok=True)

    async with aiohttp.ClientSession() as session:
        while True:
            try:
                all_rows = []
                for asset in ASSETS:
                    try:
                        rows = await fetch_greeks(session, asset)
                        all_rows.extend(rows)
                    except Exception as e:
                        print(f"⚠️ Error during fetch for {asset}: {e}")
                    await asyncio.sleep(SAFE_GAP)  # safe pacing

                await write_snapshot(all_rows)
                await asyncio.sleep(CYCLE_DELAY)

            except asyncio.CancelledError:
                print("🛑 Cancelled, shutting down gracefully.")
                break
            except Exception as e:
                print(f"🔥 Loop error: {e}")
                traceback.print_exc()
                # wait a bit before retrying the whole cycle
                await asyncio.sleep(10)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Stopped manually.")
