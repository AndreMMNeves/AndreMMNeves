"""Gera o topo do perfil (hero.svg): nome, uma esfera em linhas girando e os números do GitHub.

A GitHub Action roda isto duas vezes por dia, então os números ficam em dia.
Texto, cores e números fixos estão no bloco "decisões num lugar só".

    py -X utf8 scripts/gerar_topo.py                     # grava dist/hero.svg (fora do git)
    py -X utf8 scripts/gerar_topo.py --saida outro/lugar.svg

Os números vêm da API do GitHub pelo `gh` (precisa estar logado ou ter GH_TOKEN).
O texto sai desenhado (path), então o SVG não depende de fonte no navegador.
Fonte: Geist (SIL Open Font License), só o recorte latino.
Precisa de: pip install fonttools brotli
"""
import argparse
import json
import math
import random
import re
import subprocess
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

RAIZ = Path(__file__).resolve().parent.parent
FONTE = RAIZ / "scripts" / "fonte" / "Geist-latin.woff2"

# ======================= decisões num lugar só =======================
USUARIO = "AndreMMNeves"
W, H = 1200, 640
FUNDO = "#07080b"
TEXTO = "#f4f5f7"
BRILHO = "#2250f4"        # o azul do portfólio, só no brilho atrás da esfera

NOME = ("ANDRÉ", "NEVES")
CARGO = ("DESENVOLVEDOR FULL-STACK", "CEO DA TCHAN ARTS")
BOTAO = "VER PORTFÓLIO"
LOCAL = "SÃO PAULO, BRASIL"

# Se a API falhar, sai com estes números (e a Action avisa no log).
CONTRIBUICOES_RESERVA, DIAS_RESERVA = 2125, 197
PROJETOS_ENTREGUES = "34+"

ESFERA = (870, 326, 192)  # centro x, centro y, raio
# ======================================================================


def numeros():
    q = ('{ user(login:"%s"){ contributionsCollection{ contributionCalendar{ totalContributions '
         'weeks{ contributionDays{ contributionCount } } } } } }' % USUARIO)
    try:
        r = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"],
                           capture_output=True, text=True, check=True, timeout=60)
        cal = json.loads(r.stdout)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        dias = sum(1 for w in cal["weeks"] for d in w["contributionDays"] if d["contributionCount"] > 0)
        return cal["totalContributions"], dias
    except Exception as e:  # sem gh, sem rede ou API fora: segue com a reserva, mas avisa
        print(f"::warning::Não li as contribuições do GitHub ({e}). O topo saiu com os números de reserva.",
              file=sys.stderr)
        return CONTRIBUICOES_RESERVA, DIAS_RESERVA


def milhar(n):
    return f"{n:,}".replace(",", ".")


# ---------- texto desenhado ----------
_cache = {}


def _fonte(wght):
    if wght not in _cache:
        f = instantiateVariableFont(TTFont(str(FONTE)), {"wght": wght})
        _cache[wght] = (f.getBestCmap(), f.getGlyphSet(), f["head"].unitsPerEm)
    return _cache[wght]


def _num(d):
    return re.sub(r"-?\d+\.\d+", lambda m: f"{float(m.group()):.1f}".rstrip("0").rstrip("."), d)


def largura(texto, tam, wght, espaco=0.0):
    cmap, gs, upm = _fonte(wght)
    return sum(gs[cmap[ord(c)]].width for c in texto) * tam / upm + espaco * (len(texto) - 1)


def txt(texto, x, y, tam, wght, espaco=0.0, anchor="start", cor=TEXTO, op=1.0):
    cmap, gs, upm = _fonte(wght)
    esc = tam / upm
    if anchor != "start":
        L = largura(texto, tam, wght, espaco)
        x = x - L / 2 if anchor == "middle" else x - L
    partes, cur = [], x
    for c in texto:
        n = cmap[ord(c)]
        pen = SVGPathPen(gs)
        gs[n].draw(TransformPen(pen, (esc, 0, 0, -esc, cur, y)))
        if pen.getCommands():
            partes.append(pen.getCommands())
        cur += gs[n].width * esc + espaco
    o = f' fill-opacity="{op}"' if op != 1 else ""
    return f'<path fill="{cor}"{o} d="{_num(" ".join(partes))}"/>'


