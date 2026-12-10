"""Gera os cartões da galeria de projetos (assets/projetos/*.png) com a tela real de cada site.

Roda na mão, quando um projeto muda de cara (a Action não roda isto):

    py -X utf8 scripts/gerar_cards.py

Tira o print de cada site com o Chrome sem janela e monta o cartão escuro,
no mesmo estilo do topo. Precisa de: pip install pillow fonttools brotli
"""
import io
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
FONTE = RAIZ / "scripts" / "fonte" / "Geist-latin.woff2"
SAIDA = RAIZ / "assets" / "projetos"

# ======================= decisões num lugar só =======================
CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", "google-chrome", "chromium"]
FUNDO = (7, 8, 11)
TEXTO = (244, 245, 247)

# arquivo: (site, nome, descrição, tecnologia)
PROJETOS = {
    "chrono": ("https://andremmneves.github.io/chrono/", "CHRONO",
               "RPG de mesa autoral de viagem no tempo", "HTML, CSS E JS PURO"),
    "julia-eller": ("https://julia-eller.vercel.app", "Julia Eller",
                    "Confeitaria com pedido pelo WhatsApp", "ALPINE.JS, SUPABASE"),
    "pulso": ("https://pulso-ten-nu.vercel.app", "Pulso",
              "Assistente de carreira com IA", "NEXT.JS 16, CLAUDE API"),
    "nucleo-hub": ("https://nucleo-hub.vercel.app", "Núcleo HUB",
                   "Gestão de agência: clientes, demandas e financeiro", "NEXT.JS 16, SUPABASE"),
}

ESCALA = 2                 # desenha em 2x e reduz, pra borda sair lisa
LARG, ALT = 1000, 790      # tamanho final do cartão
MARGEM, RAIO = 22, 22
TELA = (LARG - 2 * MARGEM, round((LARG - 2 * MARGEM) * 10 / 16))  # tela em 16:10
# ======================================================================


def chrome():
    for c in CHROME:
        if Path(c).exists() or shutil.which(c):
            return c
    sys.exit("Não achei o Chrome. Ajuste a lista CHROME no topo do script.")


def print_do_site(url, destino, perfil):
    subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    f"--user-data-dir={perfil}", "--window-size=1440,900", "--force-device-scale-factor=2",
                    "--virtual-time-budget=10000", f"--screenshot={destino}", url],
                   capture_output=True, timeout=120)
    if not Path(destino).exists():
        sys.exit(f"O Chrome não gerou o print de {url}.")


def fonte(wght, tam):
    f = instantiateVariableFont(TTFont(str(FONTE)), {"wght": wght})
    f.flavor = None
    buf = io.BytesIO()
    f.save(buf)
    buf.seek(0)
    return ImageFont.truetype(buf, tam * ESCALA)


def texto_espacado(d, xy, s, f, cor, espaco):
    x, y = xy
    for c in s:
        d.text((x, y), c, font=f, fill=cor)
        x += d.textlength(c, font=f) + espaco * ESCALA


def cartao(print_png, nome, desc, tec, destino):
    E = ESCALA
    W, H = LARG * E, ALT * E
    tw, th = TELA[0] * E, TELA[1] * E
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, W - 1, H - 1), RAIO * E, fill=FUNDO + (255,), outline=TEXTO + (22,), width=E)

    tela = Image.open(print_png).convert("RGB")
    tela = tela.resize((tw, round(tela.height * tw / tela.width)), Image.LANCZOS).crop((0, 0, tw, th))
    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, tw - 1, th - 1), (RAIO - 8) * E, fill=255)
    card.paste(tela, (MARGEM * E, MARGEM * E), mask)
    d.rounded_rectangle((MARGEM * E, MARGEM * E, MARGEM * E + tw - 1, MARGEM * E + th - 1), (RAIO - 8) * E,
                        outline=TEXTO + (28,), width=E)

    y = (MARGEM + TELA[1] + 26) * E
    d.text((MARGEM * E + 6 * E, y), nome, font=fonte(500, 42), fill=TEXTO + (255,))
    d.text((MARGEM * E + 6 * E, y + 60 * E), desc, font=fonte(400, 26), fill=TEXTO + (150,))
    ft = fonte(400, 15)
    larg_tec = sum(d.textlength(c, font=ft) + 2.4 * E for c in tec) - 2.4 * E
    texto_espacado(d, (W - MARGEM * E - 6 * E - larg_tec, y + 20 * E), tec, ft, TEXTO + (120,), 2.4)

    card.resize((LARG, ALT), Image.LANCZOS).save(destino, optimize=True)
    print(f"ok: {destino.name} ({destino.stat().st_size // 1024} KB)", file=sys.stderr)


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for arq, (url, nome, desc, tec) in PROJETOS.items():
            png = Path(tmp) / f"{arq}.png"
            print_do_site(url, png, Path(tmp) / "perfil")
            cartao(png, nome, desc, tec, SAIDA / f"{arq}.png")


if __name__ == "__main__":
    main()
