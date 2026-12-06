"""Grava os vídeos curtos de demonstração da TRILHA com a interface real.

Requisitos: servidor local de demonstração (config.settings.demo) em
http://127.0.0.1:8000 e ffmpeg no PATH (ou variável FFMPEG).

O roteiro usa somente dados sintéticos, cursor desenhado na página, legendas
embutidas e um selo "demonstração". Nenhuma informação pessoal real aparece.

Uso:
    python scripts/record_demos.py            # todos os clipes
    python scripts/record_demos.py --clip a   # um clipe
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.demo")

import django  # noqa: E402

django.setup()

from django.db import connection  # noqa: E402
from playwright.sync_api import Page, sync_playwright  # noqa: E402

from accounts.models import (  # noqa: E402
    Classroom,
    EvaluationPeriod,
    TeacherEvaluation,
    User,
)

BASE = "http://127.0.0.1:8000"
RAW = Path(r"C:\dev\demo-work\raw")
OUT = ROOT / "videos"
PASSWORD = "TrilhaDemo1!"
FFMPEG = os.getenv("FFMPEG") or shutil.which("ffmpeg") or r"C:\dev\demo-tools\ffmpeg\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe"

OVERLAY_JS = r"""
() => {
  if (document.getElementById('demo-layer')) return;
  const style = document.createElement('style');
  style.textContent = `
    #demo-layer { position: fixed; inset: 0; pointer-events: none; z-index: 2147483000;
      font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; }
    #demo-cursor { position: fixed; left: 0; top: 0; width: 26px; height: 26px; margin: -13px 0 0 -13px;
      border-radius: 50%; background: rgba(36,58,49,.92); border: 3px solid #FFFDF8;
      box-shadow: 0 6px 18px rgba(0,0,0,.28); transform: translate(60px, 80px); transition: none; }
    #demo-cursor.is-click { width: 34px; height: 34px; margin: -17px 0 0 -17px; background: #E6A447; }
    #demo-spot { position: fixed; border: 3px solid #E6A447; border-radius: 14px; opacity: 0;
      transition: opacity .25s ease; box-shadow: 0 0 0 6px rgba(230,164,71,.18); }
    #demo-caption { position: fixed; left: 50%; bottom: 42px; transform: translateX(-50%) translateY(12px);
      max-width: 920px; padding: 16px 26px; border-radius: 16px; background: rgba(36,58,49,.94);
      color: #FFFDF8; font-size: 25px; line-height: 1.32; text-align: center; letter-spacing: .1px;
      opacity: 0; transition: opacity .35s ease, transform .35s ease; box-shadow: 0 18px 40px rgba(0,0,0,.25); }
    #demo-caption.is-visible { opacity: 1; transform: translateX(-50%) translateY(0); }
    #demo-badge { position: fixed; top: 18px; left: 18px; padding: 8px 14px; border-radius: 999px;
      background: rgba(250,246,238,.95); color: #216B58; font-size: 14px; font-weight: 600;
      letter-spacing: .4px; text-transform: uppercase; border: 1px solid rgba(33,107,88,.25); }
    #demo-card { position: fixed; inset: 0; display: flex; flex-direction: column; align-items: center;
      justify-content: center; gap: 18px; background: #FAF6EE; color: #243A31; text-align: center;
      opacity: 0; transition: opacity .5s ease; padding: 80px; }
    #demo-card.is-visible { opacity: 1; }
    #demo-card .eyebrow { font-size: 15px; letter-spacing: 3px; text-transform: uppercase; color: #216B58; }
    #demo-card h1 { font-family: Georgia, 'Times New Roman', serif; font-size: 58px; font-weight: 500;
      margin: 0; line-height: 1.08; max-width: 900px; }
    #demo-card p { font-size: 22px; margin: 0; color: #4B5F56; max-width: 760px; line-height: 1.4; }
    #demo-card .rule { width: 72px; height: 3px; background: #E6A447; border-radius: 3px; }
  `;
  document.head.appendChild(style);
  const layer = document.createElement('div');
  layer.id = 'demo-layer';
  layer.innerHTML = `
    <div id="demo-spot"></div>
    <div id="demo-cursor"></div>
    <div id="demo-badge">Demonstração · dados sintéticos</div>
    <div id="demo-caption"></div>
    <div id="demo-card"><p class="eyebrow"></p><h1></h1><div class="rule"></div><p class="sub"></p></div>
  `;
  document.documentElement.appendChild(layer);
  const cursor = document.getElementById('demo-cursor');
  cursor.__pos = { x: 60, y: 80 };
  const ease = t => t < .5 ? 2 * t * t : -1 + (4 - 2 * t) * t;

  window.__cursorTo = (x, y, ms = 650) => new Promise(resolve => {
    const start = cursor.__pos;
    const t0 = performance.now();
    function frame(now) {
      const p = Math.min(1, (now - t0) / ms);
      const e = ease(p);
      const cx = start.x + (x - start.x) * e;
      const cy = start.y + (y - start.y) * e;
      cursor.style.transform = `translate(${cx}px, ${cy}px)`;
      cursor.__pos = { x: cx, y: cy };
      if (p < 1) requestAnimationFrame(frame); else resolve(true);
    }
    requestAnimationFrame(frame);
  });

  window.__press = () => {
    cursor.classList.add('is-click');
    setTimeout(() => cursor.classList.remove('is-click'), 260);
  };

  window.__spot = (selector) => {
    const el = document.querySelector(selector);
    const spot = document.getElementById('demo-spot');
    if (!el) { spot.style.opacity = 0; return; }
    const r = el.getBoundingClientRect();
    spot.style.left = (r.left - 6) + 'px';
    spot.style.top = (r.top - 6) + 'px';
    spot.style.width = (r.width + 12) + 'px';
    spot.style.height = (r.height + 12) + 'px';
    spot.style.opacity = 1;
  };
  window.__spotBox = (x, y, w, h) => {
    const spot = document.getElementById('demo-spot');
    spot.style.left = (x - 6) + 'px';
    spot.style.top = (y - 6) + 'px';
    spot.style.width = (w + 12) + 'px';
    spot.style.height = (h + 12) + 'px';
    spot.style.opacity = 1;
  };
  window.__unspot = () => { document.getElementById('demo-spot').style.opacity = 0; };

  window.__caption = (text) => {
    const cap = document.getElementById('demo-caption');
    if (!text) { cap.classList.remove('is-visible'); return; }
    cap.textContent = text;
    cap.classList.add('is-visible');
  };

  window.__card = (eyebrow, title, sub, visible) => {
    const card = document.getElementById('demo-card');
    card.querySelector('.eyebrow').textContent = eyebrow;
    card.querySelector('h1').textContent = title;
    card.querySelector('.sub').textContent = sub || '';
    card.classList.toggle('is-visible', !!visible);
  };

  window.__scrollTo = (y, ms = 700) => new Promise(resolve => {
    const start = window.scrollY;
    const t0 = performance.now();
    function frame(now) {
      const p = Math.min(1, (now - t0) / ms);
      const e = ease(p);
      window.scrollTo(0, start + (y - start) * e);
      if (p < 1) requestAnimationFrame(frame); else resolve(true);
    }
    requestAnimationFrame(frame);
  });
}
"""


def resolve():
    settings = connection.settings_dict
    if not str(settings.get("NAME", "")).startswith("trilha_demo"):
        raise SystemExit("Recusado: use o banco local de demonstração.")
    current = EvaluationPeriod.objects.get(name__startswith="1º Ciclo")
    draft = EvaluationPeriod.objects.get(name__startswith="3º Ciclo")
    student = User.objects.get(email="aluno01@trilha.demo")
    pending = TeacherEvaluation.objects.filter(
        period=current,
        teaching_assignment__classroom__enrollments__student=student,
    ).exclude(participations__student=student).first()
    low = min(
        TeacherEvaluation.objects.filter(period=current),
        key=lambda evaluation: evaluation.answer_sheets.count(),
    )
    return {"current": current.pk, "draft": draft.pk, "pending": pending.pk, "low": low.pk}


def prepare(page: Page):
    page.goto(f"{BASE}/conta/entrar/", wait_until="networkidle")
    ensure(page)
    page.wait_for_timeout(300)


def ensure(page: Page):
    """Reinstala a camada de legenda/cursor (ela some a cada navegação)."""
    try:
        page.evaluate(OVERLAY_JS)
    except Exception:
        page.wait_for_load_state("domcontentloaded")
        page.evaluate(OVERLAY_JS)


def move(page: Page, x, y, ms=650):
    ensure(page)
    page.evaluate("([x, y, ms]) => window.__cursorTo(x, y, ms)", [x, y, ms])
    page.wait_for_timeout(ms + 60)


def click(page: Page, selector: str, wait=900, spot=True, delay=650):
    loc = page.locator(selector).first
    try:
        if not loc.is_visible():
            loc = page.locator(f"{selector} >> visible=true").first
    except Exception:
        loc = page.locator(f"{selector} >> visible=true").first
    loc.scroll_into_view_if_needed()
    page.wait_for_timeout(250)
    box = loc.bounding_box()
    if box:
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        move(page, cx, cy, delay)
        if spot:
            page.evaluate("([x, y, w, h]) => window.__spotBox(x, y, w, h)", [box["x"], box["y"], box["width"], box["height"]])
        page.wait_for_timeout(280)
        page.evaluate("() => window.__press()")
        page.wait_for_timeout(120)
    loc.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(wait)


def type_text(page: Page, selector: str, text: str, delay=55):
    loc = page.locator(selector).first
    box = loc.bounding_box()
    if box:
        move(page, box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, 500)
    loc.click()
    loc.type(text, delay=delay)
    page.wait_for_timeout(250)


def caption(page: Page, text, hold=2200):
    ensure(page)
    page.evaluate("(t) => window.__caption(t)", text)
    page.wait_for_timeout(hold)


def hide_caption(page: Page):
    ensure(page)
    page.evaluate("() => window.__caption('')")
    page.wait_for_timeout(320)


def unspot(page: Page):
    ensure(page)
    page.evaluate("() => window.__unspot()")


def card(page: Page, eyebrow, title, sub, hold=2600):
    ensure(page)
    page.evaluate("([e, t, s]) => window.__card(e, t, s, true)", [eyebrow, title, sub])
    page.wait_for_timeout(hold)


def hide_card(page: Page, hold=500):
    ensure(page)
    page.evaluate("() => window.__card('', '', '', false)")
    page.wait_for_timeout(hold)


def new_context(browser, name):
    RAW.mkdir(parents=True, exist_ok=True)
    context = browser.new_context(
        viewport={"width": 1280, "height": 720},
        record_video_dir=str(RAW),
        record_video_size={"width": 1280, "height": 720},
        locale="pt-BR",
    )
    context.new_page()
    return context


def finish(context, name):
    video = context.pages[0].video
    path = video.path()
    context.close()
    target = RAW / f"{name}.webm"
    if Path(path) != target:
        shutil.move(str(path), target)
    return target


def convert(source: Path, target: Path, title: str):
    OUT.mkdir(exist_ok=True)
    duration = probe_duration(source)
    filters = (
        "fps=30,scale=1280:720:flags=lanczos,"
        f"fade=t=in:st=0:d=0.4,fade=t=out:st={max(duration - 0.5, 0):.2f}:d=0.5"
    )
    cmd = [
        FFMPEG, "-y", "-i", str(source),
        "-vf", filters,
        "-c:v", "libx264", "-preset", "slow", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
        "-metadata", f"title={title}",
        str(target),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return duration


def probe_duration(path: Path) -> float:
    ffprobe = Path(FFMPEG).with_name("ffprobe.exe")
    result = subprocess.run(
        [str(ffprobe), "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def clip_a(browser, ids):
    context = new_context(browser, "clipe-a")
    page = context.pages[0]
    prepare(page)
    card(page, "Demonstração · dados sintéticos", "Resposta do estudante",
         "Da avaliação aberta à confirmação, sem expor quem respondeu.", hold=2800)
    hide_card(page)
    caption(page, "A estudante entra com o próprio acesso.", 1600)
    type_text(page, 'input[name="username"]', "aluno01@trilha.demo")
    type_text(page, 'input[name="password"]', "TrilhaDemo1!")
    click(page, 'button[type="submit"]')
    hide_caption(page)
    caption(page, "No painel, aparece a avaliação aberta do ciclo.", 2400)
    unspot(page)
    click(page, 'a:has-text("Responder")', wait=1000)
    hide_caption(page)
    caption(page, "Escala de 1 a 5, “Não se aplica” e comentário opcional.", 2000)
    keys = ["clarity", "organization", "learning_support", "communication", "overall"]
    for key, score in zip(keys, [5, 4, 5, 4, 5]):
        label = page.locator(
            f'label:has(input[name="{key}"][value="{score}"])'
        ).first
        box = label.bounding_box() if label.count() else None
        if box:
            move(page, box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, 420)
            label.click()
            page.wait_for_timeout(260)
    caption(page, "A participação é registrada; o conteúdo fica separado.", 2200)
    page.evaluate("() => window.__scrollTo(document.body.scrollHeight, 800)")
    page.wait_for_timeout(900)
    unspot(page)
    click(page, 'button:has-text("Enviar avaliação")', wait=1200)
    hide_caption(page)
    caption(page, "Confirmação: a resposta não fica ligada ao nome.", 2400)
    hide_caption(page)
    card(page, "Anonimato por desenho", "Participação e conteúdo",
         "A escola sabe que houve resposta — não quem respondeu o quê.", hold=3000)
    return finish(context, "clipe-a")


def clip_b(browser, ids):
    context = new_context(browser, "clipe-b")
    page = context.pages[0]
    prepare(page)
    card(page, "Demonstração · dados sintéticos", "Ciclo pela coordenação",
         "Questionário, participantes e revisão em um só assistente.", hold=2800)
    hide_card(page)
    caption(page, "A coordenação entra com o próprio acesso.", 1500)
    type_text(page, 'input[name="username"]', "coordenacao@trilha.demo")
    type_text(page, 'input[name="password"]', "TrilhaDemo1!")
    click(page, 'button[type="submit"]')
    hide_caption(page)
    page.goto(f"{BASE}/conta/ciclos/{ids['draft']}/configurar/questionario/", wait_until="networkidle")
    page.evaluate(OVERLAY_JS)
    page.wait_for_timeout(700)
    caption(page, "O ciclo define período, perguntas e participantes.", 2200)
    hide_caption(page)
    step = page.locator('a[href$="/configurar/vinculos/"]').first
    if step.count():
        click(page, 'a[href$="/configurar/vinculos/"]', wait=1200)
    else:
        page.goto(f"{BASE}/conta/ciclos/{ids['draft']}/configurar/vinculos/", wait_until="networkidle")
    page.evaluate(OVERLAY_JS)
    page.wait_for_timeout(600)
    caption(page, "Cada vínculo de ensino é escolhido para o ciclo.", 2200)
    unspot(page)
    page.evaluate("() => window.__scrollTo(320, 700)")
    page.wait_for_timeout(900)
    hide_caption(page)
    step = page.locator('a[href$="/configurar/revisao/"]').first
    if step.count():
        click(page, 'a[href$="/configurar/revisao/"]', wait=1300)
    else:
        page.goto(f"{BASE}/conta/ciclos/{ids['draft']}/configurar/revisao/", wait_until="networkidle")
    page.evaluate(OVERLAY_JS)
    page.wait_for_timeout(700)
    caption(page, "A revisão mostra o que o estudante vai encontrar.", 2400)
    page.evaluate("() => window.__scrollTo(260, 700)")
    page.wait_for_timeout(900)
    hide_caption(page)
    card(page, "Contexto antes do número", "O ciclo prepara a escuta",
         "Só depois de publicado o estudante vê a avaliação.", hold=2800)
    return finish(context, "clipe-b")


def clip_c(browser, ids):
    context = new_context(browser, "clipe-c")
    page = context.pages[0]
    prepare(page)
    card(page, "Demonstração · dados sintéticos", "Leitura de resultados",
         "Sinais agregados para orientar a conversa pedagógica.", hold=2800)
    hide_card(page)
    caption(page, "A coordenação abre os resultados do ciclo.", 1500)
    type_text(page, 'input[name="username"]', "coordenacao@trilha.demo")
    type_text(page, 'input[name="password"]', "TrilhaDemo1!")
    click(page, 'button[type="submit"]')
    page.goto(f"{BASE}/conta/resultados/", wait_until="networkidle")
    page.evaluate(OVERLAY_JS)
    page.wait_for_timeout(800)
    hide_caption(page)
    caption(page, "Média, distribuição e participação por recorte.", 2400)
    unspot(page)
    click(page, 'a:has-text("Por vínculo")', wait=1200)
    page.evaluate(OVERLAY_JS)
    page.wait_for_timeout(600)
    caption(page, "Cada vínculo aparece com o mínimo de cinco respostas.", 2200)
    hide_caption(page)
    page.goto(f"{BASE}/conta/avaliacoes/professor/{ids['low']}/resultados/", wait_until="networkidle")
    page.evaluate(OVERLAY_JS)
    page.wait_for_timeout(800)
    caption(page, "Abaixo de cinco respostas, o dado é ocultado.", 2600)
    page.evaluate("() => window.__scrollTo(420, 800)")
    page.wait_for_timeout(900)
    hide_caption(page)
    page.goto(f"{BASE}/conta/devolutivas/", wait_until="networkidle")
    page.evaluate(OVERLAY_JS)
    page.wait_for_timeout(700)
    caption(page, "O resultado vira devolutiva com o professor.", 2200)
    click(page, 'a:has-text("Devolutiva")', wait=1200)
    page.evaluate(OVERLAY_JS)
    page.wait_for_timeout(700)
    hide_caption(page)
    card(page, "Sinal, não veredito", "Da resposta à conversa",
         "Indicadores ajudam a formular perguntas — não a carimbar pessoas.", hold=3000)
    return finish(context, "clipe-c")


CLIPS = {
    "a": ("clipe-a-resposta-do-estudante", clip_a),
    "b": ("clipe-b-ciclo-da-coordenacao", clip_b),
    "c": ("clipe-c-leitura-de-resultados", clip_c),
}


def main():
    ids = resolve()
    selected = list(CLIPS)
    if "--clip" in sys.argv:
        selected = [sys.argv[sys.argv.index("--clip") + 1]]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for key in selected:
            name, fn = CLIPS[key]
            print(f"gravando {name} ...")
            started = time.time()
            source = fn(browser, ids)
            duration = convert(source, OUT / f"{name}.mp4", name.replace("-", " ").capitalize())
            print(f"  {OUT / (name + '.mp4')} · {duration:.1f}s · {time.time() - started:.0f}s")
        browser.close()


if __name__ == "__main__":
    main()
