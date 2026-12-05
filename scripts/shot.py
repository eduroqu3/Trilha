"""Captura páginas arbitrárias da área interna em uma largura.

Uso: python scripts/shot.py 1440 "/conta/ciclos/2/" "/conta/ciclos/1/configurar/questionario/"
Com outro perfil: python scripts/shot.py 1440 --as seed-docente-1@example.test --prefix docente "/conta/painel/"
"""
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "capturas" / "inspecao"
OUT.mkdir(parents=True, exist_ok=True)
EMAIL = "seed-coordenacao@example.test"
PASSWORD = "Trilha"


def slug(url):
    return url.strip("/").replace("/", "-").replace("?", "-").replace("&", "-").replace("=", "-") or "home"


def main(width, urls, email=EMAIL, prefix="", password=PASSWORD):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": width, "height": 1000}, locale="pt-BR")
        page = context.new_page()
        page.goto(f"{BASE}/conta/entrar/", wait_until="networkidle")
        page.fill('input[name="username"]', email)
        page.fill('input[name="password"]', password)
        page.click('button[type="submit"]')
        page.wait_for_load_state("networkidle")
        for url in urls:
            page.goto(f"{BASE}{url}", wait_until="networkidle")
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(300)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
            name = f"{prefix + '-' if prefix else ''}{slug(url)}-{width}.png"
            path = OUT / name
            page.screenshot(path=str(path), full_page=True)
            print(path.name)
        browser.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    width = int(args.pop(0))
    email = EMAIL
    password = PASSWORD
    prefix = ""
    while args and args[0].startswith("--"):
        flag = args.pop(0)
        if flag == "--as":
            email = args.pop(0)
        elif flag == "--password":
            password = args.pop(0)
        elif flag == "--prefix":
            prefix = args.pop(0)
    main(width, args, email, prefix, password)
