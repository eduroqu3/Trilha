"""Renderiza DERs Mermaid em imagem com título, legenda, data e versão do schema.

Uso:
    python scripts/render_der.py --output docs/DER_VersaoBasica.jpg --format jpeg \
        --title "DER — versão básica" --subtitle "Núcleo conceitual da TRILHA" \
        --legend "identificavel=#A0C4FB|Dado identificável;anonimo=#FFB575|Conteúdo anônimo;estrutura=#BDD1B9|Estrutura e catálogo" \
        --source "Modelo conceitual=docs/der/DER_Basico.mmd"

As legendas usam o formato cor|rótulo separadas por ponto e vírgula. Cada
--source usa o formato "Título=arquivo.mmd" e pode ser repetido.
"""
from __future__ import annotations

import argparse
import asyncio
import html
import json
import re
from pathlib import Path

from playwright.async_api import async_playwright

CLASS_RE = re.compile(r"^\s*classDef\s+(\w+)\s+(.+)$")
ASSIGN_RE = re.compile(r"^\s*class\s+([\w,\s]+?)\s+(\w+)\s*$")


def split_styles(source: str) -> tuple[str, dict[str, dict[str, str]]]:
    """Remove classDef/class (não suportados no ER do Mermaid local) e devolve o mapa de cores."""
    defs: dict[str, dict[str, str]] = {}
    assignments: list[tuple[list[str], str]] = []
    kept: list[str] = []
    for line in source.splitlines():
        match = CLASS_RE.match(line)
        if match:
            props = {}
            for item in match.group(2).split(","):
                key, _, value = item.partition(":")
                if value:
                    props[key.strip()] = value.strip()
            defs[match.group(1)] = props
            continue
        match = ASSIGN_RE.match(line)
        if match:
            assignments.append(([n.strip() for n in match.group(1).split(",")], match.group(2)))
            continue
        kept.append(line)
    styles: dict[str, dict[str, str]] = {}
    for names, style_name in assignments:
        for name in names:
            styles[name] = defs.get(style_name, {})
    return "\n".join(kept), styles


APPLY_STYLES = """(styles) => {
  const re = /^entity-(.+)-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
  document.querySelectorAll('g[id^="entity-"]').forEach((g) => {
    const m = g.id.match(re);
    if (!m || !styles[m[1]]) return;
    const st = styles[m[1]];
    g.querySelectorAll('rect.entityBox').forEach((r) => {
      if (st.fill) r.style.fill = st.fill;
      if (st.stroke) r.style.stroke = st.stroke;
    });
    g.querySelectorAll('rect.attributeBoxOdd, rect.attributeBoxEven').forEach((r) => {
      if (st.stroke) r.style.stroke = st.stroke;
    });
    g.querySelectorAll('text').forEach((t) => {
      if (st.color) t.style.fill = st.color;
    });
    g.querySelectorAll('text.er.entityLabel').forEach((t) => {
      t.style.fontWeight = '600';
    });
  });
  document.querySelectorAll('path.er.relationshipLine').forEach((p) => {
    p.style.stroke = '#59685F';
  });
  document.querySelectorAll('text.er.relationshipLabel').forEach((t) => {
    t.style.fill = '#243A31';
  });
}"""

