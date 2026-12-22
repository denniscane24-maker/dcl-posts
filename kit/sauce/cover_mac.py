"""cover_mac.py OUT.jpg : puts the two cut-out people between back.png and front.png with plain ffmpeg. Masks come from cut.m (macOS Vision)."""
import subprocess, sys, os
F = os.path.expanduser("~/dcl-tools/ffmpeg")
# photo, mask, width, x, y, grade
P = [("k.jpg", "k_fg.png", 760, 400, 440, "eq=contrast=1.05:brightness=0.03:saturation=1.1"),
     ("f03.png", os.environ.get("DM", "m_fg.png"), 1300, -315, 330, "hqdn3d=3:3:0:0,colorbalance=rs=.05:gs=-.03:bs=-.02:rm=.07:gm=-.02:bm=-.05,curves=all='0/0 0.25/0.33 0.5/0.66 0.75/0.9 1/1',eq=saturation=1.12:contrast=1.06,unsharp=7:7:0.7")]
i = ["-i", "back.png"]; g = ""; last = "[0:v]"; n = 1
for k, (a, m, w, x, y, q) in enumerate(P):
    i += ["-i", a, "-i", m]
    g += f"[{n}:v]{q if k else 'null'},scale={w}:-2:flags=lanczos{'' if k else ','+q},format=rgb24,pad=iw+80:ih+80:40:40[p{k}];[{n+1}:v]format=gray,scale={w}:-2:flags=bicubic,lutyuv=y='clip((val-95)*2.2,0,255)',gblur=1,pad=iw+80:ih+80:40:40:black,split=3[m{k}][o{k}][h{k}];"
    g += f"[o{k}]gblur=7,lutyuv=y='clip((val-22)*14,0,255)',gblur=0.8[ow{k}];[ow{k}]split[ow{k}a][ow{k}b];[ow{k}a]lutyuv=y=255[wh{k}];[wh{k}][ow{k}b]alphamerge[ol{k}];[h{k}]gblur=22,lutyuv=y='val*0.6',split[s{k}a][s{k}b];[s{k}a]lutyuv=y=0[bl{k}];[bl{k}][s{k}b]alphamerge[sh{k}];[p{k}][m{k}]alphamerge[c{k}];"
    X, Y = x-40, y-40
    g += f"{last}[sh{k}]overlay={X}+6:{Y}+14:format=rgb[a{k}];[a{k}][ol{k}]overlay={X}:{Y}:format=rgb[b{k}];[b{k}][c{k}]overlay={X}:{Y}:format=rgb[d{k}];"; last = f"[d{k}]"; n += 2
g += f"{last}[{n}:v]overlay=0:0:format=rgb,crop=1080:1920:0:0[v]"
subprocess.run([F, "-v", "error", "-y"]+i+["-i", "front.png", "-filter_complex", g, "-map", "[v]", "-frames:v", "1", "-q:v", "2", "-pix_fmt", "yuvj444p", sys.argv[1]], check=True)
