"""Three thumbnail concepts (1280x720) built from the REAL frozen datasets, hand-drawn Curious Byte style.
They never reveal a result.   python3 production/thumbnails/make_thumbs.py"""
import base64, json, os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(ROOT, "public", "assets")
def b64(p): return "data:image/png;base64," + base64.b64encode(open(os.path.join(ASSETS, p), "rb").read()).decode()
def font(p): return "data:font/woff2;base64," + base64.b64encode(open(os.path.join(ASSETS, "fonts", p), "rb").read()).decode()
COL = ["#efe9dc", "#2f6fdb", "#d8473f", "#2f9e55", "#f2c230", "#8a8f98", "#c04fb0", "#f08a24", "#5bc0eb", "#8b2e3c"]
maze = json.load(open(os.path.join(ROOT, "datasets", "maze.json")))["tasks"][2]["map"]
pat = json.load(open(os.path.join(ROOT, "datasets", "patterns.json")))["tasks"][6]

def grid(g, cs, q=False):
    cells = "".join(f"<i style='background:{COL[v]}'></i>" for row in g for v in row)
    return (f"<div class='g' style='grid-template-columns:repeat({len(g[0])},{cs}px);--cs:{cs}px'>{cells}"
            + ("<b class='qm'>?</b>" if q else "") + "</div>")

def maze_svg(rows, T=58, rock=None):
    s = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            x, y = c * T, r * T
            s.append(f"<rect x='{x}' y='{y}' width='{T}' height='{T}' fill='{'#182B3A' if ch == '#' else '#fffdf7'}' stroke='#182B3A22'/>")
            if ch == "K": s.append(f"<g transform='translate({x+T/2},{y+T/2})'><circle cx='-9' r='9' fill='none' stroke='#b8860b' stroke-width='6'/><path d='M0 0h18m-7 0v8m7-8v8' stroke='#b8860b' stroke-width='6' fill='none'/></g>")
            if ch == "D": s.append(f"<rect x='{x+7}' y='{y+5}' width='{T-14}' height='{T-10}' rx='6' fill='#8b5a2b' stroke='#182B3A' stroke-width='3'/><circle cx='{x+T/2}' cy='{y+T/2}' r='7' fill='#F4C75E'/>")
            if ch == "E": s.append(f"<rect x='{x+6}' y='{y+6}' width='{T-12}' height='{T-12}' rx='8' fill='#2f8a4a'/>")
            if ch == "S": s.append(f"<circle cx='{x+T/2}' cy='{y+T/2}' r='{T*.34}' fill='#087F79' stroke='#182B3A' stroke-width='3'/>")
    if rock:
        x, y = rock[1] * T, rock[0] * T
        s.append(f"<path d='M{x+8} {y+T-6} q5 -36 22 -38 q22 0 22 38z' fill='#8a8f98' stroke='#182B3A' stroke-width='3'/>"
                 f"<path d='M{x+T/2} {y-40} v26 m-8 -8 l8 8 l8 -8' stroke='#c8453b' stroke-width='5' fill='none'/>")
    W, H = len(rows[0]) * T, len(rows) * T
    return f"<svg viewBox='0 0 {W} {H}' width='{W}' height='{H}'>{''.join(s)}</svg>"

CSS = f"""@font-face{{font-family:Inter;src:url({font('inter-latin.woff2')})}}@font-face{{font-family:Caveat;src:url({font('caveat-latin.woff2')})}}
*{{margin:0;box-sizing:border-box}} body{{width:1280px;height:720px;overflow:hidden;background:#F6F1E7;font-family:Inter;color:#182B3A;position:relative;
background-image:radial-gradient(#182B3A12 1.2px,transparent 1.2px);background-size:24px 24px}}
h1{{font-weight:900;letter-spacing:-3px;line-height:.95}} .hand{{font-family:Caveat;font-weight:700}}
.hl{{background:linear-gradient(transparent 55%,#F4C75E 55%,#F4C75E 92%,transparent 92%);padding:0 8px}}
.g{{display:inline-grid;gap:4px;background:#182B3A;padding:4px;border-radius:8px;position:relative}} .g i{{width:var(--cs);height:var(--cs);border-radius:4px}}
.qm{{position:absolute;inset:0;display:grid;place-items:center;font:900 150px Inter;color:#182B3A;background:#fffdf7e6;border-radius:8px}}
.card{{position:absolute;background:#fffdf7;border:5px solid #182B3A;border-radius:22px;box-shadow:10px 12px 0 #182B3A22;filter:url(#r)}}
.card>*{{filter:none}} img.h{{position:absolute;filter:drop-shadow(4px 6px 0 #182B3A18)}}
"""
FILTER = "<svg width='0' height='0' style='position:absolute'><filter id='r'><feTurbulence type='fractalNoise' baseFrequency='.02' numOctaves='2' seed='3'/><feDisplacementMap in='SourceGraphic' scale='4'/></filter></svg>"

