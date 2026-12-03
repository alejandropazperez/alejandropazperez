#!/usr/bin/env python3
"""Builds the profile README assets: two terminal windows, in dark and light.

Usage: build.py <contributions.json> [--preview]

The JSON is the raw answer of the GitHub GraphQL API for
contributionsCollection.contributionCalendar, under `viewer` or `user`.
"""
import base64
import datetime
import json
import math
import pathlib
import sys

OUT = pathlib.Path(__file__).parent
ASSETS = OUT / "assets"

SANS = "ui-sans-serif,-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
CHAR = 7.8  # approximate advance of a 13 px monospace glyph
W = 840
PAD = 28

THEMES = {
    # frame / panel follow the DM panel: a soft surface, and a card on top of it.
    "dark": dict(card="#0a0a0a", bar="#141414", frame="#111111", panel="#171717", node="#0d0d0d",
                 border="#2a2a2a", fg="#fafafa", muted="#a1a1a1", faint="#3f3f3f", accent="#22d3ee",
                 empty="#262626"),
    "light": dict(card="#ffffff", bar="#f5f5f5", frame="#f7f7f7", panel="#ffffff", node="#f5f5f5",
                  border="#e5e5e5", fg="#0a0a0a", muted="#737373", faint="#d4d4d4", accent="#0891b2",
                  empty="#ededed"),
}
FRAME_X, FRAME_W, FRAME_PAD, FRAME_HEAD = PAD, W - 2 * PAD, 4, 36
PANEL_X, PANEL_W = FRAME_X + FRAME_PAD, FRAME_W - 2 * FRAME_PAD
STACK = ["Go", "C++", "Swift", "TypeScript",
         "React", "Flutter", "React Native", "PostgreSQL",
         "TimescaleDB", "NATS", "MQTT", "LoRaWAN",
         "BLE", "ESP32", "Raspberry Pi", "Docker"]
WEEKDAYS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"]
MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

BASE_CSS = f"""
.s{{font-family:{SANS}}}.m{{font-family:{MONO}}}
.r{{animation:in .35s ease-out both}}
.type{{animation:type .5s steps(12,end) both}}
.caret{{animation:blink 1.1s steps(1,end) infinite}}
@keyframes in{{from{{opacity:0}}}}
@keyframes type{{from{{transform:translateX(0);opacity:1}}99%{{opacity:1}}}}
@keyframes blink{{50%{{opacity:0}}}}
"""
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.cover{display:none}}"


