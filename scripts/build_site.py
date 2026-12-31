import html
import json
import os
import shutil
from datetime import date
from itertools import combinations
from jinja2 import Environment, FileSystemLoader

BASE_URL = "https://itsparsa666.github.io/pseo-agent-factory"
GOOGLE_VERIFICATION = "01roSku05n9PEITuWrCbeO98UEdIQE05NGtmsa-pCmc"

INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="google-site-verification" content="__GOOGLE_VERIFICATION__" />
    <title>GPURate — Cloud GPU Cost Comparisons &amp; Calculators</title>
    <meta name="description" content="Compare cloud GPU hourly and monthly pricing across top providers with interactive calculators and AI technical guides." />
    <link rel="canonical" href="__BASE_URL__/" />
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen antialiased">
    <main class="max-w-5xl mx-auto px-4 py-8">
        <div class="flex items-center justify-between mb-6 pb-4 border-b border-slate-800">
            <a href="./" class="text-xl font-extrabold tracking-tight text-white">GPU<span class="text-sky-400">Rate</span></a>
            <span class="text-xs text-slate-400">Cloud GPU Pricing &amp; Calculators</span>
        </div>

        <h1 class="text-3xl sm:text-4xl font-bold tracking-tight text-white mb-3">Cloud GPU Cost Comparisons</h1>
        <p class="text-slate-400 mb-6">Compare hourly rates, VRAM, billing models, and monthly costs across __PROVIDER_COUNT__ cloud GPU providers (__PAIR_COUNT__ interactive comparisons).</p>

        <!-- BEGIN AADS AD UNIT 2467817 -->
        <div class="my-6">
            <div id="frame" style="width: 100%;margin: auto;position: relative; z-index: 99998;">
                <iframe data-aa='2467817' src='//acceptable.a-ads.com/2467817/?size=Adaptive' style='border:0; padding:0; width:70%; height:auto; overflow:hidden;display: block;margin: auto'></iframe>
            </div>
        </div>
        <!-- END AADS AD UNIT 2467817 -->

        <div class="mb-6">
            <input
                id="search"
                type="text"
                placeholder="Search providers or GPUs (e.g. RunPod, Vast, 4090, H100)..."
                class="w-full rounded-xl bg-slate-900 border border-slate-800 px-4 py-3 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-sky-500"
            />
        </div>

        <div id="cards" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
__CARDS__
        </div>

        <footer class="mt-12 pt-6 border-t border-slate-800 text-center text-xs text-slate-500">
            GPURate &mdash; Independent Cloud GPU Pricing Comparisons &amp; Cost Calculators.
        </footer>
    </main>

    <script>
        const searchInput = document.getElementById("search");
        const cards = document.querySelectorAll(".comparison-card");
        searchInput.addEventListener("input", (e) => {
            const q = e.target.value.trim().toLowerCase();
            cards.forEach((card) => {
                const hay = card.dataset.search || "";
                card.style.display = hay.includes(q) ? "" : "none";
            });
        });
    </script>
</body>
</html>
"""


def main():
    with open("data/providers.json", "r", encoding="utf-8") as f:
        providers = json.load(f)

    if os.path.exists("data/articles.json"):
        with open("data/articles.json", "r", encoding="utf-8") as f:
            articles = json.load(f)
    else:
        articles = {}

    shutil.rmtree("dist", ignore_errors=True)
    os.makedirs("dist/compare", exist_ok=True)

    env = Environment(loader=FileSystemLoader("templates"), autoescape=True)
    template = env.get_template("compare.html")

    pairs = []
    for a, b in combinations(providers, 2):
        slug = f"{a['slug']}-vs-{b['slug']}"
        pairs.append((a, b, slug))

    sitemap_urls = [f"{BASE_URL}/"]
    card_blocks = []

    for a, b, slug in pairs:
        price_a = float(a.get("price_hr", 0))
        price_b = float(b.get("price_hr", 0))
        cheaper, pricier = (a, b) if price_a <= price_b else (b, a)
        high = max(price_a, price_b)
        low = min(price_a, price_b)
        pct_cheaper = round(((high - low) / high) * 100, 1) if high > 0 else 0

        related = [
            {
                "slug": other_slug,
                "title": f"{oa['name']} vs {ob['name']}",
                "has_article": other_slug in articles,
            }
            for oa, ob, other_slug in pairs
            if other_slug != slug
            and (oa["slug"] in (a["slug"], b["slug"]) or ob["slug"] in (a["slug"], b["slug"]))
        ][:6]

        canonical_url = f"{BASE_URL}/compare/{slug}.html"
        article = articles.get(slug)

        rendered = template.render(
            a=a,
            b=b,
            cheaper=cheaper,
            pricier=pricier,
            pct_cheaper=pct_cheaper,
            related=related,
            canonical_url=canonical_url,
            article=article,
        )

        with open(f"dist/compare/{slug}.html", "w", encoding="utf-8") as f:
            f.write(rendered)

        sitemap_urls.append(canonical_url)

        badge_html = (
            '<span class="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">AI Guide</span>'
            if article
            else ""
        )
        search_text = html.escape(
            f"{a['name']} {b['name']} {a.get('gpu', '')} {b.get('gpu', '')}".lower(),
            quote=True,
        )
        card_blocks.append(
            f"""            <a href="compare/{slug}.html" data-search="{search_text}" class="comparison-card block rounded-xl bg-slate-900 border border-slate-800 hover:border-sky-500/60 p-4 transition">
                <div class="flex items-start justify-between gap-2 mb-2">
                    <h2 class="font-semibold text-white text-base">{html.escape(a['name'])} vs {html.escape(b['name'])}</h2>
                    {badge_html}
                </div>
                <p class="text-xs text-slate-400 mb-3">{html.escape(str(a.get('gpu', '')))} vs {html.escape(str(b.get('gpu', '')))}</p>
                <div class="flex items-center justify-between text-xs text-slate-300 pt-2 border-t border-slate-800/80">
                    <span>${price_a:.2f}/hr vs ${price_b:.2f}/hr</span>
                    <span class="text-sky-400 font-medium">Compare &rarr;</span>
                </div>
            </a>"""
        )

    index_html = (
        INDEX_TEMPLATE.replace("__GOOGLE_VERIFICATION__", GOOGLE_VERIFICATION)
        .replace("__BASE_URL__", BASE_URL)
        .replace("__PROVIDER_COUNT__", str(len(providers)))
        .replace("__PAIR_COUNT__", str(len(pairs)))
        .replace("__CARDS__", "\n".join(card_blocks))
    )

    with open("dist/index.html", "w", encoding="utf-8") as f:
        f.write(index_html)

    today = date.today().isoformat()
    url_entries = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in sitemap_urls
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_entries}\n"
        "</urlset>\n"
    )
    with open("dist/sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    with open("dist/robots.txt", "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")

    print(f"Built {len(pairs)} comparison pages ({len(articles)} with AI guides).")


if __name__ == "__main__":
    main()
