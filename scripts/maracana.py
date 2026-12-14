"""Coloca a cobrinha do Platane/snk dentro de um estádio visto de cima,
com arquibancada em vermelho e preto e a cobrinha listrada.

Uso: python scripts/maracana.py ENTRADA.svg SAIDA.svg
"""
import re
import sys


def grow(svg, per_cell=2, size=12.0):
    """Faz a cobrinha crescer: um gomo novo a cada `per_cell` quadradinhos comidos."""
    dur = re.search(r"animation:none linear (\d+)ms", svg).group(1)
    head = re.search(r"@keyframes s0\{(.*?)\}\}", svg).group(1) + "}"
    frames = []
    for sel, tr in re.findall(r"([\d.,%]+)\{transform:([^}]*)\}", head):
        for pc in sel.split(","):
            frames.append((float(pc.rstrip("%")), tr))
    frames.sort()
    step = [f for f, _ in frames if f > 0][0]  # tempo de uma casa
    end = frames[-1][0]
    eats = sorted(float(x) for x in re.findall(r"@keyframes c\w+\{([\d.]+)%", svg))
    extra = len(eats) // per_cell
    css, rects = [], []
    off = (16 - size) / 2
    for i in range(extra):
        k = 4 + i
        shifted = [(min(f + k * step, end - 0.01) if 0 < f < end else f, tr) for f, tr in frames]
        kf = "".join(f"{f:.3f}%{{transform:{tr}}}" for f, tr in shifted)
        appear = eats[(i + 1) * per_cell - 1] + 0.01
        color = "#c8102e" if k % 2 == 0 else "#000000"
        css.append(f"@keyframes sx{k}{{{kf}}}"
                   f"@keyframes gx{k}{{0%,{appear - 0.01:.3f}%{{opacity:0}}{appear:.3f}%,{end - 0.01:.3f}%{{opacity:1}}{end:.3f}%,100%{{opacity:0}}}}"
                   f".s.sx{k}{{fill:{color};animation:sx{k} {dur}ms linear infinite,gx{k} {dur}ms linear infinite;opacity:0}}")
        rects.append(f'<rect class="s sx{k}" x="{off}" y="{off}" width="{size}" height="{size}" rx="{size / 2}" ry="{size / 2}"/>')
    svg = svg.replace("</style>", "".join(css) + "</style>", 1)
    first = svg.index('<rect class="s s0"')
    # gomos novos desenhados antes (por baixo) da cabeça
    return svg[:first] + "".join(reversed(rects)) + svg[first:]


src = open(sys.argv[1], encoding="utf-8").read()

# área original do snk: viewBox -16 -32 880 192 (grade em 0..848 x 0..112)
GX, GY, GW, GH = 0, 0, 848, 112
M = 26          # margem do gramado em volta da grade
S = 46          # largura da arquibancada
fx, fy, fw, fh = GX - M, GY - M, GW + 2 * M, GH + 2 * M
ox, oy, ow, oh = fx - S, fy - S, fw + 2 * S, fh + 2 * S
cx, cy = fx + fw / 2, fy + fh / 2

parts = []
# arquibancada: anéis alternando vermelho e preto
rings = 8
for i in range(rings):
    d = i * S / rings
    color = "#c8102e" if i % 2 == 0 else "#111111"
    parts.append(f'<rect x="{ox + d:.1f}" y="{oy + d:.1f}" width="{ow - 2 * d:.1f}" height="{oh - 2 * d:.1f}" '
                 f'rx="{110 - d * 1.6:.1f}" fill="{color}"/>')
# cobertura (anel externo preto fino)
parts.append(f'<rect x="{ox}" y="{oy}" width="{ow}" height="{oh}" rx="110" fill="none" stroke="#000" stroke-width="4"/>')
# gramado com faixas
parts.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="6" fill="#2f8f3a"/>')
stripes = 12
sw = fw / stripes
for i in range(0, stripes, 2):
    parts.append(f'<rect x="{fx + i * sw:.1f}" y="{fy}" width="{sw:.1f}" height="{fh}" fill="#34a043"/>')
# linhas do campo
L = 'fill="none" stroke="#ffffff" stroke-opacity=".75" stroke-width="2"'
ins = 8
lx, ly, lw, lh = fx + ins, fy + ins, fw - 2 * ins, fh - 2 * ins
pa_w, pa_h = 90, lh * 0.62
ga_w, ga_h = 34, lh * 0.32
parts += [
    f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" {L}/>',
    f'<line x1="{cx}" y1="{ly}" x2="{cx}" y2="{ly + lh}" {L}/>',
    f'<circle cx="{cx}" cy="{cy}" r="34" {L}/>',
    f'<circle cx="{cx}" cy="{cy}" r="3" fill="#fff" fill-opacity=".75"/>',
    f'<rect x="{lx}" y="{cy - pa_h / 2}" width="{pa_w}" height="{pa_h}" {L}/>',
    f'<rect x="{lx + lw - pa_w}" y="{cy - pa_h / 2}" width="{pa_w}" height="{pa_h}" {L}/>',
    f'<rect x="{lx}" y="{cy - ga_h / 2}" width="{ga_w}" height="{ga_h}" {L}/>',
    f'<rect x="{lx + lw - ga_w}" y="{cy - ga_h / 2}" width="{ga_w}" height="{ga_h}" {L}/>',
    f'<rect x="{lx - 6}" y="{cy - 14}" width="6" height="28" fill="#fff" fill-opacity=".85"/>',
    f'<rect x="{lx + lw}" y="{cy - 14}" width="6" height="28" fill="#fff" fill-opacity=".85"/>',
]
background = "".join(parts)

# cobrinha listrada: cabeça vermelha, corpo alternando preto e vermelho
style = (":root{--ce:#0000002e;--c0:#0000002e;--cb:#00000000}"
         ".s{stroke:#ffffff;stroke-width:1.2px}"
         ".s.s0,.s.s2{fill:#c8102e}.s.s1,.s.s3{fill:#000000}"
         ".u{display:none}")

out = re.sub(r'viewBox="[^"]*" width="[^"]*" height="[^"]*"',
             f'viewBox="{ox - 4} {oy - 4} {ow + 8} {oh + 8}" width="{ow + 8}" height="{oh + 8}"', src, count=1)
out = out.replace("</style>", style + "</style>", 1)
out = re.sub(r"(</style>)", r"\1" + background.replace("\\", "\\\\"), out, count=1)
out = grow(out)
# todos os gomos como bolinhas do mesmo tamanho (a cabeça um pouco maior)
out = re.sub(r'<rect class="s (s[0-3])"[^>]*/>',
             lambda m: (f'<rect class="s {m.group(1)}" x="1.5" y="1.5" width="13" height="13" rx="6.5" ry="6.5"/>'
                        if m.group(1) == "s0" else
                        f'<rect class="s {m.group(1)}" x="2" y="2" width="12" height="12" rx="6" ry="6"/>'), out)
open(sys.argv[2], "w", encoding="utf-8").write(out)
