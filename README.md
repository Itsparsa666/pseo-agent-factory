# GPURate — Cloud GPU Cost Comparisons & Calculators

**Live Tool:** [https://gpurate.github.io/](https://gpurate.github.io/)

GPURate is a lightweight, fast web tool for comparing hourly and monthly cloud GPU pricing across major providers (including RunPod, Vast.ai, Clore.ai, SaladCloud, TensorDock, and FluidStack).

## Features
* **Interactive Monthly Cost Calculator:** Adjust daily usage (1–24 hrs/day) and GPU count (1–8) to calculate real monthly bills and savings.
* **Side-by-Side Specs:** Compare GPU models, VRAM, billing granularity (per-second, per-minute, per-hour), and setup times.
* **AI Technical Guides:** Automated trade-off breakdowns to help pick the right provider for LLM fine-tuning, inference, or Stable Diffusion.

## Popular Comparisons
* [Clore.ai vs RunPod](https://gpurate.github.io/compare/clore-ai-vs-runpod.html)
* [Clore.ai vs Vast.ai](https://gpurate.github.io/compare/clore-ai-vs-vast-ai.html)
* [RunPod vs Vast.ai](https://gpurate.github.io/compare/runpod-vs-vast-ai.html)

## Tech Stack
* Static HTML generated via Python & Jinja2
* Styled with Tailwind CSS
* Automated build & deployment via GitHub Actions on GitHub Pages
