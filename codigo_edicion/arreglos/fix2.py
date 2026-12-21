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

# --- montaje ---
# V1 0-18.20 (sin "con estos clientes..."), V2 20.30-43.93 (sin web C27Tech), H nueva
# subtítulo "Mira lo que hicimos." sobre banda difuminada entre 17.70 y 18.20
fc = ("[0:v]split=3[a][b][bb];"
      "[bb]trim=0:18.2,setpts=PTS-STARTPTS,crop=1080:150:0:1392,gblur=sigma=18[band];"
      "[a]trim=0:18.2,setpts=PTS-STARTPTS[a0];"
      "[a0][band]overlay=0:1392:enable='between(t,17.69,18.3)'[a1];"
      "[2:v]format=rgba[s];[a1][s]overlay=0:1370:enable='between(t,17.69,18.3)',fps=30[v1];"
      "[b]trim=20.30:43.93,setpts=PTS-STARTPTS,fps=30[v2];"
      "[1:v]fps=30,format=yuv420p[v3];"
      "[v1][v2]xfade=transition=fade:duration=0.25:offset=17.95,fps=30[x1];"
      "[x1][v3]xfade=transition=fade:duration=0.3:offset=41.28,format=yuv420p[xv];"
      "[xv]drawbox=x=0:y=ih-20:w=iw:h=20:color=0x3a4250:t=fill[xt];"
      "[3:v]format=rgba[pb];[xt][pb]overlay=x='-W+W*t/45.78':y=H-h:eval=frame,format=yuv420p[vo];"
      "[0:a]asplit=3[p][q][r];"
      "[p]atrim=0:18.06,asetpts=PTS-STARTPTS[a1a];"
      "[q]atrim=20.36:44.20,asetpts=PTS-STARTPTS[a2a];"
      "[r]atrim=start=47.37,asetpts=PTS-STARTPTS[a3a];"
      "[a1a][a2a]acrossfade=d=0.05[y1];[y1][a3a]acrossfade=d=0.3[ao]")
run([FF, "-v", "error", "-y", "-i", SRC, "-i", O + "H.mp4", "-loop", "1", "-framerate", "30", "-t", "18.2", "-i", A + "sub_hic.png", "-f", "lavfi", "-t", "46", "-i", "color=c=0x19C3B1:s=1080x20:r=30",
     "-filter_complex", fc, "-map", "[vo]", "-map", "[ao]", "-r", "30", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
     "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "44100", "-movflags", "+faststart", O + "nuevo2.mp4"])
print("ok")
