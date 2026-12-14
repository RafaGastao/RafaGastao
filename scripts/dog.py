"""Gera um SVG com um cachorro correndo pelo gráfico de contribuições
e "comendo" os quadradinhos (vermelho e preto).

Uso: python scripts/dog.py USUARIO SAIDA.svg  (lê o token de GITHUB_TOKEN)
Para testar sem rede: DOG_FAKE=1 python scripts/dog.py x saida.svg
"""
import json
import os
import random
import sys
import urllib.request

CELL, GAP, PAD, TOP = 11, 3, 16, 30
STEP = CELL + GAP
SECS_PER_CELL = 0.07
PAUSE = 3.0
BG, EMPTY = "#000000", "#1c1c1c"
LEVELS = ["#1c1c1c", "#5c0a0a", "#8b0000", "#c8102e", "#ff2a2a"]
LEVEL_MAP = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
             "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{contributionLevel}}}}}}"""


def fetch(user):
    if os.environ.get("DOG_FAKE"):
        random.seed(1)
        weeks = [[random.choice([0, 0, 0, 1, 1, 2, 3, 4]) for _ in range(7)] for _ in range(53)]
        return weeks, 321
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"],
                 "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[LEVEL_MAP[d["contributionLevel"]] for d in w["contributionDays"]] for w in cal["weeks"]]
    return weeks, cal["totalContributions"]


def build(weeks, total):
    # caminho em zigue-zague: desce uma coluna, sobe a próxima
    path = []
    for x, week in enumerate(weeks):
        ys = range(len(week)) if x % 2 == 0 else reversed(range(len(week)))
        path += [(x, y) for y in ys]
    run = len(path) * SECS_PER_CELL
    dur = run + PAUSE
    pct = lambda t: f"{t / dur * 100:.3f}%"

    width = PAD * 2 + len(weeks) * STEP - GAP
    height = TOP + 7 * STEP - GAP + PAD
    css, rects = [], []
    for i, (x, y) in enumerate(path):
        lvl = weeks[x][y]
        px, py = PAD + x * STEP, TOP + y * STEP
        if lvl == 0:
            rects.append(f'<rect x="{px}" y="{py}" width="{CELL}" height="{CELL}" rx="2" fill="{EMPTY}"/>')
            continue
        t = (i + 1) * SECS_PER_CELL
        css.append(f"@keyframes c{i}{{0%,{pct(t - 0.001)}{{fill:{LEVELS[lvl]}}}"
                   f"{pct(t)},99.9%{{fill:{EMPTY}}}}}.c{i}{{animation:c{i} {dur:.2f}s linear infinite}}")
        rects.append(f'<rect class="c{i}" x="{px}" y="{py}" width="{CELL}" height="{CELL}" rx="2" fill="{LEVELS[lvl]}"/>')

    # posição do cachorro em cada célula
    frames = []
    for i, (x, y) in enumerate(path):
        cx, cy = PAD + x * STEP + CELL / 2, TOP + y * STEP + CELL / 2
        frames.append(f"{pct(i * SECS_PER_CELL)}{{transform:translate({cx:.1f}px,{cy:.1f}px)}}")
    lx, ly = path[-1]
    frames.append(f"100%{{transform:translate({PAD + lx * STEP + CELL / 2:.1f}px,{TOP + ly * STEP + CELL / 2:.1f}px)}}")
    css.append("@keyframes dog{" + "".join(frames) + "}"
               f".dog{{animation:dog {dur:.2f}s steps(1,end) infinite}}"
               "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}}"
               ".bob{animation:bob .28s ease-in-out infinite}")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<style>{''.join(css)}</style>
<rect width="100%" height="100%" rx="6" fill="{BG}"/>
<text x="{PAD}" y="19" fill="#bbbbbb" font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="12">{total} contribuições no último ano</text>
{''.join(rects)}
<g class="dog"><g class="bob"><text x="0" y="0" font-size="22" text-anchor="middle" dominant-baseline="central" transform="scale(-1,1)">🐕</text></g></g>
</svg>
"""


if __name__ == "__main__":
    user, out = sys.argv[1], sys.argv[2]
    weeks, total = fetch(user)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(build(weeks, total))
