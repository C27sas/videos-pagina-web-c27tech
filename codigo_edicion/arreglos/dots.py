"""Quita el punto final de los subtítulos: reproduce cada subtítulo con la misma fuente/posición
que gfx.sub_png, localiza los fotogramas donde aparece y rellena (inpaint) SOLO los píxeles del punto."""
import subprocess, sys, numpy as np, cv2, json
from PIL import Image, ImageDraw
sys.path.insert(0, "/Users/coronado/Desktop/videos pagina web c27tech/codigo_edicion")
import os; os.environ.setdefault("C27_ASSETS", "/private/tmp/claude-502/s/156688941532/scratchpad/a/")
import gfx
O = "/private/tmp/claude-502/s/156688941532/scratchpad/"
FF = O + "venv/lib/python3.9/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-x86_64-v7.1"
SRC, DST = sys.argv[1], sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else "fix"
W, H = 1080, 1920

CHUNKS = [["estás", "perdiendo", "pacientes."], ["consultorios", "médicos."], ["a", "tu", "WhatsApp."], ["tan", "fácil."],
          ["en", "pacientes."], ["visitas", "en", "pacientes."], ["con", "la", "competencia."], ["la", "competencia."],
          ["tu", "consultorio."], ["Escríbenos."], ["pacientes."], ["fácil."], ["médicos."], ["WhatsApp."], ["competencia."]]
YS = [1370, 1715, 1340]

