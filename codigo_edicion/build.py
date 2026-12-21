import json, subprocess, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import gfx
from gfx import *

S = "/private/tmp/claude-502/s/457860154954/scratchpad/"
FF = S + "wvenv/lib/python3.9/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-x86_64-v7.1"
V = "/Users/coronado/Desktop/videos pagina web c27tech/"
CLIP = {"tf": S + "tf.mov", "tc": S + "new/tc.mov", "s1": S + "new/s1.mov", "s2": S + "new/s2.mov", "g3": S + "new/g3.mov", "r1": S + "new/r1.mov", "br": S + "new/br2.mov", "r2": S + "new/r2.mov", "01": V + "01_Felipe_intro_sala_sillon.mov", "02": V + "02_Felipe_oficina_plano_general.mov",
        "03": V + "03_Felipe_oficina_libro_cercano.mov", "04": V + "04_Pantalla_busqueda_Google.MP4",
        "05": V + "05_Pantalla_demo_odontologia_CRM.MP4", "06": V + "06_Pantalla_demo_cirugia_plastica_Arango.MP4",
        "07": V + "07_Pantalla_demo_Broca_WhatsApp.MP4"}
MUSIC = "/Users/coronado/Movies/CapCut/User Data/Cache/music/ee30661d7df4c5996034728d750d7313.mp3"
WHOOSH = "/Users/coronado/Movies/CapCut/User Data/Cache/music/ff3e14abdef935384abb404968490fc1.mp3"
POP = "/Users/coronado/Movies/CapCut/User Data/Cache/music/bb3db1e54f7ef857eae6a3afdf1d99fc.mp3"
OUT = S + "seg/"; os.makedirs(OUT, exist_ok=True)
T = 0.35  # transition length
WORDS = json.load(open(S + "words.json"))
FIX = {"Mirad": "Mira", "ontológica,": "odontológica,", "77Tech": "C27Tech", "whatsapp.": "WhatsApp.", "esta": "está"}
WORDS["tf"] = [tuple(x) for x in json.load(open(S + "tf_words.json"))]
WORDS["vo"] = [tuple(x) for x in json.load(open(S + "vo2_words.json"))]

SPEED = {"02": 1.12, "03": 1.12, "01": 1.12, "tf": 1.1, "vo": 1.15}
RAW_D = {"02": 6.03, "03": 11.3, "01": 4.3, "tf": 6.37, "vo": 24.98}
def fixed_words(key):
    ws = [(FIX.get(w, w), a, b) for w, a, b in WORDS[key]]
    # ortografía y puntuación (por palabra y posición)
    def setw(i, txt): ws[i] = (txt, ws[i][1], ws[i][2])
    def idx(word, nth=1):
        c = 0
        for i, x in enumerate(ws):
            if x[0] == word:
                c += 1
                if c == nth: return i
        raise KeyError(word)
    if key == "02": setw(idx("o"), "u")
    if key == "03": setw(idx("credibilidad"), "credibilidad,"); setw(idx("obsoleta"), "obsoleta,")
    if key == "vo":
        setw(idx("clic"), "clic,"); setw(idx("confianza"), "confianza,"); setw(idx("pacientes"), "pacientes.")
        setw(idx("sin"), "Sin"); setw(idx("seria", 2), "seria,"); setw(idx("estilo"), "estilo,")
    if key == "vo": return ws
    return [(w, (b - 0.35 if b - a > 0.9 else a), b) for w, a, b in ws]
def make_plan(key):
    d = RAW_D[key]; ws = fixed_words(key)
    segs = []; st = max(0, ws[0][1] - 0.1); e = ws[0][2]
    for w, a, b in ws[1:]:
        if a - e > 0.2:
            segs.append((st, min(d, e + 0.12))); st = max(segs[-1][1], a - 0.1); e = b
        else: e = max(e, b)
    segs.append((st, min(d, e + 0.25)))
    sp = SPEED[key]; tot = sum(b - a for a, b in segs)
    def tmap(t):
        c = 0.0
        for a, b in segs:
            if t <= a: return c / sp
            if t <= b: return (c + t - a) / sp
            c += b - a
        return c / sp
    return dict(segs=segs, sp=sp, D=round(tot / sp - 0.02, 2), tmap=tmap, key=key)
