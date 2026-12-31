import json
import os
import re
import urllib.request
import urllib.error
from itertools import combinations

API_URL = "https://models.github.ai/inference/chat/completions"
MODEL = "openai/gpt-4o-mini"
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

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a concise cloud infrastructure engineer writing accurate SEO comparisons. Output valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "response_format": {"type": "json_object"},
    }

    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    content = data["choices"][0]["message"]["content"].strip()
    match = re.search(r"\{.*\}", content, re.DOTALL)
    parsed = json.loads(match.group(0) if match else content)
    return {
        "summary": str(parsed.get("summary", "")).strip(),
        "choose_a": str(parsed.get("choose_a", "")).strip(),
        "choose_b": str(parsed.get("choose_b", "")).strip(),
        "pro_tip": str(parsed.get("pro_tip", "")).strip(),
    }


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
        try:
            articles[slug] = call_ai(a, b, token)
            updated += 1
        except urllib.error.HTTPError as e:
            print(f"HTTP error on {slug}: {e.code} {e.read().decode('utf-8', errors='ignore')}")
            raise

    with open(ARTICLES_PATH, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)

    print(f"Saved {updated} new AI articles. Total: {len(articles)}/{len(articles) + len(pending) - updated}.")


if __name__ == "__main__":
    main()