def masks(words, y0):
    f, ws, total = gfx.subs(words, "x")
    full = Image.new("L", (W, 190)); fill = Image.new("L", (W, 190)); rest = Image.new("L", (W, 190))
    df, dl, dr = ImageDraw.Draw(full), ImageDraw.Draw(fill), ImageDraw.Draw(rest)
    x = (W - total) / 2
    for i, (t, w) in enumerate(zip(words, ws)):
        df.text((x, 95), t, font=f, fill=255, anchor="lm", stroke_width=9, stroke_fill=255)
        dl.text((x, 95), t, font=f, fill=255, anchor="lm")
        tt = t[:-1] if i == len(words) - 1 else t
        dr.text((x, 95), tt, font=f, fill=255, anchor="lm", stroke_width=9, stroke_fill=255)
        x += w + 26
    def big(im):
        a = np.zeros((H, W), np.uint8); a[y0:y0 + 190] = np.array(im); return a
    full, fill, rest = big(full), big(fill), big(rest)
    dot = (full > 0) & ~(rest > 0)
    dotfill = (fill > 0) & dot
    ring = (full > 0) & ~(cv2.dilate((fill > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    return fill > 128, dot, dotfill, ring

TPL = []
for words in CHUNKS:
    for y0 in YS:
        fm, dot, dotfill, ring = masks(words, y0)
        ys, xs = np.nonzero(fm)
        TPL.append(dict(words=words, y0=y0, fill=fm, dot=dot, dotfill=dotfill, ring=ring, bbox=(ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)))

def bright(fr):
    r, g, b = fr[..., 0].astype(int), fr[..., 1].astype(int), fr[..., 2].astype(int)
    return ((r > 190) & (g > 170) & ((b > 190) | ((r > 220) & (b < 150))))

def score(fr, t, dx):
    y0, y1, x0, x1 = t["bbox"]
    m = t["fill"][y0:y1, x0:x1]
    br = bright(fr[y0:y1, x0 + dx:x1 + dx])
    # coincidencia: píxeles de relleno brillantes y fuera del relleno no brillantes (cerca)
    inside = br[m].mean()
    rg = t["ring"][y0:y1, x0:x1]
    sub = fr[y0:y1, x0:x1].astype(int).max(axis=2)
    dark = (sub[rg] < 70).mean()
    return inside * dark

p = subprocess.Popen([FF, "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
if MODE == "fix":
    q = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-i", SRC,
                          "-map", "0:v", "-map", "1:a", "-c:a", "copy", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", DST], stdin=subprocess.PIPE)
log = []
prev = json.load(open(O + 'dotlog_scan.json'))
NEAR = {}
for fn, w, y0, *_ in prev:
    for k in range(fn - 12, fn + 13): NEAR.setdefault(k, set()).add((w, y0))
def parts(fr, t):
    y0, y1, x0, x1 = t["bbox"]
    inside = bright(fr[y0:y1, x0:x1])[t["fill"][y0:y1, x0:x1]].mean()
    sub = fr[y0:y1, x0:x1].astype(int).max(axis=2)
    dark = (sub[t["ring"][y0:y1, x0:x1]] < 70).mean()
    return inside, dark
n = 0
kern = np.ones((3, 3), np.uint8)
last_t = None
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
    keys = NEAR.get(n, set())
    hit = None
    for t in TPL:
        if (" ".join(t["words"]), t["y0"]) not in keys: continue
        i_, d_ = parts(fr, t)
        if i_ >= 0.85 and d_ >= 0.90: hit = (t, i_, d_); break
        if last_t is t and i_ >= 0.45 and d_ >= 0.78: hit = (t, i_, d_); break
    last_t = hit[0] if hit else None
    if hit:
        t, i_, d_ = hit
        if True:
            mask = cv2.dilate(t["dot"].astype(np.uint8), kern, iterations=2)
            if MODE == "fix":
                fr = cv2.inpaint(fr, mask * 255, 5, cv2.INPAINT_TELEA)
            log.append((n, " ".join(t["words"]), t["y0"], round(float(i_), 3), round(float(d_), 3)))

    if 1305 <= n <= 1335:  # zoom de salida: el subtítulo cambia de escala
        band = fr[1380:1700].astype(int)
        r, g, bl = band[..., 0], band[..., 1], band[..., 2]
        fillm = (((r > 200) & (g > 200) & (bl > 200)) | ((r > 220) & (g > 170) & (bl < 150))).astype(np.uint8)
        darkm = ((r < 50) & (g < 50) & (bl < 50)).astype(np.uint8)
        k, lab, st, cen = cv2.connectedComponentsWithStats(fillm, 8)
        for i in range(1, k):
            x, y, w, h, a = st[i]
            if 9 <= w <= 34 and 9 <= h <= 34 and a > 0.6 * w * h and abs(w - h) < 8:
                y0, y1, x0, x1 = max(0, y - 7), y + h + 7, max(0, x - 7), x + w + 7
                ring = darkm[y0:y1, x0:x1].sum() - darkm[y:y + h, x:x + w].sum()
                if ring < 0.55 * ((y1 - y0) * (x1 - x0) - w * h): continue
                left = fillm[max(0, y - 60):y + h, max(0, x - 36):max(0, x - 2)]
                right = fillm[max(0, y - 60):y + h, x + w + 2:x + w + 80]
                if left.sum() > 40 and right.sum() < 5 and y + h > 20:
                    m = np.zeros(fr.shape[:2], np.uint8)
                    m[1380 + y - 12:1380 + y + h + 12, x - 12:x + w + 12] = 255
                    # no tocar la letra: quitar del área todo lo que esté a la izquierda del borde del punto - 10
                    m[:, :max(0, x - 11)] = 0
                    if MODE == "fix": fr = cv2.inpaint(fr, m, 5, cv2.INPAINT_TELEA)
                    log.append((n, "GEN", 0, 0, 0))
    if MODE == "fix": q.stdin.write(fr.tobytes())
    n += 1
if MODE == "fix":
    q.stdin.close(); q.wait()
json.dump(log, open(O + "dotlog.json", "w"))
# resumen por tramos
grp = []
for fn, w, y0, s, d in log:
    if grp and grp[-1][2] == w and fn <= grp[-1][1] + 2: grp[-1][1] = fn
    else: grp.append([fn, fn, w, y0])
for g in grp: print(f"{g[0]/30:6.2f}-{g[1]/30:6.2f}  {g[2]}  (y={g[3]})")