PLAN = {k: make_plan(k) for k in SPEED}
def prep(key):
    p = PLAN[key]; n = len(p["segs"])
    if key == "vo":
        fl = [f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit={n}" + "".join(f"[h{i}]" for i in range(n))]
        for i, (a, b) in enumerate(p["segs"]): fl.append(f"[h{i}]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={b - a - 0.012:.3f}:d=0.012[ta{i}]")
        fl.append("".join(f"[ta{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,atempo={p['sp']}[oa]")
        os.makedirs(S + "fast", exist_ok=True)
        run([FF, "-v", "error", "-y", "-i", S + "vo2.wav", "-filter_complex", ";".join(fl), "-map", "[oa]", "-ar", "44100", S + "fast/vo.wav"]); return
    fl = ["[0:v]zscale=w=1620:h=2880:f=spline36,zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
          "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,eq=contrast=1.06:saturation=1.1:gamma=0.97,unsharp=5:5:0.45,sidedata=mode=delete:type=DISPLAYMATRIX,"
          f"split={n}" + "".join(f"[g{i}]" for i in range(n)),
          f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit={n}" + "".join(f"[h{i}]" for i in range(n))]
    for i, (a, b) in enumerate(p["segs"]):
        fl.append(f"[g{i}]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[tv{i}]")
        fl.append(f"[h{i}]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={b - a - 0.012:.3f}:d=0.012[ta{i}]")
    fl.append("".join(f"[tv{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,setpts=PTS/{p['sp']}[ov]")
    fl.append("".join(f"[ta{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,atempo={p['sp']}[oa]")
    os.makedirs(S + "fast", exist_ok=True)
    run([FF, "-v", "error", "-y", "-i", CLIP[key], "-filter_complex", ";".join(fl),
         "-map", "[ov]", "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "8", "-preset", "veryfast", "-an", "-metadata:s:v", "rotate=0", S + f"fast/{key}.mp4",
         "-map", "[oa]", "-ar", "44100", S + f"fast/{key}.wav"])
SKIP = set(os.environ.get("SKIP", "").split(","))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)[:600]); print(r.stderr[-2500:]); raise SystemExit(1)

def overlays(base, first, ovs, D):
    """returns (inputs, filter_parts, last_label). ovs inputs index start at `first`"""
    ins, parts, cur = [], [], base
    for k, o in enumerate(ovs):
        i = first + k
        ins += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", o["png"]]
        t0, t1, fd = o["t0"], o["t1"], o.get("fd", 0.3)
        lab = f"o{k}"
        f = f"[{i}:v]format=rgba"
        if fd:
            f += f",fade=t=in:st={t0}:d={fd}:alpha=1,fade=t=out:st={t1 - fd}:d={fd}:alpha=1"
        parts.append(f + f"[{lab}]")
        x = "(W-w)/2" if o.get("x", "c") == "c" else str(o["x"])
        y = str(o["y"])
        sl = o.get("slide", "up")
        if sl == "up": y = f"{y}+80*pow(max(0,1-(t-{t0})/0.45),3)"
        elif sl == "left": x = f"{x}-300*pow(max(0,1-(t-{t0})/0.45),3)"
        elif sl == "right": x = f"{x}+300*pow(max(0,1-(t-{t0})/0.45),3)"
        nxt = f"c{k}"
        parts.append(f"[{cur}][{lab}]overlay=x='{x}':y='{y}':enable='between(t,{t0},{t1})':format=auto[{nxt}]")
        cur = nxt
    return ins, parts, cur

ENC = ["-metadata:s:v", "rotate=0", "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "13", "-preset", "veryfast", "-an"]

def base_inputs(D, extra_glow=True):
    ins = []
    for p in ["bg.png", "glow_t.png", "glow_v.png"]:
        ins += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", A + p]
    return ins

def phone_scene(name, parts, D, ovs, zoom=0.07, fy=0.5, z0=1.0):
    if name in SKIP: return
    """parts: list of (key, ss, dur, speed)"""
    ins = base_inputs(D)
    for p in ["phone_under.png", "phone_mask.png", "phone_over.png"]:
        ins += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", A + p]
    n0 = 6
    for key, ss, dur, sp in parts:
        ins += ["-ss", str(ss), "-t", str(dur), "-i", CLIP[key]]
    fl = ["[0:v]format=rgb24[b0]",
          "[b0][1:v]overlay=x='-250+80*sin(t*.7)':y='100+60*cos(t*.5)':format=auto[b1]",
          "[b1][2:v]overlay=x='520+70*cos(t*.6)':y='1050+80*sin(t*.4)':format=auto[b2]",
          "[b2][3:v]overlay=format=auto[b3]"]
    pl = []
    for k, (key, ss, dur, sp) in enumerate(parts):
        i = n0 + k
        fl.append(f"[{i}:v]setpts=(PTS-STARTPTS)/{sp},fps=30,scale=1800:3912:flags=bicubic,setsar=1,format=yuv420p[p{k}]")
        pl.append(f"[p{k}]")
    fl.append("".join(pl) + f"concat=n={len(parts)}:v=1:a=0[sv]" if len(parts) > 1 else "[p0]null[sv]")
    nb = n0 + len(parts)
    fl.append(f"[sv]scale=w='trunc(1800*({z0}+{zoom}*t/{D})/2)*2':h=-2:eval=frame[zb]")
    fl.append(f"[{nb}:v][zb]overlay=x='(W-w)/2':y='(H-h)*{fy}':eval=frame:shortest=1,scale=600:1304:flags=area,format=yuv420p[sz]")
    fl.append("[4:v]format=gray[m]")
    fl.append("[sz]format=yuva420p[sza];[sza][m]alphamerge[scr]")
    fl.append(f"[b3][scr]overlay=x={PX}:y={PY}:format=auto[b4]")
    fl.append("[b4][5:v]overlay=format=auto[b5]")
    oi, op, last = overlays("b5", n0 + len(parts) + 1, ovs, D)
    fl += op
    ins += ["-f", "lavfi", "-t", str(D), "-i", "color=c=black:s=1800x3912:r=30"]
    cmd = [FF, "-v", "error", "-y"] + ins + oi + ["-filter_complex", ";".join(fl), "-map", f"[{last}]", "-t", str(D)] + ENC + [OUT + name + ".mp4"]
    run(cmd)

def card_scene(name, parts, D, ovs, zoom=0.05):
    """parts: (kind 'v'|'i', file, ss, dur, speed) ; shown inside a rounded browser card"""
    if name in SKIP: return
    ins = base_inputs(D)
    for p in ["card_under.png", "card_mask.png"]:
        ins += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", A + p]
    n0 = 5
    for kind, f, ss, dur, sp in parts:
        if kind == "v": ins += ["-ss", str(ss), "-t", str(dur), "-i", f]
        else: ins += ["-loop", "1", "-framerate", "60", "-t", str(dur), "-i", f]
    fl = ["[0:v]format=rgb24[b0]",
          "[b0][1:v]overlay=x='-250+80*sin(t*.7)':y='100+60*cos(t*.5)':format=auto[b1]",
          "[b1][2:v]overlay=x='520+70*cos(t*.6)':y='1050+80*sin(t*.4)':format=auto[b2]",
          "[b2][3:v]overlay=format=auto[b3]"]
    pl = []
    for k, (kind, f, ss, dur, sp) in enumerate(parts):
        i = n0 + k
        sc = "setpts=(PTS-STARTPTS)/%s," % sp if kind == "v" else ""
        fl.append(f"[{i}:v]{sc}fps=30,scale={gfx.CW}:{gfx.CH}:flags=lanczos,setsar=1,format=yuv420p[p{k}]")
        pl.append(f"[p{k}]")
    fl.append("".join(pl) + f"concat=n={len(parts)}:v=1:a=0[sv]" if len(parts) > 1 else "[p0]null[sv]")
    nb = n0 + len(parts)
    BW, BH = gfx.CW * 3, gfx.CH * 3
    fl.append(f"[sv]scale={BW}:{BH}:flags=bicubic,format=yuv420p[big]")
    fl.append(f"[big]scale=w='trunc({BW}*(1+{zoom}*t/{D})/2)*2':h=-2:eval=frame[zb]")
    fl.append(f"[{nb}:v][zb]overlay=x='(W-w)/2':y='(H-h)/2':eval=frame:shortest=1,scale={gfx.CW}:{gfx.CH}:flags=area,format=yuv420p[sz]")
    fl.append("[5:v]null[x]" if False else "[4:v]format=gray[m]")
    fl.append("[sz]format=yuva420p[sza];[sza][m]alphamerge[scr]")
    fl.append(f"[b3][scr]overlay=x={gfx.CX}:y={gfx.CY}:format=auto[b4]")
    oi, op, last = overlays("b4", n0 + len(parts) + 1, ovs, D)
    fl += op
    ins += ["-f", "lavfi", "-t", str(D), "-i", f"color=c=black:s={gfx.CW * 3}x{gfx.CH * 3}:r=30"]
    cmd = [FF, "-v", "error", "-y"] + ins + oi + ["-filter_complex", ";".join(fl), "-map", f"[{last}]", "-t", str(D)] + ENC + [OUT + name + ".mp4"]
    run(cmd)

def fullbleed_scene(name, part, D, ovs, zoom=0.06, fy=0.4):
    """vídeo vertical cubriendo todo el fondo (sin mockup)"""
    if name in SKIP: return
    key, ss, dur, sp = part
    ins = ["-f", "lavfi", "-t", str(D), "-i", "color=c=black:s=2160x3840:r=30", "-ss", str(ss), "-t", str(dur), "-i", CLIP[key]]
    for p in ["shade_t.png", "shade_b.png"]:
        ins += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", A + p]
    fl = [f"[1:v]setpts=(PTS-STARTPTS)/{sp},fps=30,scale=2160:-2:flags=bicubic,format=yuv420p[v0]",
          f"[v0]scale=w='trunc(2160*(1+{zoom}*t/{D})/2)*2':h=-2:eval=frame[zb]",
          f"[0:v][zb]overlay=x='(W-w)/2':y='(H-h)*{fy}':eval=frame:shortest=1,scale=1080:1920:flags=area,format=yuv420p[bg]",
          "[bg][2:v]overlay=x=0:y=0:format=auto[s1]", "[s1][3:v]overlay=x=0:y=1160:format=auto[s0]"]
    oi, op, last = overlays("s0", 4, ovs, D)
    fl += op
    cmd = [FF, "-v", "error", "-y"] + ins + oi + ["-filter_complex", ";".join(fl), "-map", f"[{last}]", "-t", str(D)] + ENC + [OUT + name + ".mp4"]
    run(cmd)

FACES = json.load(open(S + "faces.json"))
def lin(pts):
    """piecewise-linear expression in t from [(t,v)]"""
    pts = sorted(pts)
    e = f"{pts[-1][1]:.4f}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pts[:-1], pts[1:]))):
        if t1 == t0: continue
        e = f"if(lt(t,{t1:.3f}),{v0:.4f}+({v1 - v0:.5f})*(t-{t0:.3f})/{t1 - t0:.3f},{e})"
    return f"if(lt(t,{pts[0][0]:.3f}),{pts[0][1]:.4f},{e})"

def zexpr(segs):
    """segs: [(t0,t1,z0,z1)] -> linear zoom per segment (hard cut between segments)"""
    e = f"{segs[-1][3]:.4f}"
    for t0, t1, z0, z1 in reversed(segs):
        e = f"if(lt(t,{t1:.3f}),{z0:.4f}+({z1 - z0:.5f})*(t-{t0:.3f})/{t1 - t0:.3f},{e})"
    return e

def talk_scene(name, key, D, zsegs, ovs, ytarget=700):
    if name in SKIP: return
    p = PLAN[key]; sp = p["sp"]
    # face track mapped to the new (cut + sped-up) timeline
    raw = FACES[key]
    inv = [(tt, cx, cy) for tt, cx, cy in raw if tt <= D + 0.2]
    inv.sort()
    # decimate to ~0.4 s steps
    dec = [inv[0]] + [q for i, q in enumerate(inv[1:-1]) if i % 2 == 0] + [inv[-1]] if len(inv) > 3 else inv
    cxe = lin([(t, cx) for t, cx, cy in dec]); cye = lin([(t, cy) for t, cx, cy in dec])
    ze = zexpr(zsegs)
    ins = ["-t", str(D), "-i", S + f"fast/{key}.mp4", "-f", "lavfi", "-t", str(D), "-i", "color=c=black:s=1080x1920:r=30"]
    fl = ["[0:v]format=yuv420p[g]",
          f"[g]scale=w='trunc(1080*({ze})/2)*2':h='trunc(1920*({ze})/2)*2':eval=frame[sz]",
          f"[1:v][sz]overlay=x='min(0,max(1080-w,540-({cxe})*w))':y='min(0,max(1920-h,{ytarget}-({cye})*h))':eval=frame:shortest=1,vignette=angle=PI/5:eval=init[z]"]
    ins += ["-loop", "1", "-framerate", "30", "-t", str(D), "-i", A + "shade_b.png"]
    fl.append("[z][2:v]overlay=x=0:y=1160:format=auto[s0]")
    oi, op, last = overlays("s0", 3, ovs, D)
    fl += op
    cmd = [FF, "-v", "error", "-y"] + ins + oi + ["-filter_complex", ";".join(fl), "-map", f"[{last}]", "-t", str(D)] + ENC + [OUT + name + ".mp4"]
    run(cmd)

def sub_overlays(key, D, y=1370, off=0.0, rng=None):
    ws = fixed_words(key)
    if key in PLAN:
        tm = PLAN[key]["tmap"]; ws = [(w, tm(a), tm(b)) for w, a, b in ws]
    if rng:  # solo las palabras del tramo de voz de esta escena (evita subtítulos repetidos)
        ws = [x for x in ws if rng[0] <= x[1] < rng[1]]
    chunks, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= 3 or sum(len(x[0]) for x in cur) >= 17 or w[0][-1] in ",.?" :
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    ovs = []
    for ci, ch in enumerate(chunks):
        nxt = chunks[ci + 1][0][1] if ci + 1 < len(chunks) else 999
        end = min(ch[-1][2] + 0.3, nxt)
        txt = [w[0] for w in ch]
        for i, (w, a, b) in enumerate(ch):
            t1 = ch[i + 1][1] if i + 1 < len(ch) else end
            p = sub_png(txt, i, f"sub_{key}_{ci}_{i}.png")
            a2, t2 = round(a + off, 2), round(t1 + off, 2)
            if t2 <= 0.05 or a2 >= D - 0.05: continue
            ovs.append(dict(png=p, t0=max(0, a2), t1=min(D, t2), x="c", y=y, slide=None, fd=0))
    return ovs

def build_all():
    gfx.bg(); gfx.glow("glow_t.png", TEAL); gfx.glow("glow_v.png", (92, 80, 220)); gfx.phone()
    gfx.logo(62, "logo_s.png"); gfx.shade("shade_b.png"); gfx.nametag("nametag.png")
    ec = gfx.endcard()
    def ttl(lines, nm, kick=None, size=76, ksz=28): return gfx.title(lines, nm, kick, size, ksz)[0]
    scenes = []
    # A hook
    dA = PLAN["02"]["D"]; talk_scene("A", "02", dA, [(0, 2.3, 1.68, 1.52), (2.3, dA, 1.14, 1.26)], sub_overlays("02", dA))
    # B google (toma nueva: búsqueda -> resultado)
    gfx.card()
    t = ttl([[("TUS PACIENTES", WHITE)], [("te buscan en ", WHITE), ("Google", YEL)]], "tB.png", "PRIMERA IMPRESIÓN")
    gl = gfx.google_logo()
    iB = 1.7; vB = round(DUR["B"] - iB, 2)
    card_scene("B", [("i", S + "new/img1.jpg", 0, iB, 1), ("v", CLIP["g3"], 0.0, vB, 1.0)], DUR["B"],
               [dict(png=gl, t0=0.3, t1=DUR["B"] - 0.2, x="c", y=1450)], zoom=0.06)
    # C libro
    ck, _ = gfx.chip("Confianza", "cC1.png", kind="ok"); cc, _ = gfx.chip("Credibilidad", "cC2.png", kind="ok")
    cx, _ = gfx.chip("Web obsoleta = pacientes perdidos", "cC3.png", kind="ok")
    tm = PLAN["03"]["tmap"]; dC = PLAN["03"]["D"]
    ov = [dict(png=ck, t0=tm(5.2), t1=tm(7.3), x=90, y=210, slide="left"), dict(png=cc, t0=tm(6.0), t1=tm(7.3), x=90, y=350, slide="left"),
          dict(png=cx, t0=tm(9.1), t1=dC, x="c", y=210)] + sub_overlays("03", dC)
    talk_scene("C", "03", dC, [(0, tm(3.2), 1.08, 1.18), (tm(3.2), tm(7.3), 1.4, 1.3), (tm(7.3), tm(9.0), 1.12, 1.2), (tm(9.0), dC, 1.45, 1.55)], ov)
    # D intro
    nt = A + "nametag.png"
    dD = PLAN["01"]["D"]
    TK = [("MÉDICOS", 0.2, 0.95), ("ODONTÓLOGOS", 0.95, 1.7), ("MEDICINA ESTÉTICA", 1.7, 2.5), ("CIRUJANOS", 2.5, dD - 0.1)]
    ov = [dict(png=nt, t0=0.2, t1=dD - 0.3, x=40, y=170, slide="left")] + \
         [dict(png=gfx.ticker(w, f"tk{i}.png"), t0=a, t1=b, x="c", y=400, slide=None, fd=0.06) for i, (w, a, b) in enumerate(TK)] + sub_overlays("01", dD)
    talk_scene("D", "01", dD, [(0, dD * .5, 1.6, 1.46), (dD * .5, dD, 1.12, 1.22)], ov)
    def vrng(sc): return (0, VOB[1] - 0.08) if sc == "E" else (VOB[1] - 0.08, VOB[2] - 0.08) if sc in ("F1", "F2", "F3") else (VOB[2] - 0.08, 999)
    def voff(sc): return (STARTS["E"] + 0.3) - STARTS[sc] + (G1 if sc in ("F1", "F2", "F3") else G1 + G2 if sc in ("G", "M1", "M2") else 0)
    # E odontologia: demo + antes/después
    t = ttl([[("Confianza al ", WHITE)], [("primer vistazo", YEL)]], "tE.png", "ODONTOLOGÍA", 68, 38)
    spE = round((3.9 + 3.4) / DUR["E"], 3)
    phone_scene("E", [("05", 0, 3.9, spE), ("07", 1.0, 1.3, spE), ("07", 6.25, 0.6, spE), ("07", 8.7, 1.5, spE)], DUR["E"],
                [] + sub_overlays("vo", DUR["E"], 1715, voff("E"), vrng("E")), zoom=0.08, fy=0.7)
    # F cirugia + neurologia (contactar fácil)
    t = ttl([[("Contactarte nunca ", WHITE)], [("fue tan fácil", YEL)]], "tF.png", "CIRUGÍA PLÁSTICA", 68, 38)
    cl = gfx.callout("coF1.png", (112, 232), "Disponible en 2 idiomas", "Available in 2 languages")
    gfx.shade("shade_t.png", True)
    fullbleed_scene("F3", ("s1", 0.3, DUR["F3"] + 0.05, 1.0), DUR["F3"], sub_overlays("vo", DUR["F3"], 1715, voff("F3"), vrng("F3")), zoom=0.05, fy=0.5)
    fullbleed_scene("F1", ("r1", 0.0, round(DUR["F1"] + 0.05, 2), 1.0), DUR["F1"],
                    [] + sub_overlays("vo", DUR["F1"], 1715, voff("F1"), vrng("F1")), zoom=0.06, fy=0.45)
    fullbleed_scene("F2", ("r2", 0.3, round(DUR["F2"] + 0.05, 2), 1.0), DUR["F2"],
                    [] + sub_overlays("vo", DUR["F2"], 1715, voff("F2"), vrng("F2")), zoom=0.05, fy=0.85)
    # G herramientas interactivas
    t = ttl([[("Páginas web ", WHITE)], [("que convierten", WA)]], "tG.png", "NEUROLOGÍA", 68, 38)
    cen = gfx.callout("coG.png", (874, 243), "También en inglés", "Also in English")
    fullbleed_scene("G", ("br", 0.0, 3.67, round(3.67 / DUR["G"], 3)), DUR["G"],
                    [dict(png=cen, t0=0.5, t1=DUR["G"] - 0.1, x=0, y=0)] + sub_overlays("vo", DUR["G"], 1715, voff("G"), vrng("G")), zoom=0.05, fy=0.3)
    # M riesgo: M1 = sitio moderno en mockup, M2 = carrusel a pantalla completa
    gfx.shade("shade_t.png", True)
    t = ttl([[("Sin web moderna,", WHITE)], [("se van con la ", WHITE), ("competencia", RED)]], "tM.png", "EL RIESGO", 68, 38)
    t2, t1_ = A + "tM.png", None
    fullbleed_scene("M1", ("05", 4.5, DUR["M1"] + 0.05, 1.0), DUR["M1"],
                    [] + sub_overlays("vo", DUR["M1"], 1715, voff("M1"), vrng("M1")), zoom=0.06, fy=0.35)
    fullbleed_scene("M2", ("s2", 0, 3.28, round(3.28 / DUR["M2"], 3)), DUR["M2"],
                    [] + sub_overlays("vo", DUR["M2"], 1715, voff("M2"), vrng("M2")), zoom=0.05, fy=0.5)
    # T toma final (CTA)
    dT = PLAN["tf"]["D"]; tmT = PLAN["tf"]["tmap"]
    ovs = sub_overlays("tf", dT, 1340) + [dict(png=ec["cta"], t0=tmT(5.3), t1=dT, x="c", y=1560)]
    talk_scene("T", "tf", dT, [(0, dT * .45, 1.6, 1.46), (dT * .45, dT, 1.12, 1.24)], ovs)
    # S sitio C27Tech
    t = ttl([[("Webs y sistemas", WHITE)], [("que te traen ", WHITE), ("clientes", YEL)]], "tS.png", "C27TECH", 68, 38)
    cS, _ = gfx.chip("Empieza en 8 pasos y 15 minutos", "cS.png", kind="ok")
    fullbleed_scene("S", ("tc", 0, 8.35, round(8.35 / DUR["S"], 3)), DUR["S"], [], zoom=0.04, fy=0.5)
    # H end card
    ovs = [dict(png=ec["logo"], t0=0.2, t1=4.5, x="c", y=330), dict(png=ec["t1"][0], t0=0.6, t1=4.5, x="c", y=560),
           dict(png=ec["checks"], t0=1.1, t1=4.5, x="c", y=830, slide="right"), dict(png=ec["cta"], t0=1.7, t1=4.5, x="c", y=1400)]
    if "H" in SKIP: return
    ins = base_inputs(4.5)
    oi, op, last = overlays("b2", 3, ovs, 4.5)
    fl = ["[0:v]format=rgb24[b0]", "[b0][1:v]overlay=x='-200+120*sin(t*.9)':y='200+90*cos(t*.7)':format=auto[b1]",
          "[b1][2:v]overlay=x='450+100*cos(t*.8)':y='900+110*sin(t*.6)':format=auto[b2]"] + op
    run([FF, "-v", "error", "-y"] + ins + oi + ["-filter_complex", ";".join(fl), "-map", f"[{last}]", "-t", "4.5"] + ENC + [OUT + "H.mp4"])

G1, G2 = 0.2, 1.7   # pausas añadidas a la voz (G1 era 2.4: dejaba 2.6 s de silencio tras "WhatsApp")
_tv = PLAN["vo"]["tmap"]
VOB = [_tv(3.36), _tv(9.6), _tv(14.32), _tv(17.78)]; VOEND = _tv(23.74)
DUR = {"A": PLAN["02"]["D"], "B": 3.06, "C": PLAN["03"]["D"], "D": PLAN["01"]["D"],
       "E": round(0.3 + VOB[1] - 0.2 + T, 2), "F1": round(_tv(11.34) - VOB[1] + 0.1 + T + G1, 2), "F2": round(VOB[2] - _tv(11.34) - 0.1 + T, 2), "F3": round(G2 + T, 2), "G": round(VOB[3] - VOB[2] + T, 2),
       "M1": round(_tv(20.6) - VOB[3] + 0.2 + T, 2), "M2": round(VOEND - _tv(20.6) + 0.25 + T - 0.2 + 0.2, 2), "T": PLAN["tf"]["D"], "S": 4.2, "H": 4.5}
ORDER = ["A", "B", "C", "D", "E", "F1", "F2", "F3", "G", "M1", "M2", "T", "S", "H"]
TRANS = ["slideleft", "circleopen", "wipeup", "smoothleft", "zoomin", "slideup", "smoothleft", "slideleft", "zoomin", "zoomin", "zoomin", "zoomin", "fade"]  # antes fadewhite: destello blanco
STARTS = {}
t = 0
for k in ORDER:
    STARTS[k] = t; t += DUR[k] - T
TOTAL = t + T

def assemble():
    ins = []
    for k in ORDER: ins += ["-i", OUT + k + ".mp4"]
    fl, cur = [], "0:v"
    for i in range(1, len(ORDER)):
        off = round(STARTS[ORDER[i]], 3)
        fl.append(f"[{cur}][{i}:v]xfade=transition={TRANS[i - 1]}:duration={T}:offset={off}[x{i}]")
        cur = f"x{i}"
    ins += ["-f", "lavfi", "-t", f"{TOTAL:.2f}", "-i", "color=c=0x19C3B1:s=1080x20:r=30", "-f", "lavfi", "-t", f"{TOTAL:.2f}", "-i", "color=c=white@0.28:s=1080x20:r=30,format=rgba"]
    fl.append(f"[{cur}][{len(ORDER) + 1}:v]overlay=x=0:y=H-h:format=auto[tr]")
    fl.append(f"[tr][{len(ORDER)}:v]overlay=x='-W+W*t/{TOTAL:.2f}':y=H-h:eval=frame,format=yuv420p[vout]")
    run([FF, "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fl), "-map", "[vout]", "-r", "30", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", S + "video_nosound.mp4"])

def audio():
    sp = [("tf", "T", PLAN["tf"]["D"], 0), ("02", "A", PLAN["02"]["D"], 0), ("03", "C", PLAN["03"]["D"], 0), ("01", "D", PLAN["01"]["D"], 0)]
    ins = ["-i", MUSIC]
    fl = []
    n = 1
    lab = []
    for key, sc, d, _ in sp:
        ins += ["-i", S + f"fast/{key}.wav"]
        ms = int(STARTS[sc] * 1000)
        fl.append(f"[{n}:a]aformat=sample_rates=44100:channel_layouts=stereo,highpass=f=90,acompressor=threshold=-24dB:ratio=3:attack=5:release=80,loudnorm=I=-15:TP=-1.5:LRA=7,afade=t=out:st={d - 0.12}:d=0.12,adelay={ms}|{ms}[s{n}]")
        lab.append(f"[s{n}]"); n += 1
    ins += ["-i", S + "fast/vo.wav"]
    vms = int((STARTS["E"] + 0.3) * 1000)
    cA, cB = VOB[1] - 0.08, VOB[2] - 0.08
    CH = "aformat=sample_rates=44100:channel_layouts=stereo,highpass=f=100,afftdn=nr=24:nf=-42:tn=1,agate=threshold=0.012:ratio=2.5:attack=8:release=160:range=0.3,equalizer=f=220:t=q:w=1:g=-3,equalizer=f=3000:t=q:w=1:g=4,deesser=i=0.35:f=0.5,lowpass=f=12000,acompressor=threshold=-26dB:ratio=4:attack=4:release=90:makeup=3,loudnorm=I=-13:TP=-1.5:LRA=6"
    fl.append(f"[{n}:a]{CH},asplit=3[va][vb][vc]")
    for nm, (x0, x1), gap in (("va", (0, cA), 0), ("vb", (cA, cB), G1), ("vc", (cB, 999), G1 + G2)):
        d = int((vms / 1000 + x0 + gap) * 1000)
        fl.append(f"[{nm}]atrim={x0:.3f}:{x1:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,adelay={d}|{d}[{nm}o]")
    fl.append(f"[vao][vbo][vco]amix=inputs=3:normalize=0[s{n}]")
    lab.append(f"[s{n}]"); n += 1
    fl.append("".join(lab) + f"amix=inputs={len(lab)}:normalize=0,apad=whole_dur={TOTAL:.2f},asplit=2[sp][spk]")
    fl.append(f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{TOTAL:.2f},volume=0.55,afade=t=in:d=1.5,afade=t=out:st={TOTAL - 2.5:.2f}:d=2.5[mu]")
    fl.append("[mu][spk]sidechaincompress=threshold=0.015:ratio=8:attack=10:release=600:makeup=1[md]")
    sfx = []
    for i in range(1, len(ORDER)):
        if ORDER[i] in ("E", "F1", "F2", "F3", "G", "M1", "M2"): continue
        ms = int(max(0, STARTS[ORDER[i]] - 0.3) * 1000)
        ins += ["-i", WHOOSH]
        fl.append(f"[{n}:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:1.1,afade=t=in:d=0.05,afade=t=out:st=0.6:d=0.5,volume=0.7,adelay={ms}|{ms}[w{n}]")
        sfx.append(f"[w{n}]"); n += 1
    pops = [("B", 0.15), ("C", PLAN["03"]["tmap"](5.2)), ("C", PLAN["03"]["tmap"](6.0)), ("C", PLAN["03"]["tmap"](9.1)), ("D", 0.2), ("D", 0.95), ("D", 1.7), ("D", 2.5), ("T", PLAN["tf"]["tmap"](5.3))]
    for sc, tt in pops:
        ms = int((STARTS[sc] + tt) * 1000)
        ins += ["-i", POP]
        fl.append(f"[{n}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.9,adelay={ms}|{ms}[w{n}]")
        sfx.append(f"[w{n}]"); n += 1
    fl.append("[sp][md]" + "".join(sfx) + f"amix=inputs={2 + len(sfx)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,atrim=0:{TOTAL:.2f}[aout]")
    run([FF, "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fl), "-map", "[aout]", "-ar", "44100", "-c:a", "aac", "-b:a", "256k", S + "audio.m4a"])

if __name__ == "__main__":
    steps = sys.argv[1:] or ["scenes", "assemble", "audio", "mux"]
    if "prep" in steps:
        for k in SPEED: prep(k)
    if "scenes" in steps: build_all()
    if "assemble" in steps: assemble()
    if "audio" in steps: audio()
    if "mux" in steps:
        run([FF, "-v", "error", "-y", "-i", S + "video_nosound.mp4", "-i", S + "audio.m4a", "-c:v", "copy", "-c:a", "copy", "-shortest",
             "-movflags", "+faststart", V + "C27Tech_video_final.mp4"])
        print("OK", TOTAL)