# ---------- peças ----------
def esfera():
    cx, cy, R = ESFERA
    orb = f'M{cx - 310} {cy} a310 70 0 1 0 620 0 a310 70 0 1 0 -620 0'
    anel = (f'<path d="{orb}" fill="none" stroke="{TEXTO}" stroke-opacity=".2" stroke-width="1"/>'
            f'<path class="sat" d="{orb}" pathLength="1" fill="none" stroke="{TEXTO}" stroke-width="5" stroke-linecap="round"/>')
    p = []
    # 1. o anel inteiro, por trás do planeta
    p.append(f'<g transform="rotate(-16 {cx} {cy})" opacity=".5">{anel}</g>')
    # 2. o planeta: disco escuro que esconde a metade de trás do anel
    p.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#planeta)"/>')
    # paralelos: elipses achatadas, como uma esfera vista um pouco de cima
    for graus in (-60, -40, -20, 0, 20, 40, 60):
        f = math.radians(graus)
        rx = R * math.cos(f)
        p.append(f'<ellipse cx="{cx}" cy="{cy - R * math.sin(f):.1f}" rx="{rx:.1f}" ry="{rx * .18:.1f}" '
                 f'fill="none" stroke="{TEXTO}" stroke-opacity=".13" stroke-width="1"/>')
    # meridianos: círculos achatados que giram (scaleX de 1 a -1 e volta).
    # O transform fixo é a posição de cada um quando a animação não roda.
    n = 9
    for i in range(n):
        atraso = -24 * i / n
        fixo = math.cos(math.pi * i / n)
        p.append(f'<ellipse class="mer" cx="{cx}" cy="{cy}" rx="{R}" ry="{R}" fill="none" stroke="{TEXTO}" '
                 f'stroke-opacity=".2" stroke-width="1" style="transform:scaleX({fixo:.3f});animation-delay:{atraso:.2f}s"/>')
    p.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{TEXTO}" stroke-opacity=".32" stroke-width="1.2"/>')
    # 3. a metade da frente do anel, por cima do planeta
    p.append(f'<g transform="rotate(-16 {cx} {cy})"><g clip-path="url(#frente)">{anel}</g></g>')
    return "".join(p)


def estrelas():
    rnd = random.Random(7)  # semente fixa: o céu é o mesmo a cada geração
    out = []
    for i in range(90):
        x, y = rnd.uniform(10, W - 10), rnd.uniform(10, H - 10)
        r = rnd.choice((.6, .8, 1, 1.2, 1.6))
        op = rnd.uniform(.12, .55)
        pisca = i % 6 == 0
        cls = ' class="pisca"' if pisca else ""
        st = f' style="animation-delay:{-rnd.uniform(0, 6):.1f}s"' if pisca else ""
        out.append(f'<circle{cls} cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{TEXTO}" fill-opacity="{op:.2f}"{st}/>')
    return "".join(out)


