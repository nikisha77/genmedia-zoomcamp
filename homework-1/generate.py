#!/usr/bin/env python3
"""Homework 1: generate 10 images on the Sana Endpoint and time each one."""
import base64
import http.client
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "outputs"
RES = HERE / "results"
SEED = 42  # same seed for every prompt helps keep the character consistent


def load_env(path):
    env = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


env = load_env(HERE / ".env")
URL = env["ENDPOINT_URL"].rstrip("/") + "/v1/images/generations"
TOKEN = env["ENDPOINT_TOKEN"]
prompts = [p.strip() for p in (HERE / "prompts.txt").read_text().splitlines() if p.strip()]
print(f"{len(prompts)} prompts loaded")


def generate(prompt, attempts=4):
    """Returns (response, seconds for the successful attempt, number of retries)."""
    body = json.dumps({
        "prompt": prompt,
        "n": 1,
        "response_format": "b64_json",
        "seed": SEED,
    }).encode()
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(
            URL, data=body, method="POST",
            headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        )
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                resp = json.load(r)
            return resp, time.perf_counter() - t0, attempt - 1
        except urllib.error.HTTPError:
            raise  # real server errors (401, 422...) should not be retried
        except (http.client.IncompleteRead, urllib.error.URLError,
                ConnectionError, TimeoutError) as e:
            print(f"  attempt {attempt}/{attempts} failed after "
                  f"{time.perf_counter() - t0:.1f}s: {type(e).__name__}")
            if attempt == attempts:
                raise
            time.sleep(3)


def extract_image(resp):
    data = resp.get("data")
    if isinstance(data, list) and data and isinstance(data[0], dict) and "b64_json" in data[0]:
        return base64.b64decode(data[0]["b64_json"])
    print("Unexpected response format. Top-level keys:", list(resp.keys()))
    if isinstance(data, list) and data and isinstance(data[0], dict):
        print("First item keys:", list(data[0].keys()))
    sys.exit(1)


OUT.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)

times = []
retries_per_asset = []
run_start = time.perf_counter()
started_at = datetime.now(timezone.utc).isoformat()

for i, prompt in enumerate(prompts, start=1):
    try:
        resp, elapsed, retries = generate(prompt)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode()[:500]}")
        sys.exit(1)
    except Exception as e:
        print("Request failed:", repr(e))
        sys.exit(1)
    img = extract_image(resp)
    ext = "png" if img[:4] == b"\x89PNG" else "jpg"
    (OUT / f"{i:02d}.{ext}").write_bytes(img)
    times.append(elapsed)
    retries_per_asset.append(retries)
    note = f" (after {retries} retry)" if retries else ""
    print(f"[{i}/{len(prompts)}] {elapsed:.2f}s{note}  -> outputs/{i:02d}.{ext}")

total = time.perf_counter() - run_start
summary = {
    "started_at_utc": started_at,
    "seed": SEED,
    "per_asset_seconds": [round(t, 3) for t in times],
    "retries_per_asset": retries_per_asset,
    "median_seconds": round(statistics.median(times), 3),
    "mean_seconds": round(statistics.mean(times), 3),
    "total_generation_seconds": round(sum(times), 3),
    "wall_clock_seconds": round(total, 3),
}
(RES / "timings.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))