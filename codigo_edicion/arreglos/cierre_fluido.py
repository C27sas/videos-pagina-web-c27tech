"""Cierre fluido:
- Recorta la escena del sitio C27Tech (queda ~1.5 s) y pasa al cierre con un fundido corto.
- Desde el final de la voz ("Escríbenos") la música se reconstruye con la canción original, continua y sin saltos,
  subiendo el volumen de forma gradual (antes había un hueco de volumen y un salto de 0.68 s en la canción).
- Rehace la barra de progreso para la nueva duración."""
import subprocess, sys, numpy as np
FF, SRC, MUSIC, WHOOSH, DST, TMPV = sys.argv[1:7]
W, H, FPS, SR = 1080, 1920, 30, 44100
CUT_A, B0, XF = 1450, 1510, 9          # último fotograma del sitio C27Tech, primer fotograma limpio del cierre, fundido
DROP = B0 - CUT_A                      # fotogramas que se quitan
T_VOZ = 47.15                          # punto de empalme: "Escríbenos" termina en 46.6 s (medido); el audio original se conserva hasta 47.0 s
WH1 = 46.23                            # whoosh de entrada a la escena C27Tech (ya existía)

def dec_audio(path, extra=()):
    b = subprocess.run([FF, "-v", "error", *extra, "-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).astype(np.float64)

# ---------- video ----------
n_src = 1625                           # fotogramas de "version final salud 1" (54.17 s)
NOUT = n_src - DROP
TOT2 = NOUT / FPS
p = subprocess.Popen([FF, "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
q = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", TMPV], stdin=subprocess.PIPE)
TEAL = None
held = {}
j = 0
def bar(fr, j, full):
    w = int(round(W * (j / FPS) / TOT2))
    if full:
        base = fr[H - 24:H - 20].astype(np.float32).mean(axis=0)
        fr[H - 20:] = np.clip(base * 0.72 + 255 * 0.28, 0, 255).astype(np.uint8)[None]
    fr[H - 20:, :w] = TEAL
    return fr
n = 0
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
    if TEAL is None and n == 300: TEAL = fr[H - 10, 5].copy()
    if n < CUT_A:
        if TEAL is None: TEAL = np.array([171, 189, 20], np.uint8)
        q.stdin.write(bar(fr, j, False).tobytes()); j += 1
    elif n < CUT_A + XF:
        held[n] = fr
    elif B0 <= n < B0 + XF:
        a = (n - B0 + 1) / (XF + 1)
        mix = (held[CUT_A + n - B0].astype(np.float32) * (1 - a) + fr.astype(np.float32) * a).astype(np.uint8)
        q.stdin.write(bar(mix, j, True).tobytes()); j += 1
    elif n >= B0 + XF:
        q.stdin.write(bar(fr, j, True).tobytes()); j += 1
    n += 1
q.stdin.close(); q.wait()
assert n == n_src, n
print("fotogramas", n, "->", j, "duración %.2f s" % (j / FPS))
TOT2 = j / FPS

# ---------- audio ----------
orig = dec_audio(SRC)
mus = dec_audio(MUSIC)
wh = dec_audio(WHOOSH)[: int(1.1 * SR)]
env = np.ones(len(wh)); f_in = int(0.05 * SR); env[:f_in] = np.linspace(0, 1, f_in)
s_out = int(0.6 * SR); env[s_out:] = np.linspace(1, 0, len(wh) - s_out); wh = wh * env[:, None]

def ls_gain(t0, t1):
    a = mus[int(t0 * SR):int(t1 * SR)]; b = orig[int(t0 * SR):int(t1 * SR)]
    return float((a * b).sum() / (a * a).sum())
g_duck = ls_gain(46.95, 47.15)        # volumen de la música justo en el empalme
g_full = ls_gain(47.5, 48.7) * 0.7    # -3 dB: entrada más suave en el cierre
print("ganancia música: empalme %.3f  sola %.3f" % (g_duck, g_full))
NS = int(round(TOT2 * SR))
t = np.arange(NS) / SR
g = np.full(NS, g_full)
r0, r1 = T_VOZ - 0.15, T_VOZ + 0.8    # sube gradual desde el nivel del empalme
g[t < r0] = g_duck
m = (t >= r0) & (t < r1); x = (t[m] - r0) / (r1 - r0); g[m] = g_duck + (g_full - g_duck) * x
fo = TOT2 - 2.5; m = t >= fo; g[m] *= np.clip(1 - (t[m] - fo) / 2.5, 0, 1)
new = mus[:NS] * g[:, None]
kw = g_full * 0.7 / 0.55
for tw, vol in ((CUT_A / FPS - 0.25, 0.6),):   # el whoosh de entrada ya está en el audio original
    i0 = int(tw * SR); seg = wh[: NS - i0]; new[i0:i0 + len(seg)] += seg * kw * vol
out = new.copy()
cf0, cf1 = int((T_VOZ - 0.15) * SR), int((T_VOZ + 0.15) * SR)
out[:cf0] = orig[:cf0]
a = np.linspace(0, 1, cf1 - cf0)[:, None]
out[cf0:cf1] = orig[cf0:cf1] * (1 - a) + new[cf0:cf1] * a
peak = np.abs(out).max(); print("pico %.3f" % peak)
if peak > 0.97: out *= 0.97 / peak
p = subprocess.run([FF, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-i", TMPV, "-map", "1:v", "-map", "0:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", DST],
                   input=out.astype(np.float32).tobytes())
print("ok", p.returncode)
