import json
import os
import re
import time
import urllib.request
import urllib.error
from itertools import combinations

MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]
ARTICLES_PATH = "data/articles.json"
BATCH_SIZE = 3


def call_gemini(a, b, api_key):
    prompt = f"""Compare these two cloud GPU providers for AI developers:
Provider A: {a['name']} | GPU: {a['gpu']} ({a['vram']}) | Price: ${a['price_hr']}/hr | Billing: {a['billing']} | Setup: {a['setup_time']} | Best for: {a['best_for']}
Provider B: {b['name']} | GPU: {b['gpu']} ({b['vram']}) | Price: ${b['price_hr']}/hr | Billing: {b['billing']} | Setup: {b['setup_time']} | Best for: {b['best_for']}

Return ONLY a valid JSON object with exactly these 4 string keys:
- "summary": 2-3 clear sentences comparing real-world value, billing model, and performance trade-offs.
- "choose_a": 1-2 sentences on who should pick {a['name']}.
- "choose_b": 1-2 sentences on who should pick {b['name']}.
- "pro_tip": 1 practical cost-optimization tip when choosing between them."""

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "responseMimeType": "application/json",
        },
    }

    last_error = None
    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            match = re.search(r"\{.*\}", content, re.DOTALL)
            parsed = json.loads(match.group(0) if match else content)
            print(f"Success using {model}")
            return {
                "summary": str(parsed.get("summary", "")).strip(),
                "choose_a": str(parsed.get("choose_a", "")).strip(),
                "choose_b": str(parsed.get("choose_b", "")).strip(),
                "pro_tip": str(parsed.get("pro_tip", "")).strip(),
            }
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")[:300]
            print(f"HTTP {e.code} on {model}: {err_body}")
            last_error = e
        except Exception as e:
            print(f"Error on {model}: {e}")
            last_error = e

    raise last_error


def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")

    with open("data/providers.json", "r", encoding="utf-8") as f:
        providers = json.load(f)

    if os.path.exists(ARTICLES_PATH):
        with open(ARTICLES_PATH, "r", encoding="utf-8") as f:
            articles = json.load(f)
    else:
        articles = {}

    pending = [
        (a, b, f"{a['slug']}-vs-{b['slug']}")
        for a, b in combinations(providers, 2)
        if f"{a['slug']}-vs-{b['slug']}" not in articles
    ]

    if not pending:
        print("All comparison pages already have AI articles.")
        return

    updated = 0
    for a, b, slug in pending[:BATCH_SIZE]:
        print(f"Generating analysis for {slug}...")
        articles[slug] = call_gemini(a, b, api_key)
        updated += 1
        time.sleep(2)

    with open(ARTICLES_PATH, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)

    print(f"Saved {updated} new AI articles. Total: {len(articles)}/{len(articles) + len(pending) - updated}.")


if __name__ == "__main__":
    main()
