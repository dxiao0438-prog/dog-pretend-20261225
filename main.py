#!/usr/bin/env python3
"""Golden retriever pretending it never touched the sofa cushion.
Pure stdlib raster drawing at 2048x2048, box-downscaled to 1024x1024 PNG.
"""
import math, os, random, struct, zlib

S = 2048
buf = bytearray(S * S * 3)

def px(x, y, c):
    if 0 <= x < S and 0 <= y < S:
        i = (y * S + x) * 3
        buf[i], buf[i+1], buf[i+2] = c

def blend(x, y, c, a):
    if 0 <= x < S and 0 <= y < S:
        i = (y * S + x) * 3
        buf[i]   = int(buf[i]   * (1-a) + c[0] * a)
        buf[i+1] = int(buf[i+1] * (1-a) + c[1] * a)
        buf[i+2] = int(buf[i+2] * (1-a) + c[2] * a)

def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(S, int(x1))
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, int(y0)), min(S, int(y1))):
        i = (y * S + x0) * 3
        buf[i:i+len(row)] = row

def ellipse(cx, cy, rx, ry, c, a=1.0):
    for y in range(int(cy-ry), int(cy+ry)+1):
        t = (y - cy) / ry
        if abs(t) > 1: continue
        w = rx * math.sqrt(1 - t*t)
        if a >= 1.0:
            rect(cx-w, y, cx+w, y+1, c)
        else:
            for x in range(int(cx-w), int(cx+w)+1):
                blend(x, y, c, a)

def ellipse_ring(cx, cy, rx, ry, thick, c):
    steps = max(64, int(2 * math.pi * max(rx, ry) / 4))
    for i in range(steps + 1):
        t = 2 * math.pi * i / steps
        ellipse(cx + rx*math.cos(t), cy + ry*math.sin(t), thick, thick, c)

def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys))+1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i+1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            rect(nodes[i], y, nodes[i+1], y+1, c)

def line(x0, y0, x1, y1, thick, c):
    d = max(1, int(math.hypot(x1-x0, y1-y0)))
    for i in range(d + 1):
        t = i / d
        ellipse(x0 + (x1-x0)*t, y0 + (y1-y0)*t, thick, thick, c)

def curve(pts, thick, c):
    # quadratic-ish smoothing through control points (Catmull-Rom)
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(p) - 3):
        for j in range(40):
            t = j / 40
            x = 0.5*((2*p[i+1][0]) + (-p[i][0]+p[i+2][0])*t +
                     (2*p[i][0]-5*p[i+1][0]+4*p[i+2][0]-p[i+3][0])*t*t +
                     (-p[i][0]+3*p[i+1][0]-3*p[i+2][0]+p[i+3][0])*t*t*t)
            y = 0.5*((2*p[i+1][1]) + (-p[i][1]+p[i+2][1])*t +
                     (2*p[i][1]-5*p[i+1][1]+4*p[i+2][1]-p[i+3][1])*t*t +
                     (-p[i][1]+3*p[i+1][1]-3*p[i+2][1]+p[i+3][1])*t*t*t)
            ellipse(x, y, thick, thick, c)

def rrect(x0, y0, x1, y1, r, c):
    rect(x0+r, y0, x1-r, y1, c); rect(x0, y0+r, x1, y1-r, c)
    for cx, cy in [(x0+r,y0+r),(x1-r,y0+r),(x0+r,y1-r),(x1-r,y1-r)]:
        ellipse(cx, cy, r, r, c)

# palette
INK    = (62, 42, 32)
WALL_T = (250, 231, 199); WALL_B = (243, 205, 158)
FLOOR  = (176, 116, 72);  FLOOR_D = (148, 92, 54)
TEAL   = (38, 128, 134);  TEAL_D = (24, 96, 104); TEAL_L = (72, 164, 168)
FLUFF  = (255, 252, 244); FLUFF_S = (226, 220, 205)
GOLD   = (232, 168, 74);  GOLD_D = (196, 128, 46); GOLD_L = (248, 205, 120)
CREAM  = (255, 240, 210); PINK = (244, 140, 150)
RED    = (196, 64, 58)

