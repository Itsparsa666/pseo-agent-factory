import json, os
from itertools import combinations
from jinja2 import Environment, FileSystemLoader

os.makedirs("dist/compare", exist_ok=True)
env = Environment(loader=FileSystemLoader("templates"))
compare_tpl = env.get_template("compare.html")

with open("data/providers.json", "r", encoding="utf-8") as f:
    providers = json.load(f)

links = []
for a, b in combinations(providers, 2):
    slug = f"{a['slug']}-vs-{b['slug']}"
    html = compare_tpl.render(a=a, b=b)
    with open(f"dist/compare/{slug}.html", "w", encoding="utf-8") as out:
        out.write(html)
    links.append((slug, f"{a['name']} vs {b['name']}"))

items_html = "".join(
    f'<li class="my-2"><a class="text-sky-400 hover:underline" href="compare/{s}.html">{t} GPU Cost Calculator</a></li>'
    for s, t in links
)
index_html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>AI GPU Cost Comparisons</title>
<script src="https://cdn.tailwindcss.com"></script></head>
<body class="bg-slate-950 text-slate-100 p-8 max-w-2xl mx-auto">
<h1 class="text-3xl font-bold mb-4">Cloud GPU Cost Comparisons</h1>
<ul class="list-disc pl-5">{items_html}</ul></body></html>"""

with open("dist/index.html", "w", encoding="utf-8") as f:
    f.write(index_html)

print(f"Built {len(links)} comparison pages successfully.")
