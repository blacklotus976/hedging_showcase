from Futures_Statistics.secrets_config import SECRETS
import feedparser
import time
import os
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

# ---------------- DISCORD ---------------- #

DISCORD_WEBHOOK_URL = SECRETS["DISCORD_WEBHOOK_7"]

def send_discord_message(text):
    if not DISCORD_WEBHOOK_URL:
        return
    try:
        requests.post(DISCORD_WEBHOOK_URL, json={"content": text}, timeout=5)
    except Exception as e:
        print(f"[Discord] Failed to send message: {e}")


# ---------------- CONFIG ---------------- #

CONFIG_FILE = "config.txt"

RSS_FEEDS = {
    "Rosa": "https://rosa.gr/feed/",
    "ThePressProject": "https://thepressproject.gr/feed/",
    "OmniaTV": "https://omniatv.com/feed",
    "Efsyn": "https://www.efsyn.gr/rss.xml",
    "Documento": "https://www.documentonews.gr/feed/",
    "Koutipandoras": "https://www.koutipandoras.gr/feed",
    "Alterthess": "https://alterthess.gr/feed/",
    "Avgi": "https://www.avgi.gr/rss.xml",
    # "Left": "https://left.gr/rss.xml",
    "KontraNews": "https://www.kontranews.gr/feed/",
    "Prin": "https://prin.gr/feed/",
    "Kommon": "https://www.kommon.gr/feed/",
    "InRed": "https://www.inred.gr/feed/",
}

METAVASI_BASE = "https://www.metavasi-kp.gr/articles/"
INITIAL_METAVASI = 204
CHECK_INTERVAL = 1800  # 30 minutes


def load_config():
    config = {}
    if not os.path.exists(CONFIG_FILE):
        return None  # signal cold start

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if "=" in line:
                key, value = line.strip().split("=", 1)
                config[key] = value

    return config


def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        for key, value in config.items():
            f.write(f"{key}={value}\n")


# ---------------- RSS ---------------- #

def parse_timestamp(entry):
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
    return None


def fetch_feed(url):
    return feedparser.parse(url)


def get_latest_entry(feed):
    """Return (timestamp, entry) for the newest dated entry, or (None, None)."""
    entries_with_ts = []
    for e in feed.entries:
        ts = parse_timestamp(e)
        if ts:
            entries_with_ts.append((ts, e))
    if not entries_with_ts:
        return None, None
    return max(entries_with_ts, key=lambda x: x[0])


# ---------------- METAVASI ---------------- #

def fetch_metavasi_article(article_number):
    url = f"{METAVASI_BASE}{article_number}"

    try:
        r = requests.get(url, timeout=3)
    except Exception:
        return None, None

    if r.status_code != 200:
        return None, None

    text = r.text

    if "An unexpected error has occurred" in text:
        return None, None

    soup = BeautifulSoup(text, "html.parser")

    og_title = soup.find("meta", property="og:title")
    if not og_title:
        return None, None

    title = og_title.get("content", "").strip()
    if not title or title == "Μετάβαση":
        return None, None

    article_body = soup.find("article")
    if not article_body:
        return None, None

    return title, url


# ---------------- MAIN LOOP ---------------- #

def main():
    print("Starting Greek Left Media + Metavasi monitor…")

    while True:
        config = load_config()

        # ---------- COLD START (no config) ----------
        if config is None:
            print("No config found. Cold start: capturing current state without sending to Discord.")
            config = {}

            # RSS: store only the latest per feed
            for name, url in RSS_FEEDS.items():
                try:
                    feed = fetch_feed(url)
                except Exception:
                    print(f"[{name}] RSS failed to load on cold start.")
                    config[name] = "0"
                    continue

                if not feed.entries:
                    print(f"[{name}] No entries on cold start.")
                    config[name] = "0"
                    continue

                newest_ts, newest_entry = get_latest_entry(feed)
                if not newest_ts:
                    print(f"[{name}] No dated entries on cold start.")
                    config[name] = "0"
                    continue

                msg = f"📰 **{name}**\n{newest_entry.title}\n{newest_entry.link}"
                print(msg)
                send_discord_message(msg)
                config[name] = newest_ts.isoformat()

            # Metavasi: start from INITIAL_METAVASI and walk forward
            latest_found = INITIAL_METAVASI
            current = INITIAL_METAVASI + 1
            while True:
                title, link = fetch_metavasi_article(current)
                if not title:
                    break
                msg = f"🔥 **Metavasi**\n{title}\n{link}"
                print(msg)
                send_discord_message(msg)
                latest_found = current
                current += 1

            config["Metavasi"] = str(latest_found)
            save_config(config)
            print("Cold start complete. Sleeping...\n")
            time.sleep(CHECK_INTERVAL)
            continue  # next loop iteration (now with config present)

        # ---------- NORMAL RUN (config exists) ----------

        # RSS: check only the latest per feed
        for name, url in RSS_FEEDS.items():
            try:
                feed = fetch_feed(url)
            except Exception:
                print(f"[{name}] RSS failed to load.")
                continue

            if not feed.entries:
                print(f"[{name}] No entries.")
                continue

            newest_ts, newest_entry = get_latest_entry(feed)
            if not newest_ts:
                print(f"[{name}] No dated entries.")
                continue

            last_saved = config.get(name, "0")
            newest_iso = newest_ts.isoformat()

            if last_saved == newest_iso:
                print(f"[{name}] No new articles.")
                continue

            msg = f"📰 **{name}**\n{newest_entry.title}\n{newest_entry.link}"
            print(msg)
            send_discord_message(msg)

            config[name] = newest_iso

        # Metavasi: check exactly next int
        last_metavasi = int(config.get("Metavasi", str(INITIAL_METAVASI)))
        next_article = last_metavasi + 1

        title, link = fetch_metavasi_article(next_article)
        if title:
            msg = f"🔥 **Metavasi**\n{title}\n{link}"
            print(msg)
            send_discord_message(msg)
            config["Metavasi"] = str(next_article)
        else:
            print(f"[Metavasi] No new article at {next_article}.")

        # Save config once per cycle
        save_config(config)

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
