"""Paso 1 del arreglo de "estás perdiendo pacientes": para cada fotograma del video final (472-505)
encuentra el fotograma de la toma original 03 (ya pasada por el mismo tratamiento de color de build.py)
y la transformación (escala + desplazamiento) que la lleva al encuadre del video final."""
import subprocess, sys, json, glob, numpy as np, cv2
FF, FINAL, RAWDIR, OUT = sys.argv[1:5]
W, H = 1080, 1920
N0, N1 = 472, 505
raws = sorted(glob.glob(RAWDIR + "/f*.png"))
def load_final():
    p = subprocess.Popen([FF, "-v", "error", "-i", FINAL, "-vf", f"select='between(n,{N0},{N1})'", "-vsync", "0",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    fr = []
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        fr.append(np.frombuffer(b, np.uint8).reshape(H, W, 3).copy())
    return fr
finals = load_final()
mask = np.full((H, W), 255, np.uint8)
mask[1360:1600] = 0          # franja de subtítulos
mask[200:360] = 0            # chip "Web obsoleta"
mask[H - 30:] = 0            # barra de progreso
orb = cv2.ORB_create(4000)
rawcache = {}
def raw(i):
    if i not in rawcache: rawcache[i] = cv2.imread(raws[i])
    return rawcache[i]
def feats(img, m=None):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return orb.detectAndCompute(g, m)
rawfeat = {}
bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
def align(fi, ri):
    kf, df = feats(finals[fi], mask)
    if ri not in rawfeat: rawfeat[ri] = feats(raw(ri))
    kr, dr = rawfeat[ri]
    ms = bf.match(dr, df)
    if len(ms) < 30: return None, 1e9
    src = np.float32([kr[m.queryIdx].pt for m in ms]); dst = np.float32([kf[m.trainIdx].pt for m in ms])
    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0)
    if M is None: return None, 1e9
    wr = cv2.warpAffine(raw(ri), M, (W, H), flags=cv2.INTER_LINEAR)
    m = (mask > 0) & (wr.sum(axis=2) > 0)
    m[:1000] = False   # comparar la zona baja (donde importa)
    a = wr[m].astype(float); b = finals[fi][m].astype(float)
    # ajuste de ganancia simple por canal
    g = (a * b).sum(0) / np.maximum((a * a).sum(0), 1)
    err = np.abs(a * g - b).mean()
    return M, err
res = {}
guess = None
for fi in range(len(finals)):
    cands = range(len(raws)) if guess is None else range(max(0, guess - 4), min(len(raws), guess + 5))
    best = (1e9, None, None)
    for ri in cands:
        M, e = align(fi, ri)
        if e < best[0]: best = (e, ri, M)
    e, ri, M = best
    res[N0 + fi] = dict(raw=ri, M=M.tolist(), err=float(e))
    print(N0 + fi, "raw", ri, "err %.2f" % e, "scale %.4f" % np.hypot(M[0, 0], M[1, 0]), flush=True)
    guess = ri + 1
json.dump(res, open(OUT, "w"))