T1 = f"""<div class='card' style='left:640px;top:70px;padding:18px;transform:rotate(2deg)'>{maze_svg(maze, 60, rock=(2,7))}</div>
<h1 style='position:absolute;left:56px;top:70px;font-size:96px'>Artificial.<br><span class='hl'>But</span><br>Intelligent?</h1>
<p class='hand' style='position:absolute;left:62px;top:420px;width:540px;font-size:46px;line-height:1;color:#087F79'>We dropped it in a maze<br>it's never seen</p>
<img class='h' src='{b64("byte-wow.png")}' style='left:400px;top:490px;height:240px'>"""

T2 = f"""<h1 style='position:absolute;left:52px;top:46px;font-size:108px'>Can <span style='color:#c8453b'>YOU</span><br>beat <span class='hl'>ChatGPT?</span></h1>
<div class='card' style='left:56px;top:330px;padding:22px;display:flex;gap:22px;align-items:center;transform:rotate(-1.5deg)'>
 {grid(pat['demos'][0]['input'], 46)}<span style='font:900 70px Inter'>→</span>{grid(pat['demos'][0]['output'], 46)}</div>
<div class='card' style='left:760px;top:250px;padding:22px;transform:rotate(2.5deg)'>{grid(pat['test_input'], 64, q=True)}</div>
<p class='hand' style='position:absolute;left:770px;top:100px;font-size:52px;color:#087F79;transform:rotate(-3deg)'>Find the rule first!</p>
<img class='h' src='{b64("logic-talk.png")}' style='left:1090px;top:470px;height:250px'>"""

tiles = [("Jugs", "<svg width='120' height='110'><rect x='8' y='10' width='50' height='92' rx='8' fill='#fff' stroke='#182B3A' stroke-width='5'/><rect x='12' y='52' width='42' height='46' rx='5' fill='#4fb3c8'/><rect x='70' y='44' width='42' height='58' rx='8' fill='#fff' stroke='#182B3A' stroke-width='5'/><rect x='74' y='80' width='34' height='18' rx='5' fill='#4fb3c8'/></svg>"),
         ("Bytish", "<div style='font:800 34px ui-monospace,Menlo;color:#F4C75E;background:#182B3A;border-radius:12px;padding:16px 10px'>mip&nbsp;zor<br>talki?</div>"),
         ("Patterns", grid([[1,0,2],[0,4,0],[3,0,7]], 30)),
         ("Confidence", "<svg width='130' height='80'><path d='M10 70 A55 55 0 0 1 120 70' fill='none' stroke='#182B3A33' stroke-width='14' stroke-linecap='round'/><line x1='65' y1='70' x2='100' y2='28' stroke='#c8453b' stroke-width='6' stroke-linecap='round'/><circle cx='65' cy='70' r='8' fill='#182B3A'/></svg>"),
         ("Maze", maze_svg(maze[:5], 22))]
T3 = "<h1 style='position:absolute;left:60px;top:40px;font-size:118px'>Five Tests.<br><span class='hl'>One AI.</span></h1>" + "".join(
    f"<div class='card' style='left:{40 + i*244}px;top:{360 + (i%2)*40}px;width:226px;height:250px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;transform:rotate({[-3,2,-1.5,2.5,-2][i]}deg)'>{v}<span class='hand' style='font-size:40px'>{k}</span></div>"
    for i, (k, v) in enumerate(tiles)) + f"<img class='h' src='{b64('byte.png')}' style='left:880px;top:20px;height:300px'><img class='h' src='{b64('logic.png')}' style='left:1080px;top:30px;height:290px'>"

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1280, "height": 720})
    for name, body in (("thumb_1_artificial_but_intelligent", T1), ("thumb_2_can_you_beat_chatgpt", T2), ("thumb_3_five_tests_one_ai", T3)):
        pg.set_content(f"<html><head><style>{CSS}</style></head><body>{FILTER}{body}</body></html>"); pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(HERE, name + ".png")); print(name)
    b.close()