def gerar(saida):
    contribuicoes, dias = numeros()
    print(f"contribuições: {contribuicoes}, dias com código: {dias}", file=sys.stderr)
    cx, cy, R = ESFERA
    x0 = 84

    css = """
.mer { transform-box: fill-box; transform-origin: center; animation: gira 24s ease-in-out infinite alternate; }
@keyframes gira { from { transform: scaleX(1); } to { transform: scaleX(-1); } }
.sat { stroke-dasharray: .006 .994; animation: orbita 18s linear infinite; }
@keyframes orbita { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
.pisca { animation: pisca 5s ease-in-out infinite; }
@keyframes pisca { 50% { fill-opacity: .9; } }
.entra { animation: entra 1.4s cubic-bezier(.2,.7,.2,1) backwards; }
@keyframes entra { from { opacity: 0; transform: translateY(14px); } }
.surge { animation: surge 2.4s ease-out backwards; }
@keyframes surge { from { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } .sat { display: none; } }
"""
    # nome em caixa alta bem espaçada, em duas linhas
    nome = [txt(NOME[0], x0, 236, 92, 300, espaco=24), txt(NOME[1], x0, 336, 92, 300, espaco=24)]
    cargo = [txt(CARGO[0], x0 + 2, 428, 19, 400, espaco=5, op=.75),
             txt(CARGO[1], x0 + 2, 460, 19, 400, espaco=5, op=.75)]
    larg_b = largura(BOTAO, 14, 500, 3.4) + 64
    botao = (f'<rect x="{x0 + 1}" y="494" width="{larg_b:.0f}" height="46" rx="23" fill="none" stroke="{TEXTO}" '
             f'stroke-opacity=".7" stroke-width="1.2"/>' + txt(BOTAO, x0 + 33, 522, 14, 500, espaco=3.4))

    # números no rodapé, separados por fios
    stats = [(milhar(contribuicoes), "CONTRIBUIÇÕES EM 12 MESES"), (str(dias), "DIAS COM CÓDIGO NO ANO"),
             (PROJETOS_ENTREGUES, "PROJETOS ENTREGUES")]
    rod, x = [], x0
    for i, (v, rot) in enumerate(stats):
        if i:
            rod.append(f'<rect x="{x - 26:.0f}" y="578" width="1" height="26" fill="{TEXTO}" fill-opacity=".22"/>')
        rod.append(txt(v, x, 598, 22, 500, espaco=.5))
        xv = x + largura(v, 22, 500, .5) + 12
        rod.append(txt(rot, xv, 597, 13, 400, espaco=2.4, op=.6))
        x = xv + largura(rot, 13, 400, 2.4) + 50

    marca = (f'<circle cx="{x0 + 22}" cy="92" r="22" fill="none" stroke="{TEXTO}" stroke-opacity=".8" stroke-width="1.2"/>'
             + txt("AN", x0 + 22, 98, 15, 500, espaco=1.5, anchor="middle")
             + txt(LOCAL, W - x0, 97, 13, 400, espaco=3.2, anchor="end", op=.6))

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">André Neves</title>
<desc id="d">Desenvolvedor full-stack, CEO da Tchan Arts. {milhar(contribuicoes)} contribuições em 12 meses, {dias} dias com código no ano, {PROJETOS_ENTREGUES} projetos entregues.</desc>
<defs>
<radialGradient id="luz" cx="{cx}" cy="{cy}" r="{R * 2.1:.0f}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="{BRILHO}" stop-opacity=".42"/><stop offset=".45" stop-color="{BRILHO}" stop-opacity=".12"/><stop offset="1" stop-color="{BRILHO}" stop-opacity="0"/></radialGradient>
<radialGradient id="vinheta" cx="50%" cy="45%" r="75%"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>
<radialGradient id="planeta" cx="{cx - R * .35:.0f}" cy="{cy - R * .45:.0f}" r="{R * 1.5:.0f}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#1a2440"/><stop offset=".6" stop-color="#0b0e18"/><stop offset="1" stop-color="{FUNDO}"/></radialGradient>
<clipPath id="frente"><rect x="{cx - 400}" y="{cy}" width="800" height="300"/></clipPath>
<clipPath id="moldura"><rect width="{W}" height="{H}" rx="24"/></clipPath>
</defs>
<style>{css}</style>
<g clip-path="url(#moldura)">
<rect width="{W}" height="{H}" fill="{FUNDO}"/>
<rect width="{W}" height="{H}" fill="url(#luz)"/>
<g>{estrelas()}</g>
<g class="surge">{esfera()}</g>
<rect width="{W}" height="{H}" fill="url(#vinheta)"/>
<g class="entra">{marca}</g>
<g class="entra" style="animation-delay:.15s">{"".join(nome)}</g>
<rect class="entra" style="animation-delay:.35s" x="{x0 + 2}" y="372" width="120" height="1.2" fill="{TEXTO}" fill-opacity=".6"/>
<g class="entra" style="animation-delay:.45s">{"".join(cargo)}</g>
<g class="entra" style="animation-delay:.6s">{botao}</g>
<g class="entra" style="animation-delay:.8s">{"".join(rod)}</g>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" stroke="{TEXTO}" stroke-opacity=".08"/>
</svg>
"""
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(svg, encoding="utf-8", newline="\n")
    print(f"ok: {saida} ({len(svg) // 1024} KB)", file=sys.stderr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default=str(RAIZ / "dist" / "hero.svg"))
    gerar(Path(ap.parse_args().saida))
