"""Alarga la web del cirujano 2,57 s: recupera de la versión original (v1) la toma continua del hero
(fotogramas 760-835), con un acercamiento suave (1.0 -> 1.12, anclado arriba) que deja fuera de cuadro
los subtítulos repetidos; la barra de progreso se conserva. Audio: el original continuo de esa pausa."""
import subprocess, numpy as np, cv2
O = "/private/tmp/claude-502/s/156688941532/scratchpad/"
FF = O + "venv/lib/python3.9/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-x86_64-v7.1"
W, H = 1080, 1920
p = subprocess.Popen([FF, "-v", "error", "-i", O + "v1.mp4", "-vf", "select='between(n,760,841)'", "-vsync", "0",
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
q = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                      "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", O + "ins.mp4"], stdin=subprocess.PIPE)
k = 0
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    n = 760 + k
    if n <= 835:
        t = (n - 760) / 30
        z = 1 + 0.12 * min(1.0, t / 0.13) ** 0.7 if t < 0.13 else 1.12
        cw, ch = int(round(W / z)), int(round(H / z))
        x0 = (W - cw) // 2
        crop = fr[0:ch, x0:x0 + cw]
        out = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LANCZOS4)
        out[H - 20:] = fr[H - 20:]  # barra de progreso original
        fr = out
    q.stdin.write(np.ascontiguousarray(fr).tobytes())
    k += 1
q.stdin.close(); q.wait()
print("frames", k)
