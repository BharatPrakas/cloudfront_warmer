import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import os

# ---------------- API CONFIG ----------------
STORES_API = "https://uat.zbapps.zenbasket.in/v1/stores/list"
HEADERS = {
    "Origin": "https://activestores.in.getzenbasket.com"
}

# ---------------- INPUTS ----------------
MODE = os.getenv("MODE", "full")
INTENSITY = os.getenv("INTENSITY", "medium")

INTENSITY_MAP = {
    "low": 8,
    "medium": 15,
    "high": 30
}

MAX_WORKERS = INTENSITY_MAP.get(INTENSITY, 15)
REQUEST_DELAY = 5
TIMEOUT = 25

UA_MAP = {
    "mobile-only": [
        ("MOBILE", "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.79 Mobile Safari/537.36")
    ],
    "desktop-only": [
        ("DESKTOP", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
    ],
    "full": [
        ("MOBILE",  "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.79 Mobile Safari/537.36"),
        ("DESKTOP", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
    ]
}

UA_LIST = UA_MAP.get(MODE, UA_MAP["full"])

# ---------------- FETCH STORES ----------------
def fetch_active_stores():
    try:
        r = requests.get(STORES_API, headers=HEADERS, timeout=20)
        r.raise_for_status()
        data = r.json()

        stores = []
        for item in data:
            url = item.get("final_url")
            if not url:
                continue
            if not url.startswith(("http://", "https://")):
                url = f"https://{url}"
            stores.append(url)

        return stores

    except Exception as e:
        print(f"❌ Failed to fetch stores: {e}")
        return []

# ---------------- WARM LOGIC ----------------
def warm_store(url):
    output = []
    for device, ua in UA_LIST:
        try:
            start = time.time()
            r = requests.get(
                url,
                headers={"User-Agent": ua, "Accept-Encoding": "gzip"},
                timeout=TIMEOUT,
                allow_redirects=True
            )
            cache = r.headers.get("x-cache", "NoHeader").split(",")[0]
            duration = round(time.time() - start, 2)
            output.append(f"{device:7} | {cache:15} | {duration:5}s | {url}")
        except Exception:
            output.append(f"{device:7} | ERROR           | ----- | {url}")

        time.sleep(REQUEST_DELAY)
    return output

# ---------------- RUN ----------------
print("\n🔥 CloudFront Cache Warm (Dynamic Stores)")
print("=" * 100)

STORES = fetch_active_stores()

if not STORES:
    print("❌ No active stores found. Exiting.")
    exit(1)

print(f"📦 Active stores fetched: {len(STORES)}")
print("=" * 100)

start = time.time()

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = [executor.submit(warm_store, url) for url in STORES]
    for future in as_completed(futures):
        for line in future.result():
            print(line)

print(f"\n✅ Done in {round(time.time() - start, 2)} seconds\n")
