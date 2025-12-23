import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import os

# ---------------- INPUTS ----------------
MODE = os.getenv("MODE", "full")
SCOPE = os.getenv("SCOPE", "all")
STORE_URL = os.getenv("STORE_URL", "").strip()
INTENSITY = os.getenv("INTENSITY", "medium")

# ---------------- STORES ----------------
ALL_STORES = [
    "https://www.wrapstoresalem.in",
    "https://www.houseofnatura.in",
    # ...
]

if SCOPE == "single" and STORE_URL:
    STORES = [STORE_URL]
else:
    STORES = ALL_STORES

# ---------------- CONCURRENCY ----------------
INTENSITY_MAP = {
    "low": 8,
    "medium": 15,
    "high": 30
}
MAX_WORKERS = INTENSITY_MAP.get(INTENSITY, 15)

REQUEST_DELAY = 1
TIMEOUT = 25

# ---------------- USER AGENTS ----------------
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

# ---------------- LOGIC ----------------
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
print("\n🔥 Manual CloudFront Cache Warm")
print("=" * 100)
print(f"Mode       : {MODE}")
print(f"Scope      : {SCOPE}")
print(f"Intensity  : {INTENSITY}")
print(f"Stores     : {len(STORES)}")
print("=" * 100)

start = time.time()

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = [executor.submit(warm_store, url) for url in STORES]
    for future in as_completed(futures):
        for line in future.result():
            print(line)

print(f"\n✅ Done in {round(time.time() - start, 2)} seconds\n")
