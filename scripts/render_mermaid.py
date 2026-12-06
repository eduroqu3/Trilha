"""Renderiza um arquivo Mermaid em PNG usando Chromium/Playwright.

Uso:
    python scripts/render_mermaid.py entrada.mmd saida.png [--scale 2] [--width 1800]

O HTML usa a biblioteca Mermaid servida por CDN. O diagrama é capturado como
imagem do elemento SVG, preservando a resolução vetorial.
"""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

HTML = """<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <style>
    html, body {{ margin: 0; padding: 0; background: #ffffff; }}
    #diagram {{ padding: 40px; display: inline-block; }}
    .mermaid {{ font-family: "Segoe UI", Arial, sans-serif; }}
  </style>
</head>
<body>
  <div id="diagram"><pre class="mermaid">{source}</pre></div>
  <script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
  <script>
    mermaid.initialize({{
      startOnLoad: true,
      theme: "base",
      themeVariables: {{
        fontFamily: "Segoe UI, Arial, sans-serif",
        fontSize: "15px",
        primaryColor: "#FFFDF8",
        primaryTextColor: "#243A31",
        primaryBorderColor: "#216B58",
        lineColor: "#59685F",
        secondaryColor: "#F0E9DA",
        tertiaryColor: "#FAF6EE"
      }},
      er: {{ useMaxWidth: false }},
      flowchart: {{ useMaxWidth: false }},
      securityLevel: "loose"
    }});
  </script>
</body>
</html>
"""


async def render(source_path: Path, output_path: Path, scale: float, width: int) -> None:
    source = source_path.read_text(encoding="utf-8")
    html = HTML.format(source=source.replace("&", "&amp;").replace("<", "&lt;"))
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(
            viewport={"width": width, "height": 1200},
            device_scale_factor=scale,
            locale="pt-BR",
        )
        await page.set_content(html, wait_until="networkidle")
        await page.wait_for_selector("#diagram svg", timeout=60_000)
        await page.wait_for_timeout(1_500)
        element = await page.query_selector("#diagram")
        await element.screenshot(path=str(output_path), omit_background=False)
        await browser.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scale", type=float, default=2.0)
    parser.add_argument("--width", type=int, default=1800)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(render(args.source, args.output, args.scale, args.width))
    print(f"Imagem gerada: {args.output}")


if __name__ == "__main__":
    main()
