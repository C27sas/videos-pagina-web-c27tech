"""Oculta el subtítulo repetido "Creamos páginas web / que convierten visitas" que aparecía antes de tiempo
sobre la escena de odontología (fotogramas 947-997): acercamiento anclado arriba (x1.12) que deja la franja
de subtítulos fuera de cuadro. Rampa de entrada 944-947 y de salida 999-1004. Conserva la barra de progreso."""
import subprocess, sys, numpy as np, cv2
FF, SRC, DST = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 1080, 1920
ZMAX = 1.12
def zoom_for(n):
    if n < 944 or n > 1004: return 1.0
    if n <= 947: return 1 + (ZMAX - 1) * (n - 944) / 3
    if n <= 999: return ZMAX
    return ZMAX - (ZMAX - 1) * (n - 999) / 5
p = subprocess.Popen([FF, "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
q = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-i", SRC,
                      "-map", "0:v", "-map", "1:a", "-c:a", "copy", "-c:v", "libx264", "-crf", "15", "-preset", "medium",
                      "-pix_fmt", "yuv420p", "-movflags", "+faststart", DST], stdin=subprocess.PIPE)
n = 0
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    z = zoom_for(n)
    if z > 1.0:
        cw, ch = int(round(W / z)), int(round(H / z))
        x0 = (W - cw) // 2
        out = cv2.resize(fr[0:ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LANCZOS4)
        out[H - 20:] = fr[H - 20:]
        fr = out
    q.stdin.write(np.ascontiguousarray(fr).tobytes())
    n += 1
q.stdin.close(); q.wait()
print("frames", n)