def window(t, height, title, label, css, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" role="img" aria-label="{label}">
<style>{BASE_CSS}{css}{REDUCED}</style>
<rect x=".5" y=".5" width="{W - 1}" height="{height - 1}" rx="18" fill="{t['card']}" stroke="{t['border']}"/>
<path d="M.5 40.5V18.5a18 18 0 0 1 18-18h{W - 37}a18 18 0 0 1 18 18v22z" fill="{t['bar']}" stroke="{t['border']}"/>
<circle cx="26" cy="20.5" r="5.5" fill="{t['faint']}"/><circle cx="45" cy="20.5" r="5.5" fill="{t['faint']}"/><circle cx="64" cy="20.5" r="5.5" fill="{t['faint']}"/>
<text class="m" x="{W / 2}" y="25" font-size="12" text-anchor="middle" fill="{t['muted']}">{title}</text>
{body}
</svg>
"""


def command(t, y, text, at):
    """A prompt line that types itself: a cover slides off the text in steps."""
    width = len(text) * CHAR + 6
    x = PAD + 2 * CHAR
    return (
        f'<g class="r" style="animation-delay:{at:.2f}s">'
        f'<text class="m" x="{PAD}" y="{y}" font-size="13" fill="{t["accent"]}">$</text>'
        f'<text class="m" x="{x:.1f}" y="{y}" font-size="13" fill="{t["fg"]}">{text}</text>'
        f'<rect class="cover type" x="{x - 2:.1f}" y="{y - 14}" width="{width:.0f}" height="20" fill="{t["card"]}" '
        f'style="opacity:0;transform:translateX({width:.0f}px);animation-delay:{at:.2f}s"/></g>')


def caret(t, y, at):
    return (f'<g class="r" style="animation-delay:{at:.2f}s">'
            f'<text class="m" x="{PAD}" y="{y}" font-size="13" fill="{t["accent"]}">$</text>'
            f'<rect class="caret" x="{PAD + 2 * CHAR:.1f}" y="{y - 12}" width="8" height="15" rx="1.5" fill="{t["fg"]}"/></g>')


def chirp_path(x0, x1, y, amp, symbols=3):
    """LoRa-style up-chirps: the frequency ramps up and wraps."""
    width = (x1 - x0) / symbols
    pts = []
    for i in range(int((x1 - x0) * 2) + 1):
        x = x0 + i / 2
        u = ((x - x0) % width) / width
        phase = 2 * math.pi * (1.5 * u + 9 * u * u)
        envelope = min(1.0, u * 12, (1 - u) * 12)
        pts.append(f"{x:.1f},{y - amp * envelope * math.sin(phase):.1f}")
    return "M" + " L".join(pts)


def frame(t, y, title, badge, panel_h, inner):
    """The DM Frame: header on the soft surface, content in a bordered panel."""
    badge_w = len(badge) * 6.4 + 18
    right = FRAME_X + FRAME_W - 12
    return (
        f'<rect x="{FRAME_X}.5" y="{y}.5" width="{FRAME_W - 1}" height="{FRAME_HEAD + panel_h + FRAME_PAD - 1}" rx="16" fill="{t["frame"]}" stroke="{t["border"]}"/>'
        f'<text class="s" x="{FRAME_X + 16}" y="{y + 23}" font-size="13" font-weight="600" fill="{t["fg"]}">{title}</text>'
        f'<rect x="{right - badge_w:.1f}" y="{y + 9}.5" width="{badge_w:.1f}" height="19" rx="9.5" fill="{t["panel"]}" stroke="{t["border"]}"/>'
        f'<text class="m" x="{right - badge_w / 2:.1f}" y="{y + 23}" font-size="10.5" text-anchor="middle" fill="{t["muted"]}">{badge}</text>'
        f'<rect x="{PANEL_X}.5" y="{y + FRAME_HEAD}.5" width="{PANEL_W - 1}" height="{panel_h - 1}" rx="12" fill="{t["panel"]}" stroke="{t["border"]}"/>'
        + inner)


def route(t, y):
    nodes = [("Nodo", "C++ · ESP32"), ("Gateway", "Go · arm64"),
             ("Plataforma", "Go · Postgres"), ("Apps y SDK", "Swift · TS")]
    hops = ["LoRaWAN", "MQTT", "API"]
    xs = [46, 251, 455, 660]
    w = 134
    parts = []
    for (title, sub), x in zip(nodes, xs):
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="56" rx="11" fill="{t["node"]}" stroke="{t["border"]}"/>'
            f'<text class="s" x="{x + 16}" y="{y + 24}" font-size="13" font-weight="600" fill="{t["fg"]}">{title}</text>'
            f'<text class="m" x="{x + 16}" y="{y + 42}" font-size="10.5" fill="{t["muted"]}">{sub}</text>')
    for i, label in enumerate(hops):
        a, b = xs[i] + w + 6, xs[i + 1] - 6
        parts.append(
            f'<text class="m" x="{(a + b) / 2}" y="{y + 18}" font-size="10" text-anchor="middle" fill="{t["muted"]}">{label}</text>'
            f'<line x1="{a}" y1="{y + 28}" x2="{b}" y2="{y + 28}" stroke="{t["faint"]}" stroke-width="1.25" stroke-dasharray="2 4" stroke-linecap="round"/>'
            f'<circle class="up" style="animation-delay:{i * 0.6:.1f}s" cx="{a}" cy="{y + 28}" r="3" fill="{t["accent"]}"/>'
            f'<circle class="down" style="animation-delay:{(2 - i) * 2.4:.1f}s" cx="{b}" cy="{y + 40}" r="2.25" fill="{t["muted"]}"/>')
    return "".join(parts)


def main_window(t):
    css = """
.pulse{animation:pulse 2.4s ease-out infinite;transform-origin:32px 232px}
.sweep{animation:sweep 5s linear infinite}
.up{opacity:0;animation:up 2.4s cubic-bezier(.4,0,.2,1) infinite}
.down{opacity:0;animation:down 7.2s linear infinite}
@keyframes pulse{0%{transform:scale(1);opacity:.6}70%,100%{transform:scale(3.2);opacity:0}}
@keyframes sweep{from{stroke-dashoffset:16}to{stroke-dashoffset:-100}}
@keyframes up{0%{transform:translateX(0);opacity:0}15%,80%{opacity:1}100%{transform:translateX(58px);opacity:0}}
@keyframes down{0%{transform:translateX(0);opacity:0}4%,29%{opacity:.8}33%,100%{transform:translateX(-58px);opacity:0}}
@media (prefers-reduced-motion:reduce){.up{opacity:1;transform:translateX(29px)}.sweep{stroke-dashoffset:-40}}
"""
    path = chirp_path(PAD, W - PAD, 198, 13)
    principles = ["Leo el código antes de afirmar cómo funciona algo.",
                  "Un cambio, un PR. La documentación viaja en el mismo commit.",
                  "Pruebo contra el hardware real: un test en verde no es evidencia."]
    lines = "".join(
        f'<text class="m" x="{PAD}" y="{684 + i * 22}" font-size="13" fill="{t["faint"]}">{i + 1}</text>'
        f'<text class="m" x="{PAD + 3 * CHAR:.1f}" y="{684 + i * 22}" font-size="13" fill="{t["fg"]}">{line}</text>'
        for i, line in enumerate(principles))
    col = (PANEL_W - 32) / 4
    stack = "".join(
        f'<text class="m" x="{PANEL_X + 16 + (i % 4) * col:.0f}" y="{530 + (i // 4) * 22}" font-size="13" fill="{t["fg"]}">{name}</text>'
        for i, name in enumerate(STACK))
    body = f"""
{command(t, 72, "whoami", 0.3)}
<g class="r" style="animation-delay:.9s">
<text class="s" x="{PAD}" y="112" font-size="30" font-weight="600" letter-spacing="-.5" fill="{t['fg']}">Alejandro Paz</text>
<text class="m" x="{PAD}" y="136" font-size="13" fill="{t['muted']}">Firmware, redes LoRaWAN y la plataforma que las une.</text>
</g>
{command(t, 172, "lora listen --sf 7", 1.6)}
<g class="r" style="animation-delay:2.2s">
<path d="{path}" fill="none" stroke="{t['faint']}" stroke-width="1.25" stroke-linejoin="round"/>
<path class="sweep" d="{path}" pathLength="100" fill="none" stroke="{t['accent']}" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="16 200" stroke-dashoffset="16"/>
<circle class="pulse" cx="32" cy="232" r="3.5" fill="{t['accent']}"/><circle cx="32" cy="232" r="3.5" fill="{t['accent']}"/>
<text class="m" x="44" y="236" font-size="12" fill="{t['muted']}">uplink ok · Chile</text>
</g>
{command(t, 274, "traceroute campo nube", 2.9)}
<g class="r" style="animation-delay:3.5s">{frame(t, 290, "Lo que construyo", "3 saltos", 84, route(t, 340))}</g>
{command(t, 452, "ls stack/", 4.2)}
<g class="r" style="animation-delay:4.8s">{frame(t, 468, "Tecnologías", str(len(STACK)), 108, stack)}</g>
{command(t, 654, "cat principios.md", 5.5)}
<g class="r" style="animation-delay:6.1s">{lines}</g>
{caret(t, 766, 6.7)}
"""
    return window(t, 790, "alejandro@github: ~",
                  "Terminal. Alejandro Paz: firmware, redes LoRaWAN y la plataforma que las une. "
                  "Nodo, gateway, plataforma, apps y SDK. Tecnologías: " + ", ".join(STACK)
                  + ". Principios: " + " ".join(principles), css, body)


def thousands(n):
    return f"{n:,}".replace(",", ".")


def contrib_window(t, weeks, total):
    days = [d for w in weeks for d in w["contributionDays"]]
    counts = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    cuts = [counts[len(counts) * q // 4] for q in (1, 2, 3)] if counts else [1, 2, 3]

    def level(n):
        return 0 if n == 0 else 1 + sum(n > c for c in cuts)

    def cell(x, y, lv):
        fill = f'fill="{t["empty"]}"' if lv == 0 else f'fill="{t["accent"]}" fill-opacity="{opacity[lv]}"'
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="2.6" {fill}/>'

    streak = best = 0
    for d in days:
        streak = streak + 1 if d["contributionCount"] else 0
        best = max(best, streak)
    peak = max((d["contributionCount"] for d in days), default=0)

    top = 88                       # frame top
    inner_x = PANEL_X + 16         # panel content, left
    inner_r = PANEL_X + PANEL_W - 16
    x0, y0, pitch, size = inner_x + 30, top + FRAME_HEAD + 30, 13.4, 10.4
    opacity = [None, ".28", ".5", ".75", "1"]
    cols, labels, last_label, last_month = [], [], -9, None
    for wi, week in enumerate(weeks):
        first = datetime.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month:
            if last_month is not None and wi - last_label >= 3:
                labels.append(f'<text class="m" x="{x0 + wi * pitch:.1f}" y="{y0 - 8}" font-size="10" fill="{t["muted"]}">{MONTHS[first.month - 1]}</text>')
                last_label = wi
            last_month = first.month
        cells = "".join(cell(x0 + wi * pitch, y0 + d["weekday"] * pitch, level(d["contributionCount"]))
                        for d in week["contributionDays"])
        cols.append(f'<g class="r" style="animation-delay:{1.1 + wi * 0.014:.2f}s">{cells}</g>')

    weekdays = "".join(
        f'<text class="m" x="{inner_x}" y="{y0 + row * pitch + 8.5:.1f}" font-size="10" fill="{t["muted"]}">{name}</text>'
        for row, name in ((1, "lun"), (3, "mié"), (5, "vie")))
    rule = y0 + 7 * pitch + 10
    # Last seven days, one figure per day: a README image cannot show a hover.
    start = inner_x + 136
    step = (inner_r - start) / 7
    week = f'<text class="m" x="{inner_x}" y="{rule + 30:.1f}" font-size="11.5" fill="{t["muted"]}">últimos 7 días</text>'
    for i, d in enumerate(days[-7:]):
        x = start + i * step
        day = datetime.date.fromisoformat(d["date"])
        week += (
            f'<text class="m" x="{x:.1f}" y="{rule + 21:.1f}" font-size="10" fill="{t["muted"]}">{WEEKDAYS[d["weekday"]]} {day.day}</text>'
            + cell(x, rule + 29, level(d["contributionCount"]))
            + f'<text class="m" x="{x + 17:.1f}" y="{rule + 38.5:.1f}" font-size="12" font-weight="600" fill="{t["fg"]}">{d["contributionCount"]}</text>')
    rule2 = rule + 52
    ly = rule2 + 21
    legend_x = inner_r - 26 - 5 * pitch
    legend = (f'<text class="m" x="{legend_x - 6:.1f}" y="{ly}" font-size="10" text-anchor="end" fill="{t["muted"]}">menos</text>'
              + "".join(cell(legend_x + i * pitch, ly - 9, i) for i in range(5))
              + f'<text class="m" x="{inner_r}" y="{ly}" font-size="10" text-anchor="end" fill="{t["muted"]}">más</text>')
    stats = (f'<text class="m" x="{inner_x}" y="{ly}" font-size="11.5" fill="{t["muted"]}">'
             f'<tspan fill="{t["fg"]}" font-weight="600">{thousands(total)}</tspan> contribuciones · '
             f'<tspan fill="{t["fg"]}">{len(counts)}</tspan> días activos · racha de '
             f'<tspan fill="{t["fg"]}">{best}</tspan> días · máximo <tspan fill="{t["fg"]}">{peak}</tspan> en un día</text>')
    panel_h = round(ly + 14 - (top + FRAME_HEAD))
    inner = (f'{weekdays}{"".join(labels)}'
             f'<line x1="{PANEL_X + 1}" y1="{rule:.1f}" x2="{PANEL_X + PANEL_W - 1}" y2="{rule:.1f}" stroke="{t["border"]}"/>'
             f'{week}'
             f'<line x1="{PANEL_X + 1}" y1="{rule2:.1f}" x2="{PANEL_X + PANEL_W - 1}" y2="{rule2:.1f}" stroke="{t["border"]}"/>'
             f'{stats}{legend}')
    bottom = top + FRAME_HEAD + panel_h + FRAME_PAD
    body = f"""
{command(t, 72, "git log --since=1.year | heatmap", 0.3)}
<g class="r" style="animation-delay:.9s">{frame(t, top, "Contribuciones", "último año", panel_h, inner)}</g>
{"".join(cols)}
{caret(t, bottom + 34, 2.5)}
"""
    return window(t, bottom + 58, "alejandro@github: ~/contribuciones",
                  f"Terminal. {thousands(total)} contribuciones en el último año, {len(counts)} días activos, "
                  f"racha más larga de {best} días. Últimos 7 días: "
                  + ", ".join(f"{WEEKDAYS[d['weekday']]} {int(d['date'][-2:])}: {d['contributionCount']}" for d in days[-7:])
                  + ".", "", body)


README = """<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/terminal-dark.svg">
  <img src="assets/terminal-light.svg" width="100%" alt="Alejandro Paz. Firmware, redes LoRaWAN y la plataforma que las une. Nodo en C++, gateway y plataforma en Go, apps y SDK en Swift y TypeScript.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/contrib-dark.svg">
  <img src="assets/contrib-light.svg" width="100%" alt="Mapa de mis contribuciones del último año.">
</picture>

`$ open` [eydconsulting.cl](https://www.eydconsulting.cl)
"""

PREVIEW = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Boceto del README de perfil</title>
<style>
:root{--bg:#0d1117;--bd:#3d444d;--fg:#f0f6fc;--mut:#9198a1;--code:#656c7633;--link:#4493f8}
:root[data-theme=light]{--bg:#fff;--bd:#d1d9e0;--fg:#1f2328;--mut:#59636e;--code:#818b981f;--link:#0969da}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.bar{max-width:896px;margin:0 auto;padding:16px 16px 0;display:flex;justify-content:space-between;align-items:center;gap:12px;color:var(--mut);font-size:13px}
.bar div{display:flex;gap:8px}
button{font:inherit;color:var(--fg);background:transparent;border:1px solid var(--bd);border-radius:999px;padding:6px 14px;cursor:pointer}
.box{max-width:864px;margin:16px auto 48px;border:1px solid var(--bd);border-radius:6px;padding:24px}
.path{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--mut);margin-bottom:16px}
.path b{color:var(--fg);font-weight:400}
img{max-width:100%;display:block}
p{margin:0 0 16px}
code{font:85% ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--code);padding:.2em .4em;border-radius:6px}
a{color:var(--link);text-decoration:none}
@media(max-width:640px){.box{margin:12px;padding:16px}}
</style></head>
<body>
<div class="bar"><span>Boceto: así se vería en tu perfil de GitHub</span><div><button id="again" type="button">Repetir animación</button><button id="t" type="button">Ver en claro</button></div></div>
<div class="box">
<div class="path"><b>alejandropazperez</b> / README.md</div>
<p><img id="terminal" alt="Terminal con la presentación de Alejandro Paz."></p>
<p><img id="contrib" alt="Mapa de contribuciones del último año."></p>
<p style="margin:0"><code>$ open</code> <a href="https://www.eydconsulting.cl">eydconsulting.cl</a></p>
</div>
<script>
var S=__SVGS__;
var theme="dark";
function paint(){document.documentElement.dataset.theme=theme;
["terminal","contrib"].forEach(function(k){var i=document.getElementById(k);i.src="";i.src=S[k+"-"+theme];});
document.getElementById("t").textContent=theme==="dark"?"Ver en claro":"Ver en oscuro";}
document.getElementById("t").addEventListener("click",function(){theme=theme==="dark"?"light":"dark";paint();});
document.getElementById("again").addEventListener("click",paint);
paint();
</script>
</body></html>
"""


def main():
    data = json.loads(pathlib.Path(sys.argv[1]).read_text())["data"]
    calendar = (data.get("viewer") or data["user"])["contributionsCollection"]["contributionCalendar"]
    ASSETS.mkdir(exist_ok=True)
    uris = {}
    for name, t in THEMES.items():
        for kind, svg in (("terminal", main_window(t)),
                          ("contrib", contrib_window(t, calendar["weeks"], calendar["totalContributions"]))):
            (ASSETS / f"{kind}-{name}.svg").write_text(svg)
            uris[f"{kind}-{name}"] = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    (OUT / "README.md").write_text(README)
    if "--preview" in sys.argv:
        (OUT / "index.html").write_text(PREVIEW.replace("__SVGS__", json.dumps(uris)))


if __name__ == "__main__":
    main()