TEMPLATE = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<style>
  :root {{
    --creme: #FAF6EE;
    --papel: #FFFDF8;
    --verde: #243A31;
    --verde-medio: #216B58;
    --dourado: #E6A447;
    --areia: #F0E9DA;
    --texto: #59685F;
    --linha: #D7D2C7;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; background: var(--creme); }}
  body {{ font-family: "Segoe UI", Arial, sans-serif; color: var(--texto); }}
  #page {{ display: inline-block; padding: 56px 64px 40px; background: var(--creme); }}
  .eyebrow {{ font-size: 13px; letter-spacing: 2.4px; text-transform: uppercase;
             color: var(--verde-medio); font-weight: 700; margin: 0 0 12px; }}
  h1 {{ font-family: Georgia, "Times New Roman", serif; font-size: 40px; line-height: 1.1;
        color: var(--verde); margin: 0 0 10px; font-weight: 700; }}
  .subtitle {{ font-size: 18px; color: var(--texto); margin: 0 0 18px; max-width: 1100px; }}
  .meta {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 22px; }}
  .chip {{ font-size: 13px; color: var(--verde); background: var(--papel);
           border: 1px solid var(--linha); border-radius: 999px; padding: 6px 12px; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 18px; margin: 0 0 26px; }}
  .legend-item {{ display: flex; align-items: center; gap: 8px; font-size: 14px; color: var(--verde); }}
  .swatch {{ width: 18px; height: 18px; border-radius: 4px; border: 1px solid rgba(36,58,49,.35); }}
  .panel {{ background: var(--papel); border: 1px solid var(--linha); border-radius: 14px;
            padding: 26px 30px 30px; margin-bottom: 28px; }}
  .panel h2 {{ font-family: Georgia, "Times New Roman", serif; font-size: 22px; color: var(--verde);
               margin: 0 0 6px; }}
  .panel .hint {{ font-size: 13px; color: var(--texto); margin: 0 0 18px; }}
  .mermaid {{ text-align: center; }}
  .note {{ background: var(--areia); border: 1px solid #E2D8C4; border-radius: 12px;
           padding: 18px 22px; font-size: 14px; line-height: 1.55; color: var(--verde);
           margin-bottom: 22px; max-width: 1400px; }}
  .note b {{ color: var(--verde); }}
  footer {{ display: flex; justify-content: space-between; gap: 24px; font-size: 12px;
            color: var(--texto); border-top: 1px solid var(--linha); padding-top: 14px; }}
</style>
</head>
<body>
<div id="page">
  <p class="eyebrow">TRILHA · modelo de dados</p>
  <h1>{title}</h1>
  <p class="subtitle">{subtitle}</p>
  <div class="meta">{meta}</div>
  <div class="legend">{legend}</div>
  {panels}
  <div class="note">{note}</div>
  <footer><span>{footer_left}</span><span>{footer_right}</span></footer>
</div>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
<script>
  mermaid.initialize({{
    startOnLoad: false,
    theme: "base",
    themeVariables: {{
      fontFamily: "Segoe UI, Arial, sans-serif",
      fontSize: "14px",
      primaryColor: "#FFFDF8",
      primaryTextColor: "#243A31",
      primaryBorderColor: "#216B58",
      lineColor: "#59685F",
      secondaryColor: "#F0E9DA",
      tertiaryColor: "#FAF6EE"
    }},
    er: {{ useMaxWidth: false, minEntityWidth: 180, minEntityHeight: 60, entityPadding: 14 }},
    flowchart: {{ useMaxWidth: false }},
    securityLevel: "loose"
  }});
  mermaid.run({{ querySelector: ".mermaid" }});
</script>
</body>
</html>
"""


def build_legend(spec: str) -> str:
    if not spec:
        return ""
    items = []
    for part in spec.split(";"):
        color, _, label = part.partition("|")
        color = color.split("=")[-1].strip()
        items.append(
            '<span class="legend-item">'
            f'<span class="swatch" style="background:{html.escape(color)}"></span>'
            f"{html.escape(label.strip())}</span>"
        )
    return "".join(items)


async def render(config: dict) -> None:
    sources = config["sources"]
    panels = []
    styles: dict[str, dict[str, str]] = {}
    for heading, path in sources:
        source = Path(path).read_text(encoding="utf-8")
        source, source_styles = split_styles(source)
        styles.update(source_styles)
        panels.append(
            '<section class="panel">'
            f"<h2>{html.escape(heading)}</h2>"
            f'<p class="hint">{html.escape(config.get("hint", ""))}</p>'
            f'<pre class="mermaid">{html.escape(source)}</pre>'
            "</section>"
        )
    meta = "".join(f'<span class="chip">{html.escape(m)}</span>' for m in config["meta"])
    page_html = TEMPLATE.format(
        title=html.escape(config["title"]),
        subtitle=html.escape(config["subtitle"]),
        meta=meta,
        legend=build_legend(config.get("legend", "")),
        panels="".join(panels),
        note=html.escape(config["note"]),
        footer_left=html.escape(config["footer_left"]),
        footer_right=html.escape(config["footer_right"]),
    )
    output = Path(config["output"])
    output.parent.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(
            viewport={"width": 1800, "height": 1200},
            device_scale_factor=config["scale"],
            locale="pt-BR",
        )
        await page.set_content(page_html, wait_until="networkidle")
        await page.wait_for_selector(".mermaid svg", timeout=120_000)
        await page.wait_for_timeout(2_000)
        await page.evaluate(APPLY_STYLES, styles)
        element = await page.query_selector("#page")
        fmt = config["format"]
        if fmt == "jpeg":
            await element.screenshot(path=str(output), type="jpeg", quality=92, omit_background=False)
        else:
            await element.screenshot(path=str(output), type="png", omit_background=False)
        await browser.close()
    print(f"Imagem gerada: {output}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    asyncio.run(render(config))


if __name__ == "__main__":
    main()
