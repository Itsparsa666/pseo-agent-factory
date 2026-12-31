import json
import os
import re
import urllib.request
import urllib.error
from itertools import combinations

ENDPOINTS = [
    ("https://models.github.ai/inference/chat/completions", "openai/gpt-4o-mini"),
    ("https://models.inference.ai.azure.com/chat/completions", "gpt-4o-mini"),
]
ARTICLES_PATH = "data/articles.json"
BATCH_SIZE = 3


def call_ai(a, b, token):
    prompt = f"""Compare these two cloud GPU providers for AI developers:
Provider A: {a['name']} | GPU: {a['gpu']} ({a['vram']}) | Price: ${a['price_hr']}/hr | Billing: {a['billing']} | Setup: {a['setup_time']} | Best for: {a['best_for']}
Provider B: {b['name']} | GPU: {b['gpu']} ({b['vram']}) | Price: ${b['price_hr']}/hr | Billing: {b['billing']} | Setup: {b['setup_time']} | Best for: {b['best_for']}

Return ONLY a valid JSON object with exactly these 4 string keys:
- "summary": 2-3 clear sentences comparing real-world value, billing model, and performance trade-offs.
- "choose_a": 1-2 sentences on who should pick {a['name']}.
- "choose_b": 1-2 sentences on who should pick {b['name']}.
- "pro_tip": 1 practical cost-optimization tip when choosing between them."""

    last_error = None
    for url, model in ENDPOINTS:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a concise cloud infrastructure engineer writing accurate SEO comparisons. Output valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.4,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "pseo-agent-factory/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8", errors="replace").strip()
                print(f"Endpoint {url} -> status {resp.status}, final_url={resp.geturl()}, len={len(raw)}")
                if not raw.startswith("{"):
                    print(f"Non-JSON body preview: {raw[:300]}")
                    last_error = RuntimeError(f"Non-JSON response from {url}")
                    continue
                data = json.loads(raw)
            content = data["choices"][0]["message"]["content"].strip()
            match = re.search(r"\{.*\}", content, re.DOTALL)
            parsed = json.loads(match.group(0) if match else content)
            return {
                "summary": str(parsed.get("summary", "")).strip(),
                "choose_a": str(parsed.get("choose_a", "")).strip(),
                "choose_b": str(parsed.get("choose_b", "")).strip(),
                "pro_tip": str(parsed.get("pro_tip", "")).strip(),
            }
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")[:300]
            print(f"HTTP {e.code} from {url}: {err_body}")
            last_error = e
        except Exception as e:
            print(f"Error from {url}: {e}")
            last_error = e

    raise last_error


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("Missing GITHUB_TOKEN environment variable.")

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
        articles[slug] = call_ai(a, b, token)
        updated += 1

    with open(ARTICLES_PATH, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)

    print(f"Saved {updated} new AI articles. Total: {len(articles)}/{len(articles) + len(pending) - updated}.")


if __name__ == "__main__":
    main()
