import subprocess, sys
O = "/private/tmp/claude-502/s/156688941532/scratchpad/"
A = O + "a/"
FF = O + "venv/lib/python3.9/site-packages/imageio_ffmpeg/binaries/ffmpeg-macos-x86_64-v7.1"
SRC = "/Users/coronado/Desktop/videos pagina web c27tech/Video sector salud.mp4"

def run(c):
    r = subprocess.run(c, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)

# --- tarjeta final (misma lógica que la escena H de build.py) ---
def overlays(base, first, ovs, D):
    ins, parts, cur = [], [], base
    for k, o in enumerate(ovs):
        i = first + k
        ins += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", o["png"]]
        t0, t1, fd = o["t0"], o["t1"], o.get("fd", 0.3)
        f = f"[{i}:v]format=rgba,fade=t=in:st={t0}:d={fd}:alpha=1,fade=t=out:st={t1 - fd}:d={fd}:alpha=1[o{k}]"
        parts.append(f)
        x, y = "(W-w)/2", str(o["y"])
        sl = o.get("slide", "up")
        if sl == "up": y = f"{y}+80*pow(max(0,1-(t-{t0})/0.45),3)"
        elif sl == "right": x = f"{x}+300*pow(max(0,1-(t-{t0})/0.45),3)"
        parts.append(f"[{cur}][o{k}]overlay=x='{x}':y='{y}':enable='between(t,{t0},{t1})':format=auto[c{k}]")
        cur = f"c{k}"
    return ins, parts, cur

D = 4.5
ovs = [dict(png=A + "end_logo.png", t0=0.2, t1=D, y=330), dict(png=A + "end_t1.png", t0=0.6, t1=D, y=560),
       dict(png=A + "end_checks.png", t0=1.1, t1=D, y=830, slide="right"), dict(png=A + "end_cta.png", t0=1.7, t1=D, y=1400)]
ins = []
for p in ["bg.png", "glow_t.png", "glow_v.png"]:
    ins += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", A + p]
oi, op, last = overlays("b2", 3, ovs, D + 1)
fl = ["[0:v]format=rgb24[b0]", "[b0][1:v]overlay=x='-200+120*sin(t*.9)':y='200+90*cos(t*.7)':format=auto[b1]",
      "[b1][2:v]overlay=x='450+100*cos(t*.8)':y='900+110*sin(t*.6)':format=auto[b2]"] + op
run([FF, "-v", "error", "-y"] + ins + oi + ["-filter_complex", ";".join(fl), "-map", f"[{last}]", "-t", str(D),
     "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "13", "-preset", "veryfast", O + "H.mp4"])

