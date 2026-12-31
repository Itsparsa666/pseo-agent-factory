import json
import os
import re
import time
import urllib.request
import urllib.error
from itertools import combinations

ARTICLES_PATH = "data/articles.json"
BATCH_SIZE = 45
EXCLUDE_KEYWORDS = (
    "image", "tts", "audio", "embedding", "aqa", "vision",
    "veo", "imagen", "robotics", "computer-use", "deep-research", "learnlm", "gemma"
)


def model_priority(name):
    n = name.lower()
    m = re.search(r"gemini-(\d+)(?:\.(\d+))?", n)
    ver = (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)
    is_latest = 0 if "flash-latest" in n else 1
    is_flash = 0 if "flash" in n else 1
    is_preview = 1 if ("preview" in n or "exp" in n) else 0
    return (is_latest, is_flash, -ver[0], -ver[1], is_preview, len(n))


def discover_models(api_key):
    url = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=100"
    req = urllib.request.Request(
        url,
        headers={"x-goog-api-key": api_key},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    candidates = []
    for item in data.get("models", []):
        name = item.get("name", "")
        methods = item.get("supportedGenerationMethods", [])
        n = name.lower()
        if "generateContent" not in methods or "gemini" not in n:
            continue
        if any(kw in n for kw in EXCLUDE_KEYWORDS):
            continue
        candidates.append(name)

    candidates.sort(key=model_priority)
    print(f"Discovered {len(candidates)} Gemini models. Top candidates: {candidates[:6]}")
    return candidates


def save_articles(articles):
    with open(ARTICLES_PATH, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)


def call_gemini(a, b, api_key, models):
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
    for model in models[:15]:
        url = f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                parts = data["candidates"][0]["content"]["parts"]
                text_parts = [p.get("text", "") for p in parts if "text" in p and not p.get("thought")]
                content = "\n".join(text_parts).strip() or parts[-1].get("text", "").strip()
                match = re.search(r"\{.*\}", content, re.DOTALL)
                parsed = json.loads(match.group(0) if match else content)
                print(f"Success using {model}")
                return (
                    {
                        "summary": str(parsed.get("summary", "")).strip(),
                        "choose_a": str(parsed.get("choose_a", "")).strip(),
                        "choose_b": str(parsed.get("choose_b", "")).strip(),
                        "pro_tip": str(parsed.get("pro_tip", "")).strip(),
                    },
                    model,
                )
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="replace")[:300]
                print(f"HTTP {e.code} on {model}: {err_body}")
                last_error = e
                if e.code == 429 and attempt == 0:
                    print("Rate limited (429), waiting 20s before retry...")
                    time.sleep(20)
                    continue
                break
            except Exception as e:
                print(f"Error on {model}: {e}")
                last_error = e
                break

    raise last_error


def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")

    models = discover_models(api_key)
    if not models:
        raise RuntimeError("No compatible Gemini text models found for this API key.")

    with open("data/providers.json", "r", encoding="utf-8") as f:
        providers = json.load(f)

    if os.path.exists(ARTICLES_PATH):
        with open(ARTICLES_PATH, "r", encoding="utf-8") as f:
            articles = json.load(f)
    else:
        articles = {}

    total_pairs = len(list(combinations(providers, 2)))
    pending = [
        (a, b, f"{a['slug']}-vs-{b['slug']}")
        for a, b in combinations(providers, 2)
        if f"{a['slug']}-vs-{b['slug']}" not in articles
    ]

    if not pending:
        print("All comparison pages already have AI articles.")
        return

    print(f"Starting batch: {len(pending)} remaining out of {total_pairs}.")
    updated = 0
    for a, b, slug in pending[:BATCH_SIZE]:
        print(f"Generating analysis for {slug} ({len(articles) + 1}/{total_pairs})...")
        try:
            article, used_model = call_gemini(a, b, api_key, models)
            articles[slug] = article
            save_articles(articles)
            if used_model in models:
                models.remove(used_model)
                models.insert(0, used_model)
            updated += 1
            time.sleep(3)
        except Exception as e:
            print(f"Stopping batch cleanly after error on {slug}: {e}")
            break

    if updated == 0:
        raise RuntimeError("No new articles were generated in this run.")

    print(f"Done. Added {updated} new AI articles. Total: {len(articles)}/{total_pairs}.")


if __name__ == "__main__":
    main()
