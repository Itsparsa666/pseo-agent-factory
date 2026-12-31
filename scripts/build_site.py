import json
import os
from datetime import date
from itertools import combinations
from jinja2 import Environment, FileSystemLoader

BASE_URL = "https://itsparsa666.github.io/pseo-agent-factory"
TODAY = date.today().isoformat()

os.makedirs("dist/compare", exist_ok=True)
env = Environment(loader=FileSystemLoader("templates"))
compare_tpl = env.get_template("compare.html")

with open("data/providers.json", "r", encoding="utf-8") as f:
    providers = json.load(f)

articles = {}
if os.path.exists("data/articles.json"):
    with open("data/articles.json", "r", encoding="utf-8") as f:
        articles = json.load(f)

all_pairs = []
for a, b in combinations(providers, 2):
    slug = f"{a['slug']}-vs-{b['slug']}"
    title = f"{a['name']} vs {b['name']}"
    all_pairs.append((a, b, slug, title))

sitemap_urls = [f"{BASE_URL}/"]

for a, b, slug, title in all_pairs:
    cheaper, pricier = (a, b) if a["price_hr"] <= b["price_hr"] else (b, a)
    pct_cheaper = round((1 - cheaper["price_hr"] / pricier["price_hr"]) * 100) if pricier["price_hr"] > 0 else 0

    related = [
        (r_slug, r_title)
        for ra, rb, r_slug, r_title in all_pairs
        if r_slug != slug and (ra["slug"] in (a["slug"], b["slug"]) or rb["slug"] in (a["slug"], b["slug"]))
    ][:6]

    canonical_url = f"{BASE_URL}/compare/{slug}.html"
    html = compare_tpl.render(
        a=a,
        b=b,
        cheaper=cheaper,
        pricier=pricier,
        pct_cheaper=pct_cheaper,
        related=related,
        canonical_url=canonical_url,
        article=articles.get(slug),
    )
    with open(f"dist/compare/{slug}.html", "w", encoding="utf-8") as out:
        out.write(html)
    sitemap_urls.append(canonical_url)

cards = []
for a, b, slug, title in all_pairs:
    badge = '<span class="ml-2 text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400">AI Guide</span>' if slug in articles else ""
    cards.append(
        f'''<a href="compare/{slug}.html" data-name="{title.lower()} {a["gpu"].lower()} {b["gpu"].lower()}" class="compare-card block p-4 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 transition">
      <div class="font-semibold text-sky-400 flex items-center justify-between"><span>{title}</span>{badge}</div>
      <div class="text-xs text-slate-400 mt-1">${a["price_hr"]}/hr ({a["gpu"]}) vs ${b["price_hr"]}/hr ({b["gpu"]})</div>
    </a>'''
    )
cards_html = "\n".join(cards)

index_template = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="google-site-verification" content="01roSku05n9PEITuWrCbeO98UEdIQE05NGtmsa-pCmc" />
  <title>Cloud GPU Cost Comparisons & Calculators (2026)</title>
  <meta name="description" content="Compare 10 top cloud GPU providers across 45 interactive cost calculators. Find the cheapest RTX 4090, A10, and L40S cloud hosting." />
  <link rel="canonical" href="__BASE_URL__/" />
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen p-5 md:p-8">
  <div class="max-w-4xl mx-auto">
    <h1 class="text-3xl md:text-4xl font-bold">Cloud GPU Cost Comparisons</h1>
    <p class="text-slate-400 mt-2">__COUNT__ interactive calculators comparing top AI cloud GPU providers.</p>

    <input id="search" type="text" placeholder="Search provider or GPU (e.g. RunPod, Vast, 4090)..." oninput="filterCards()" class="w-full mt-6 p-3.5 rounded-xl bg-slate-900 border border-slate-700 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-sky-500" />

    <div id="grid" class="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-6">
      __CARDS__
    </div>
  </div>

  <script>
    function filterCards() {
      const q = document.getElementById('search').value.toLowerCase().trim();
      document.querySelectorAll('.compare-card').forEach(card => {
        card.style.display = card.dataset.name.includes(q) ? 'block' : 'none';
      });
    }
  </script>
</body>
</html>"""

index_html = (
    index_template.replace("__BASE_URL__", BASE_URL)
    .replace("__COUNT__", str(len(all_pairs)))
    .replace("__CARDS__", cards_html)
)

with open("dist/index.html", "w", encoding="utf-8") as f:
    f.write(index_html)

sitemap_entries = "\n".join(
    f"  <url><loc>{url}</loc><lastmod>{TODAY}</lastmod></url>" for url in sitemap_urls
)
sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{sitemap_entries}
</urlset>"""

with open("dist/sitemap.xml", "w", encoding="utf-8") as f:
    f.write(sitemap_xml)

with open("dist/robots.txt", "w", encoding="utf-8") as f:
    f.write(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")

print(f"Built {len(all_pairs)} pages ({len(articles)} with AI analysis).")
