"""Paso 2: reconstruye el fondo bajo "estás perdiendo pacientes" con la toma original 03 alineada
(subtitulo_largo_align.py) y vuelve a dibujar el subtítulo más pequeño (cabe con margen), con el mismo estilo
y la misma palabra resaltada en cada fotograma."""
import subprocess, sys, os, json, numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("C27_ASSETS", "/tmp/")
import gfx
FF, SRC, RAWDIR, ALIGN, DST = sys.argv[1:6]
W, H = 1080, 1920
AL = {int(k): v for k, v in json.load(open(ALIGN)).items() if int(k) <= 502}  # 503-505: transición
BLEND = {503: 0.25, 504: 0.5, 505: 0.75}  # fundido corto del fotograma 502 corregido al 506
WORDS = ["estás", "perdiendo", "pacientes"]
Y0 = 1370  # misma posición que sub_overlays de las escenas habladas

# máscara exacta del subtítulo original (relleno + contorno de 9 px)
f76 = gfx.F(76); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
OLDW = ["estás", "perdiendo", "pacientes."]  # el original se centró con el punto final
ws76 = [d0.textlength(t, font=f76) for t in OLDW]; tot76 = sum(ws76) + 26 * 2
old = Image.new("L", (W, 190)); do = ImageDraw.Draw(old); x = (W - tot76) / 2
boxes = []
for t, w in zip(OLDW, ws76):
    do.text((x, 95), t, font=f76, fill=255, anchor="lm", stroke_width=9, stroke_fill=255)
    boxes.append((int(x), int(x + w))); x += w + 26
oldmask = np.zeros((H, W), np.uint8); oldmask[Y0:Y0 + 190] = np.array(old)
oldmask = cv2.dilate((oldmask > 0).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=6)
farmask = cv2.dilate(oldmask, np.ones((3, 3), np.uint8), iterations=8)

# subtítulo nuevo: mismo estilo, letra más pequeña para dejar margen
SZ, SP, STK = 62, 21, 8
fN = gfx.F(SZ)
wsN = [d0.textlength(t, font=fN) for t in WORDS]; totN = sum(wsN) + SP * 2
def new_sub(active):
    im = Image.new("RGBA", (W, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = (W - totN) / 2
    for i, (t, w) in enumerate(zip(WORDS, wsN)):
        d.text((x, 95), t, font=fN, fill=gfx.YEL if i == active else gfx.WHITE, anchor="lm", stroke_width=STK, stroke_fill=(0, 0, 0, 255))
        x += w + SP
    return np.array(im)
SUBS = [new_sub(i) for i in range(3)]
print("ancho original %.0f px -> nuevo %.0f px" % (tot76, totN))

def active_word(fr):
    y = Y0 + 95
    band = fr[y - 25:y + 25].astype(int)
    b, g, r = band[..., 0], band[..., 1], band[..., 2]
    yel = (r > 220) & (g > 170) & (b < 140)
    sc = [yel[:, a:b_].mean() for a, b_ in boxes]
    return int(np.argmax(sc))

p = subprocess.Popen([FF, "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
q = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-i", SRC,
                      "-map", "0:v", "-map", "1:a", "-c:a", "copy", "-c:v", "libx264", "-crf", "15", "-preset", "medium",
                      "-pix_fmt", "yuv420p", "-movflags", "+faststart", DST], stdin=subprocess.PIPE)
n = 0
log = []
pending = []
last_fixed = None
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
    if n in AL:
        act = active_word(fr)
        a = AL[n]
        raw = cv2.imread(os.path.join(RAWDIR, "f%03d.png" % a["raw"]))
        wr = cv2.warpAffine(raw, np.array(a["M"]), (W, H), flags=cv2.INTER_CUBIC).astype(np.float32)
        y0, y1 = Y0 - 60, Y0 + 250
        F_ = fr[y0:y1].astype(np.float32); R_ = wr[y0:y1]
        m = oldmask[y0:y1]
        valid = ((farmask[y0:y1] == 0) & (R_.sum(axis=2) > 0)).astype(np.float32)
        L = np.log(F_ + 4) - np.log(R_ + 4)
        num = cv2.GaussianBlur(L * valid[..., None], (0, 0), 22); den = cv2.GaussianBlur(valid, (0, 0), 22)[..., None]
        Lf = num / np.maximum(den, 1e-3)
        clean = np.clip((R_ + 4) * np.exp(Lf) - 4, 0, 255)
        alpha = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0)[..., None]
        F_ = F_ * (1 - alpha) + clean * alpha
        fr[y0:y1] = np.clip(F_, 0, 255).astype(np.uint8)
        s = SUBS[act]; sa = s[..., 3:4].astype(np.float32) / 255
        reg = fr[Y0:Y0 + 190].astype(np.float32)
        fr[Y0:Y0 + 190] = np.clip(reg * (1 - sa) + s[..., 2::-1].astype(np.float32) * sa, 0, 255).astype(np.uint8)
        log.append((n, act))
        if n == 502: last_fixed = fr.copy()
    if n in BLEND: pending.append(fr)  # se escriben cuando llegue el 506
    elif n == 506:
        for k, (nn, a_) in enumerate(sorted(BLEND.items())):
            q.stdin.write(np.clip(last_fixed * (1 - a_) + fr * a_, 0, 255).astype(np.uint8).tobytes())
        q.stdin.write(fr.tobytes())
    else:
        q.stdin.write(fr.tobytes())
    n += 1
q.stdin.close(); q.wait()
print("fotogramas corregidos", len(log), "resaltado:", "".join(str(a) for _, a in log))