def fluff_cloud(cx, cy, scale, rng, n=16):
    puffs = []
    for _ in range(n):
        ang = rng.uniform(0, 2*math.pi); dist = rng.uniform(0, scale)
        x = cx + math.cos(ang)*dist*1.5; y = cy + math.sin(ang)*dist*0.62
        r = rng.uniform(scale*0.34, scale*0.62)
        puffs.append((x, y, r))
        ellipse(x, y + r*0.16, r, r*0.82, FLUFF_S)
        ellipse(x, y, r, r*0.82, FLUFF)
    ellipse(cx, cy, scale*0.72, scale*0.5, FLUFF)
    # shaded crescents so stuffing reads as fibre, not soap bubbles
    for x, y, r in puffs[::2]:
        for i in range(14):
            t = 0.25 + 1.1 * i / 13
            ellipse(x + r*0.78*math.cos(t), y + r*0.64*math.sin(t),
                    max(3, scale*0.022), max(3, scale*0.022), FLUFF_S)

def draw():
    rng = random.Random(20261225)
    # wall gradient + floor
    for y in range(0, 1520):
        t = y / 1520
        c = tuple(int(WALL_T[i]*(1-t) + WALL_B[i]*t) for i in range(3))
        rect(0, y, S, y+1, c)
    rect(0, 1520, S, S, FLOOR)
    for i, y in enumerate(range(1580, S, 118)):
        rect(0, y, S, y+7, FLOOR_D)
    for x in range(-200, S, 360):
        line(x, 1520, x-170, S, 4, FLOOR_D)
    rect(0, 1496, S, 1524, (255, 246, 226))  # skirting
    # crooked picture frame (collateral damage)
    poly([(300,250),(660,190),(700,540),(340,610)], (122, 78, 44))
    poly([(345,295),(625,245),(655,500),(380,560)], (190, 224, 232))
    ellipse(500, 405, 95, 80, GOLD)          # portrait of a very good boy
    ellipse(462, 380, 20, 34, GOLD_D); ellipse(540, 380, 20, 34, GOLD_D)
    ellipse(478, 398, 10, 13, INK); ellipse(524, 398, 10, 13, INK)
    ellipse(501, 438, 22, 15, INK)
    line(500, 205, 500, 120, 5, INK)         # nail it is slipping off
    ellipse(500, 112, 13, 13, INK)
    # rug
    ellipse(1024, 1835, 880, 205, (206, 96, 82))
    ellipse(1024, 1835, 790, 168, (224, 128, 102))
    ellipse(1024, 1835, 640, 122, (238, 172, 128))

    # ---- sofa ----
    ellipse(1024, 1565, 860, 95, (0, 0, 0), 0.20)          # shadow
    rrect(215, 640, 1833, 1180, 110, TEAL_D)               # backrest
    rrect(255, 680, 1793, 1140, 90, TEAL)
    line(1024, 700, 1024, 1120, 7, TEAL_D)                 # centre seam
    for bx in (560, 1488):                                  # buttons
        for by in (830, 990):
            ellipse(bx, by, 17, 17, TEAL_D)
    rrect(150, 930, 455, 1520, 105, TEAL_D)                 # arms
    rrect(1593, 930, 1898, 1520, 105, TEAL_D)
    rrect(185, 965, 425, 1490, 85, TEAL)
    rrect(1623, 965, 1863, 1490, 85, TEAL)
    ellipse(305, 985, 118, 62, TEAL_L); ellipse(1743, 985, 118, 62, TEAL_L)
    rrect(420, 1130, 1010, 1405, 55, TEAL_L)                # left seat cushion (survivor)
    rrect(1038, 1130, 1628, 1405, 55, TEAL_D)               # right cushion shell
    # exploded right cushion: torn hole + bursting stuffing (kept right of dog)
    ellipse(1445, 1285, 215, 118, (16, 66, 72))
    fluff_cloud(1465, 1200, 205, rng, 22)
    fluff_cloud(1300, 1085, 115, rng, 12)
    fluff_cloud(1585, 1055, 110, rng, 12)
    poly([(1280,1360),(1420,1245),(1390,1410),(1300,1415)], TEAL)   # torn flaps
    poly([(1590,1360),(1490,1255),(1630,1405)], TEAL_L)
    line(1280, 1360, 1420, 1245, 7, FLUFF)
    line(1590, 1360, 1490, 1255, 7, FLUFF)
    for sx in range(1100, 1600, 62):        # burst stitching along cushion seam
        line(sx, 1162, sx+30, 1162, 6, (255, 240, 200))
    # left cushion also chewed at the corner
    ellipse(470, 1210, 92, 66, (16, 66, 72))
    fluff_cloud(475, 1185, 82, rng, 10)
    # stuffing draped over arms / back
    fluff_cloud(320, 940, 105, rng, 12)
    fluff_cloud(1745, 935, 115, rng, 12)
    fluff_cloud(700, 665, 95, rng, 10)
    fluff_cloud(1420, 650, 105, rng, 10)
    # flying fluff bits
    for _ in range(46):
        x = rng.uniform(120, 1930); y = rng.uniform(430, 1480)
        r = rng.uniform(14, 44)
        if 620 < x < 1430 and 380 < y < 1150:   # keep dog's face zone clearer
            continue
        ellipse(x, y+r*0.2, r, r*0.8, FLUFF_S)
        ellipse(x, y, r, r*0.8, FLUFF)

    # ---- golden retriever, sitting proudly centre stage ----
    ellipse(1024, 1895, 470, 80, (0, 0, 0), 0.22)
    # tail sweeping the fluff, wag arcs
    curve([(1330,1720),(1560,1760),(1700,1660),(1725,1520)], 58, GOLD_D)
    curve([(1330,1720),(1560,1760),(1700,1660),(1725,1520)], 40, GOLD)
    ellipse(1728, 1505, 62, 78, GOLD_L)
    for r in (190, 265):
        for i in range(26):
            t = -1.15 + 1.15*i/25
            ellipse(1640 + r*math.cos(t), 1620 + r*math.sin(t)*0.72, 9, 9, INK)
    # haunches + body
    ellipse(745, 1665, 215, 265, GOLD_D)
    ellipse(1303, 1665, 215, 265, GOLD_D)
    ellipse(1024, 1480, 360, 430, GOLD)
    ellipse(1024, 1560, 245, 345, CREAM)                    # proud chest
    for i in range(7):                                      # chest fluff zigzag
        x = 880 + i*48
        poly([(x,1300),(x+48,1300),(x+24,1375)], CREAM)
    # front legs, perfectly parallel, paws together = innocence
    rrect(845, 1460, 985, 1870, 62, GOLD)
    rrect(1063, 1460, 1203, 1870, 62, GOLD)
    ellipse(915, 1882, 105, 58, GOLD_L)
    ellipse(1133, 1882, 105, 58, GOLD_L)
    for px_ in (878, 915, 952, 1096, 1133, 1170):
        line(px_, 1862, px_, 1908, 6, GOLD_D)
    ellipse(720, 1890, 130, 55, GOLD_L)                     # back paws splayed
    ellipse(1328, 1890, 130, 55, GOLD_L)
    # ears (floppy, darker)
    ellipse(700, 800, 128, 265, GOLD_D)
    ellipse(1348, 800, 128, 265, GOLD_D)
    ellipse(712, 830, 82, 205, (172, 106, 38))
    ellipse(1336, 830, 82, 205, (172, 106, 38))
    # head held high
    ellipse(1024, 760, 345, 320, GOLD)
    ellipse(1024, 700, 300, 255, GOLD_L)
    ellipse(850, 905, 130, 105, GOLD_L)                     # cheeks
    ellipse(1198, 905, 130, 105, GOLD_L)
    ellipse(1024, 935, 185, 140, CREAM)                     # muzzle
    ellipse(1024, 872, 82, 56, (74, 48, 40))                # nose
    ellipse(995, 852, 28, 16, (255, 255, 255), 0.55)
    line(1024, 925, 1024, 975, 8, INK)
    curve([(1024,975),(960,1015),(905,995)], 8, INK)        # tiny innocent smile
    curve([(1024,975),(1088,1015),(1143,995)], 8, INK)
    ellipse(1135, 1018, 42, 58, PINK)                       # tongue tip peeking
    line(1135, 985, 1135, 1055, 5, (214, 104, 118))
    # eyes: huge, glossy, sliding sideways away from the wreckage
    for ex in (862, 1186):
        ellipse(ex, 720, 88, 102, (255, 255, 255))
        ellipse(ex-38, 688, 52, 62, (96, 56, 28))           # iris looking up-left
        ellipse(ex-42, 690, 30, 38, (30, 20, 16))
        ellipse(ex-58, 662, 16, 20, (255, 255, 255))
        ellipse(ex-22, 712, 8, 10, (255, 255, 255))
        curve([(ex-88,672),(ex-40,612),(ex+55,600),(ex+90,650)], 11, INK)  # lid
    # raised innocent brows
    curve([(772,565),(850,520),(945,545)], 15, GOLD_D)
    curve([(1103,545),(1198,520),(1276,565)], 15, GOLD_D)
    ellipse(790, 835, 52, 30, PINK, 0.45)                   # blush
    ellipse(1258, 835, 52, 30, PINK, 0.45)
    # halo, tilted — he is an angel, obviously
    ellipse_ring(1024, 372, 215, 58, 17, (250, 196, 60))
    ellipse_ring(1024, 362, 215, 58, 8, (255, 226, 130))
    # evidence: fluff wig on head, fluff on nose, fluff beard
    fluff_cloud(905, 478, 95, rng, 12)
    fluff_cloud(1150, 462, 80, rng, 10)
    ellipse(1085, 845, 40, 30, FLUFF); ellipse(1105, 828, 28, 22, FLUFF)
    fluff_cloud(1024, 1105, 85, rng, 9)
    # red collar + tag (proud, owned, loved)
    curve([(800,1135),(1024,1215),(1248,1135)], 34, RED)
    ellipse(1024, 1228, 44, 44, (250, 196, 60))
    ellipse(1024, 1228, 30, 30, (255, 226, 130))
    poly([(1024,1208),(1032,1222),(1047,1222),(1036,1232),(1040,1247),
          (1024,1238),(1008,1247),(1012,1232),(1001,1222),(1016,1222)], RED)

    # ---- foreground: fluff sea + torn cushion on floor ----
    fluff_cloud(300, 1905, 185, rng, 18)
    fluff_cloud(1760, 1910, 195, rng, 18)
    fluff_cloud(1024, 2055, 235, rng, 14)   # low centre: proud paws stay visible
    fluff_cloud(545, 1995, 125, rng, 12)
    fluff_cloud(1515, 2000, 130, rng, 12)
    for fx, fy in [(430,1935),(1610,1945),(700,2030),(1360,2040)]:  # fabric scraps
        poly([(fx,fy),(fx+95,fy-28),(fx+70,fy+42),(fx-25,fy+30)], TEAL)
        line(fx, fy, fx+95, fy-28, 5, FLUFF)
    poly([(150,1620),(470,1560),(540,1760),(210,1830)], TEAL_D)   # fallen cushion
    poly([(185,1645),(450,1595),(505,1745),(235,1795)], TEAL)
    ellipse(345, 1695, 130, 72, (16, 66, 72))
    fluff_cloud(345, 1665, 115, rng, 14)
    for _ in range(60):                                     # scattered bits on floor
        x = rng.uniform(60, 1990); y = rng.uniform(1560, 2020)
        r = rng.uniform(12, 40)
        ellipse(x, y+r*0.2, r, r*0.75, FLUFF_S)
        ellipse(x, y, r, r*0.75, FLUFF)
    # a single incriminating fluff on the proud paw
    ellipse(1133, 1852, 46, 32, FLUFF); ellipse(1165, 1838, 30, 24, FLUFF)

def write_png(path):
    # box downscale 2048 -> 1024
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            i = (y * 1024 + x) * 3
            for ch in range(3):
                s = 0
                for dy in (0, 1):
                    base = ((2*y+dy) * S + 2*x) * 3 + ch
                    s += buf[base] + buf[base+3]
                out[i+ch] = s // 4
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += out[y*3072:(y+1)*3072]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        n = write_png(path)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
        n = write_png(path)
    print(f"wrote {path} ({n} bytes)")

if __name__ == "__main__":
    main()
