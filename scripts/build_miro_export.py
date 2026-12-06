"""Monta o material para o board do Miro.

Para cada tela, página de erro e mensagem de email, cria um "cartão"
(imagem 1440 px de largura com cabeçalho verde, seção e título) e organiza
tudo em:

- `capturas/miro/TRILHA-telas-completas-miro.pdf` — um arquivo único,
  uma página por cartão, pronto para Upload > Extract pages no Miro;
- `capturas/miro/pacotes/*.zip` — os mesmos cartões em PNG, numerados na
  ordem de leitura, para arrastar em blocos para o board;
- `capturas/miro/cartoes/*.png` — os cartões soltos, em alta resolução.

Uso:
    .\\.venv\\Scripts\\python.exe scripts\\build_miro_export.py
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from io import BytesIO
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CAPTURAS = ROOT / "capturas"
OUT = CAPTURAS / "miro"
CARDS = OUT / "cartoes"
PACOTES = OUT / "pacotes"

CARD_W = 1440
HEADER_H = 104
PAD = 40
GAP = 28
IMAGE_W = CARD_W - PAD * 2
SLICE_H = 2400
SLICE_OVERLAP = 80

GREEN = "#216B58"
GOLD = "#E6A447"
CREAM = "#F7EFE1"
DEEP = "#243A31"
MUTED = "#DCE8D4"

TITLE_FONT = "C:/Windows/Fonts/georgia.ttf"
LABEL_FONT = "C:/Windows/Fonts/segoeuib.ttf"
SMALL_FONT = "C:/Windows/Fonts/segoeui.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


SECTIONS = [
    ("publico", "PÚBLICO", [
        ("landing", "Landing page"),
        ("login", "Entrar na TRILHA"),
        ("cadastro", "Pedido de cadastro de escola"),
        ("recuperar-senha", "Recuperar senha"),
    ]),
    ("coordenacao", "COORDENAÇÃO", [
        ("coordenacao-painel", "Painel da coordenação"),
        ("coordenacao-painel-ajuda", "Painel · ajuda lateral"),
        ("coordenacao-perfil", "Perfil da coordenação"),
        ("coordenacao-escola", "Dados da escola"),
        ("coordenacao-usuarios", "Pessoas da escola"),
        ("coordenacao-convite", "Convidar pessoa"),
        ("coordenacao-usuario-editar", "Editar pessoa"),
        ("coordenacao-estrutura", "Estrutura pedagógica"),
        ("coordenacao-estrutura-turma-nova", "Nova turma"),
        ("coordenacao-estrutura-disciplina-nova", "Nova disciplina"),
        ("coordenacao-estrutura-vinculo-novo", "Novo vínculo de ensino"),
        ("coordenacao-ciclos", "Ciclos de escuta"),
        ("coordenacao-ciclo-detalhe", "Ciclo aberto · detalhe"),
        ("coordenacao-ciclo-rascunho", "Ciclo em rascunho · detalhe"),
        ("coordenacao-ciclo-novo", "Novo ciclo"),
        ("coordenacao-ciclo-questionario", "Ciclo · questionário"),
        ("coordenacao-ciclo-participantes", "Ciclo · participantes"),
        ("coordenacao-ciclo-revisao", "Ciclo · revisão final"),
        ("coordenacao-ciclo-previa", "Ciclo · prévia do questionário"),
        ("coordenacao-resultados", "Resultados · visão geral"),
        ("coordenacao-resultados-vinculo", "Resultados por vínculo"),
        ("coordenacao-resultados-professor", "Resultados por professor"),
        ("coordenacao-resultados-disciplina", "Resultados por disciplina"),
        ("coordenacao-resultados-turma", "Resultados por turma"),
        ("coordenacao-resultados-comparar", "Resultados · comparar"),
        ("coordenacao-resultados-insuficientes", "Resultados insuficientes"),
        ("coordenacao-moderacao", "Moderação de comentários"),
        ("coordenacao-lembretes", "Lembretes automáticos"),
        ("coordenacao-lembretes-previa", "Lembretes · prévia do email"),
        ("coordenacao-devolutivas", "Devolutivas"),
        ("coordenacao-devolutiva-detalhe", "Devolutiva · conversa"),
        ("coordenacao-devolutiva-nova", "Nova devolutiva"),
        ("coordenacao-avisos", "Avisos da escola"),
    ]),
    ("professor", "PROFESSOR", [
        ("professor-painel", "Painel do professor"),
        ("professor-painel-ajuda", "Painel · ajuda lateral"),
        ("professor-perfil", "Perfil do professor"),
        ("professor-meus-resultados", "Meus resultados"),
        ("professor-resultado-avaliacao", "Resultado de uma avaliação"),
        ("professor-turmas-e-alunos", "Turmas e alunos"),
        ("professor-turma-alunos", "Turma · alunos"),
        ("professor-devolutivas", "Devolutivas do professor"),
        ("professor-devolutiva-detalhe", "Devolutiva · conversa"),
        ("professor-incluir-aluno", "Incluir aluno na turma"),
    ]),
    ("aluno", "ALUNO", [
        ("aluno-painel", "Painel do aluno"),
        ("aluno-painel-ajuda", "Painel · ajuda lateral"),
        ("aluno-minhas-avaliacoes", "Minhas avaliações"),
        ("aluno-avaliacao", "Responder uma avaliação"),
        ("aluno-painel-turmas", "Painel · minhas turmas"),
        ("aluno-painel-avisos", "Painel · avisos"),
        ("aluno-avisos", "Avisos da escola"),
        ("aluno-perfil", "Perfil do aluno"),
        ("aluno-avaliacao-coordenacao", "Avaliação da coordenação"),
    ]),
    ("administracao", "ADMINISTRAÇÃO", [
        ("admin-painel", "Painel da administração"),
        ("admin-escolas", "Escolas cadastradas"),
        ("admin-escola-detalhe", "Detalhe da escola"),
        ("admin-modo-demonstrativo", "Modo demonstrativo"),
        ("admin-cadastros", "Cadastros pendentes"),
    ]),
]

ERROR_TITLES = {
    "403": "Acesso reservado (403)",
    "404": "Página não encontrada (404)",
    "500": "Instabilidade temporária (500)",
    "ativacao-expirada": "Convite expirado (410)",
    "confirmacao-email-invalida": "Confirmação de email inválida (410)",
    "cadastro-pendente": "Cadastro aguardando aprovação",
}


def make_card(index, total, section, title, img):
    card_h = HEADER_H + GAP + PAD
    scale = min(1.0, IMAGE_W / img.width)
    if scale < 1.0:
        img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)
    card = Image.new("RGB", (CARD_W, card_h + img.height), CREAM)
    draw = ImageDraw.Draw(card)
    draw.rectangle([0, 0, CARD_W, HEADER_H], fill=GREEN)
    draw.rectangle([0, HEADER_H - 5, CARD_W, HEADER_H], fill=GOLD)

    draw.text((PAD, 20), f"TRILHA · {section}", font=font(LABEL_FONT, 15), fill=MUTED)
    title_font = font(TITLE_FONT, 34)
    while draw.textlength(title, font=title_font) > CARD_W - PAD * 2 - 160 and title_font.size > 22:
        title_font = font(TITLE_FONT, title_font.size - 2)
    draw.text((PAD, 44), title, font=title_font, fill=CREAM)
    counter = f"{index:02d} / {total}"
    draw.text((CARD_W - PAD - draw.textlength(counter, font=font(SMALL_FONT, 16)), 62),
              counter, font=font(SMALL_FONT, 16), fill=MUTED)

    top = HEADER_H + GAP
    x = (CARD_W - img.width) // 2
    draw.rectangle([x - 1, top - 1, x + img.width, top + img.height], outline="#D7D2C7")
    card.paste(img, (x, top))
    return card


def slices(title, image_path):
    """Quebra telas muito longas em cartões de altura legível."""
    img = Image.open(image_path).convert("RGB")
    if img.width != IMAGE_W:
        ratio = IMAGE_W / img.width
        img = img.resize((IMAGE_W, round(img.height * ratio)), Image.LANCZOS)
    if img.height <= SLICE_H:
        return [(title, img)]
    step = SLICE_H - SLICE_OVERLAP
    parts = []
    top = 0
    while top < img.height:
        bottom = min(top + SLICE_H, img.height)
        parts.append(img.crop((0, top, img.width, bottom)))
        if bottom == img.height:
            break
        top += step
    return [(f"{title} ({number}/{len(parts)})", part) for number, part in enumerate(parts, start=1)]


def build_items():
    items = []
    for key, section, screens in SECTIONS:
        for slug, title in screens:
            path = CAPTURAS / f"{slug}-1440.png"
            if not path.exists():
                raise SystemExit(f"Falta a captura {path.name}")
            items.append({"section": section, "key": key, "slug": slug, "title": title, "image": path})
    errors_json = CAPTURAS / "erros.json"
    if errors_json.exists():
        for entry in json.loads(errors_json.read_text(encoding="utf-8")):
            slug = entry["slug"]
            items.append({
                "section": "PÁGINAS DE ERRO", "key": "erros", "slug": f"erro-{slug}",
                "title": ERROR_TITLES.get(slug, entry["title"]),
                "image": CAPTURAS / "erros" / f"erro-{slug}-1440.png",
            })
    emails_json = CAPTURAS / "emails.json"
    if emails_json.exists():
        for entry in json.loads(emails_json.read_text(encoding="utf-8")):
            slug = entry["slug"]
            items.append({
                "section": "MENSAGENS DE EMAIL", "key": "emails", "slug": f"email-{slug}",
                "title": entry["title"],
                "image": CAPTURAS / "emails" / f"email-{slug}-1440.png",
            })
    return items


def cover():
    height = 1600
    img = Image.new("RGB", (CARD_W, height), CREAM)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, CARD_W, 12], fill=GOLD)
    draw.rectangle([0, 12, 24, height], fill=GREEN)
    draw.text((120, 180), "TRILHA · ESCUTA QUE VIRA CAMINHO", font=font(LABEL_FONT, 20), fill=GREEN)
    draw.text((120, 260), "Telas da aplicação", font=font(TITLE_FONT, 96), fill=DEEP)
    draw.text((120, 400), "Público · coordenação · professor · aluno · administração",
              font=font(SMALL_FONT, 30), fill="#59685F")
    draw.text((120, 450), "Páginas de erro e mensagens de email", font=font(SMALL_FONT, 30), fill="#59685F")
    draw.rectangle([120, 560, 1320, 566], fill="#D7D2C7")
    lines = [
        "Como usar este arquivo no Miro",
        "1. Baixe o PDF e, no board, use Upload > My device.",
        "2. No menu de contexto do arquivo, escolha Extract pages.",
        "3. Selecione todas as páginas e use Arrange > Grid (6 colunas sugeridas).",
        "4. Cada cartão traz seção, título e a tela completa em ordem de leitura.",
        "Para detalhes em alta resolução, arraste os PNGs de pacotes/ em blocos por seção.",
    ]
    y = 620
    for position, line in enumerate(lines):
        f = font(LABEL_FONT if position == 0 else SMALL_FONT, 30 if position == 0 else 26)
        draw.text((120, y), line, font=f, fill=DEEP if position == 0 else "#59685F")
        y += 62 if position == 0 else 48
    draw.text((120, height - 90), "Capturas geradas em 06/12/2026 contra o banco local de demonstração.",
              font=font(SMALL_FONT, 20), fill="#59685F")
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CARDS.mkdir(parents=True, exist_ok=True)
    PACOTES.mkdir(parents=True, exist_ok=True)
    for old in CARDS.glob("*.png"):
        old.unlink()
    items = build_items()
    pages = []
    for item in items:
        for number, (title, image) in enumerate(slices(item["title"], item["image"]), start=1):
            pages.append({
                "section": item["section"], "key": item["key"],
                "slug": item["slug"] if number == 1 else f"{item['slug']}-parte-{number}",
                "title": title, "image": image, "source": item["image"],
            })
    total = len(pages) + 1
    print(f"{len(items)} telas -> {len(pages)} cartões + capa = {total} páginas")

    pdf = fitz.open()
    index = []
    counter = 0

    def add_page(card, name):
        nonlocal counter
        counter += 1
        png_path = CARDS / name
        card.save(png_path, optimize=True)
        page = pdf.new_page(width=card.width * 0.75, height=card.height * 0.75)
        buffer = BytesIO()
        card.save(buffer, format="JPEG", quality=82, optimize=True, progressive=True)
        page.insert_image(page.rect, stream=buffer.getvalue())
        return png_path

    add_page(cover(), "00-capa.png")
    for number, item in enumerate(pages, start=1):
        name = f"{number:02d}-{item['key']}-{slugify(item['slug'])}.png"
        card = make_card(number, total - 1, item["section"], item["title"], item["image"])
        add_page(card, name)
        index.append({
            "page": number + 1, "file": name, "section": item["section"],
            "title": item["title"], "source": item["source"].relative_to(ROOT).as_posix(),
        })

    pdf_path = OUT / "TRILHA-telas-completas-miro.pdf"
    pdf.set_metadata({"title": "TRILHA — telas da aplicação", "author": "TRILHA", "subject": "Board do Miro"})
    pdf.save(pdf_path, garbage=3, deflate=True)
    pdf.close()

    # cartões em alta resolução e pacotes por seção
    packages = {"01-publico-coordenacao": [], "02-professor-aluno-administracao": [], "03-erros-emails": []}
    for number, item in enumerate(pages, start=1):
        name = f"{number:02d}-{item['key']}-{slugify(item['slug'])}.png"
        if not (CARDS / name).exists():
            make_card(number, total - 1, item["section"], item["title"], item["image"]).save(CARDS / name, optimize=True)
        group = ("01-publico-coordenacao" if item["key"] in {"publico", "coordenacao"}
                 else "02-professor-aluno-administracao" if item["key"] in {"professor", "aluno", "administracao"}
                 else "03-erros-emails")
        packages[group].append(CARDS / name)
    for group, files in packages.items():
        with zipfile.ZipFile(PACOTES / f"{group}.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path in files:
                archive.write(path, arcname=path.name)

    (OUT / "indice-miro.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"PDF: {pdf_path.name} ({pdf_path.stat().st_size / 1048576:.1f} MB)")
    for group in packages:
        path = PACOTES / f"{group}.zip"
        print(f"pacote {path.name}: {path.stat().st_size / 1048576:.1f} MB ({len(packages[group])} cartões)")


if __name__ == "__main__":
    sys.exit(main())
