# C:\Users\user\.gemini\antigravity\scratch\hollow-stalker-bedrock\build_bedrock_packs.py
import json
import math
import os
import random
import shutil
import struct
import zlib

PC_ROOT = r"C:\Users\user\.gemini\antigravity\scratch\hollow-stalker-mod"
PC_RES = os.path.join(PC_ROOT, "src", "main", "resources")
PC_ASSETS = os.path.join(PC_RES, "assets", "hollowstalker")
PC_CLASSIC = os.path.join(PC_RES, "resourcepacks", "classic_old_horror", "assets", "minecraft", "textures")

OUT_ROOT = r"C:\Users\user\.gemini\antigravity\scratch\hollow-stalker-bedrock"
BP = os.path.join(OUT_ROOT, "HollowStalker_BP")
RP = os.path.join(OUT_ROOT, "HollowStalker_RP")

BP_HEADER_UUID = "9a4c6e12-4b88-4c1f-9a21-6c7d8e9f0101"
BP_DATA_UUID   = "9a4c6e12-4b88-4c1f-9a21-6c7d8e9f0102"
BP_SCRIPT_UUID = "9a4c6e12-4b88-4c1f-9a21-6c7d8e9f0103"
RP_HEADER_UUID = "9a4c6e12-4b88-4c1f-9a21-6c7d8e9f0201"
RP_RES_UUID    = "9a4c6e12-4b88-4c1f-9a21-6c7d8e9f0202"

# ============================================================
# PURE-PYTHON PNG WRITER (ZERO EXTERNAL DEPENDENCIES)
# ============================================================
def write_png_rgba(path, width, height, rgba_bytes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(rgba_bytes[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", ihdr))
        f.write(chunk(b"IDAT", idat))
        f.write(chunk(b"IEND", b""))

def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)

def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

# ============================================================
# 1. GENERATE CRISP 256x256 PURE-3D CRIMSON HORROR ENTITY ATLAS
# ============================================================
# Tile grid (4x4 tiles of 64x64 pixels each):
#   (0,0) = crimson_face    : flayed deep crimson blood-red horror flesh with dark veins & muscle fibers
#   (1,0) = socket_dark     : deeply blackened crimson eye-socket shadow skin
#   (2,0) = eyeball_sclera  : eerie pale off-white bloodshot eyeball sclera
#   (3,0) = void_black      : pure pitch-black staring pupil & gaping throat abyss
#   (0,1) = exposed_bone    : weathered blood-stained pale skeletal ribs, sternum, spine, clavicles
#   (1,1) = body_flesh      : emaciated corpse-ash & dried crimson striated limbs & torso
#   (2,1) = rotting_core    : clotted dark blood-red inner ribcage core & taut cheek sinews
#   (3,1) = bloody_claws    : darkened razor claws dipped in dried blood
#   (0,2) = stained_teeth   : sharp stained ivory-bone fangs
TILE_UV = {
    "crimson_face":   (2,   2,   60, 60),
    "socket_dark":    (66,  2,   60, 60),
    "eyeball_sclera": (130, 2,   60, 60),
    "void_black":     (194, 2,   60, 60),
    "exposed_bone":   (2,   66,  60, 60),
    "body_flesh":     (66,  66,  60, 60),
    "rotting_core":   (130, 66,  60, 60),
    "bloody_claws":   (194, 66,  60, 60),
    "stained_teeth":  (2,   130, 60, 60),
}

def per_face_uv(tile_name, front_tile=None):
    u, v, w, h = TILE_UV[tile_name]
    face = {"uv": [u, v], "uv_size": [w, h]}
    out = {
        "north": dict(face),
        "south": dict(face),
        "east":  dict(face),
        "west":  dict(face),
        "up":    dict(face),
        "down":  dict(face),
    }
    if front_tile is not None:
        fu, fv, fw, fh = TILE_UV[front_tile]
        out["north"] = {"uv": [fu, fv], "uv_size": [fw, fh]}
    return out

def generate_entity_atlas(out_path):
    W, H = 256, 256
    buf = bytearray(W * H * 4)

    def hash_noise(x, y, seed):
        n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

    def smooth_noise(x, y, scale, seed):
        fx = x / scale
        fy = y / scale
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        tx, ty = fx - ix, fy - iy
        tx = tx * tx * (3.0 - 2.0 * tx)
        ty = ty * ty * (3.0 - 2.0 * ty)
        v00 = hash_noise(ix, iy, seed)
        v10 = hash_noise(ix + 1, iy, seed)
        v01 = hash_noise(ix, iy + 1, seed)
        v11 = hash_noise(ix + 1, iy + 1, seed)
        a = v00 + (v10 - v00) * tx
        b = v01 + (v11 - v01) * tx
        return a + (b - a) * ty

    def fbm(x, y, seed):
        return (smooth_noise(x, y, 11.0, seed) * 0.55
                + smooth_noise(x, y, 5.0, seed + 17) * 0.30
                + smooth_noise(x, y, 2.3, seed + 41) * 0.15)

    def set_px(x, y, r, g, b, a=255):
        i = (y * W + x) * 4
        buf[i]     = max(0, min(255, int(r)))
        buf[i + 1] = max(0, min(255, int(g)))
        buf[i + 2] = max(0, min(255, int(b)))
        buf[i + 3] = max(0, min(255, int(a)))

    for ty in range(4):
        for tx in range(4):
            ox, oy = tx * 64, ty * 64
            for ly in range(64):
                for lx in range(64):
                    x, y = ox + lx, oy + ly
                    n = fbm(lx, ly, tx * 13 + ty * 37 + 7)
                    vein = abs(math.sin((lx * 0.24 + n * 4.5)) * math.cos((ly * 0.18 - n * 3.8)))

                    if (tx, ty) == (0, 0):  # Flayed deep crimson horror facial skin!
                        r = 88 + n * 105 - (1.0 - vein) * 28
                        g = 12 + n * 24 - (1.0 - vein) * 8
                        b = 11 + n * 20 - (1.0 - vein) * 7
                        set_px(x, y, r, g, b)
                    elif (tx, ty) == (1, 0):  # Deep blackened crimson eye-socket shadow skin
                        r = 26 + n * 34
                        g = 5 + n * 8
                        b = 5 + n * 8
                        set_px(x, y, r, g, b)
                    elif (tx, ty) == (2, 0):  # Bloodshot pale white sclera
                        dx = (lx - 32) / 32.0
                        dy = (ly - 32) / 32.0
                        rad = math.hypot(dx, dy)
                        cap = max(0.0, (rad - 0.55) * 2.2) * (1.0 - vein * 0.7)
                        r = 236 - n * 18 - cap * 35
                        g = 232 - n * 22 - cap * 155
                        b = 224 - n * 24 - cap * 158
                        set_px(x, y, r, g, b)
                    elif (tx, ty) == (3, 0):  # Pure pitch-black staring pupil / throat abyss
                        set_px(x, y, 3, 2, 3)
                    elif (tx, ty) == (0, 1):  # Weathered blood-stained exposed skeletal bone
                        stain = max(0.0, (0.36 - n) * 2.4)
                        r = 175 + n * 34 - stain * 70
                        g = 158 + n * 30 - stain * 115
                        b = 142 + n * 28 - stain * 110
                        set_px(x, y, r, g, b)
                    elif (tx, ty) == (1, 1):  # Emaciated corpse-ash & dried blood limb flesh
                        streak = smooth_noise(lx * 2.0, ly * 0.5, 6.0, 99)
                        r = 84 + n * 58 + (0.5 - streak) * 18
                        g = 58 + n * 44 - (0.5 - streak) * 12
                        b = 54 + n * 40 - (0.5 - streak) * 12
                        set_px(x, y, r, g, b)
                    elif (tx, ty) == (2, 1):  # Clotted dark crimson rotting ribcage core & sinew
                        r = 72 + n * 54
                        g = 10 + n * 12
                        b = 10 + n * 12
                        set_px(x, y, r, g, b)
                    elif (tx, ty) == (3, 1):  # Dark bloody razor claws
                        tip_blood = max(0.0, (ly - 28) / 36.0)
                        r = 46 + n * 24 + tip_blood * 70
                        g = 18 + n * 14 - tip_blood * 10
                        b = 18 + n * 14 - tip_blood * 10
                        set_px(x, y, r, g, b)
                    elif (tx, ty) == (0, 2):  # Stained ivory-bone sharp fangs
                        r = 215 - n * 32
                        g = 196 - n * 44
                        b = 166 - n * 52
                        set_px(x, y, r, g, b)
                    else:
                        set_px(x, y, 14, 6, 6)

    write_png_rgba(out_path, W, H, buf)

# ============================================================
# 2. GENERATE CRISP 1280x720 FIRST-PERSON VHS CAMCORDER OVERLAY PNG
# ============================================================
def generate_vhs_overlay_png(out_path):
    W, H = 640, 360  # Clean 16:9 sharp retro CRT/VHS native resolution (scales crisp onto any phone screen!)
    buf = bytearray(W * H * 4)

    def put_px(x, y, r, g, b, a):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 4
            # Alpha-over blend onto existing pixel
            sa = a / 255.0
            da = buf[i + 3] / 255.0
            oa = sa + da * (1.0 - sa)
            if oa > 1e-4:
                buf[i]     = int((r * sa + buf[i]     * da * (1.0 - sa)) / oa)
                buf[i + 1] = int((g * sa + buf[i + 1] * da * (1.0 - sa)) / oa)
                buf[i + 2] = int((b * sa + buf[i + 2] * da * (1.0 - sa)) / oa)
                buf[i + 3] = int(min(255, oa * 255.0))

    def fill_rect(x0, y0, x1, y1, r, g, b, a):
        for yy in range(max(0, y0), min(H, y1)):
            for xx in range(max(0, x0), min(W, x1)):
                put_px(xx, yy, r, g, b, a)

    # 1. Darkened horror vignette + CRT scanlines + low-light VHS mood tint
    for y in range(H):
        ny = (y / (H - 1.0)) * 2.0 - 1.0
        scan = 26 if (y % 3 == 0) else 0
        for x in range(W):
            nx = (x / (W - 1.0)) * 2.0 - 1.0
            rad = math.hypot(nx * 0.92, ny * 1.05)
            vig = max(0.0, min(1.0, (rad - 0.42) / 0.78))
            vig_a = int((vig * vig) * 198.0)
            base_a = min(235, 30 + scan + vig_a)
            i = (y * W + x) * 4
            buf[i] = 5; buf[i + 1] = 8; buf[i + 2] = 9; buf[i + 3] = base_a

    # 2. Subtle VHS tracking distortion bar & chromatic RGB glitch streaks
    fill_rect(0, 292, W, 300, 210, 224, 220, 26)
    fill_rect(0, 294, W, 296, 12, 16, 20, 44)
    fill_rect(64, 84, 310, 86, 255, 32, 48, 34)
    fill_rect(68, 84, 314, 86, 32, 240, 255, 34)
    fill_rect(260, 226, 590, 227, 242, 248, 246, 46)

    # 3. Camcorder corner viewfinder brackets
    pad, blen, th = 14, 22, 2
    col_b = (232, 240, 236, 175)
    fill_rect(pad, pad, pad + blen, pad + th, *col_b)
    fill_rect(pad, pad, pad + th, pad + blen, *col_b)
    fill_rect(W - pad - blen, pad, W - pad, pad + th, *col_b)
    fill_rect(W - pad - th, pad, W - pad, pad + blen, *col_b)
    fill_rect(pad, H - pad - th, pad + blen, H - pad, *col_b)
    fill_rect(pad, H - pad - blen, pad + th, H - pad, *col_b)
    fill_rect(W - pad - blen, H - pad - th, W - pad, H - pad, *col_b)
    fill_rect(W - pad - th, H - pad - blen, W - pad, H - pad, *col_b)

    # 4. Crisp 5x7 pixel bitmap font for VHS HUD stamps ("● REC", "SP  VHS", "DEC 21 1996")
    FONT = {
        'A': ["01110","10001","10001","11111","10001","10001","10001"],
        'C': ["01110","10001","10000","10000","10000","10001","01110"],
        'D': ["11110","10001","10001","10001","10001","10001","11110"],
        'E': ["11111","10000","10000","11110","10000","10000","11111"],
        'H': ["10001","10001","10001","11111","10001","10001","10001"],
        'L': ["10000","10000","10000","10000","10000","10000","11111"],
        'P': ["11110","10001","10001","11110","10000","10000","10000"],
        'R': ["11110","10001","10001","11110","10100","10010","10001"],
        'S': ["01111","10000","10000","01110","00001","00001","11110"],
        'V': ["10001","10001","10001","10001","10001","01010","00100"],
        'Y': ["10001","10001","01010","00100","00100","00100","00100"],
        '0': ["01110","10011","10101","10101","11001","10001","01110"],
        '1': ["00100","01100","00100","00100","00100","00100","01110"],
        '2': ["01110","10001","00001","00110","01000","10000","11111"],
        '4': ["00010","00110","01010","10010","11111","00010","00010"],
        '6': ["01110","10000","11110","10001","10001","10001","01110"],
        '9': ["01110","10001","10001","01111","00001","00010","01100"],
        ':': ["00000","00100","00100","00000","00100","00100","00000"],
        '>': ["10000","11000","11100","11110","11100","11000","10000"],
        ' ': ["00000","00000","00000","00000","00000","00000","00000"],
    }

    def draw_text(txt, x0, y0, scale, color):
        cx = x0
        for ch in txt:
            glyph = FONT.get(ch, FONT[' '])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == '1':
                        fill_rect(cx + gx * scale + 1, y0 + gy * scale + 1,
                                  cx + (gx + 1) * scale + 1, y0 + (gy + 1) * scale + 1, 0, 0, 0, 150)
                        fill_rect(cx + gx * scale, y0 + gy * scale,
                                  cx + (gx + 1) * scale, y0 + (gy + 1) * scale, *color)
            cx += 6 * scale

    # Red REC dot + "REC"
    fill_rect(pad + 10, pad + 11, pad + 20, pad + 21, 232, 26, 26, 235)
    draw_text("REC", pad + 26, pad + 10, 2, (236, 240, 238, 220))
    draw_text("SP  VHS", W - pad - 92, pad + 10, 2, (230, 236, 234, 200))
    draw_text("DEC 21 1996", pad + 10, H - pad - 18, 2, (220, 228, 226, 175))

    write_png_rgba(out_path, W, H, buf)

# ============================================================
# 3. GENERATE RED CURSED "I SEE YOU" BOOK ICON (16x16)
# ============================================================
def generate_iseeyou_book_icon(out_path):
    W, H = 16, 16
    buf = bytearray(W * H * 4)
    def px(x, y, r, g, b, a=255):
        i = (y * W + x) * 4
        buf[i] = r; buf[i + 1] = g; buf[i + 2] = b; buf[i + 3] = a
    # Dark worn leather book cover with dried blood splatter & glowing crimson rune mark
    for y in range(2, 15):
        for x in range(3, 14):
            border = (x == 3 or x == 13 or y == 2 or y == 14)
            spine = (x == 4)
            pages = (y == 13 and x >= 5 and x <= 12)
            if border:
                px(x, y, 22, 8, 8)
            elif pages:
                px(x, y, 180, 162, 140)
            elif spine:
                px(x, y, 42, 10, 10)
            else:
                px(x, y, 66, 14, 14)
    # Blood-red eye / splatter motif in center of book cover
    for (bx, by) in [(7, 6), (8, 6), (9, 6), (6, 7), (10, 7), (7, 8), (8, 8), (9, 8)]:
        px(bx, by, 185, 16, 16)
    px(8, 7, 10, 2, 2)
    px(7, 7, 220, 210, 200)
    px(9, 7, 220, 210, 200)
    px(11, 10, 140, 10, 10)
    px(11, 11, 110, 8, 8)
    write_png_rgba(out_path, W, H, buf)

# ============================================================
# 4. BUILD BEDROCK 1.12.0 SKELETAL 3D GEOMETRY (RenderDragon 100% Native!)
# Matches our 5.39m (~86 Bedrock px) 22-bone Blender rig + pure-3D sculpted crimson face!
# ============================================================
def cube(cx, cy, cz, sx, sy, sz, tile, rot=None, front_tile=None):
    c = {
        "origin": [round(cx - sx * 0.5, 3), round(cy - sy * 0.5, 3), round(cz - sz * 0.5, 3)],
        "size":   [round(sx, 3), round(sy, 3), round(sz, 3)],
        "uv":     per_face_uv(tile, front_tile=front_tile),
    }
    if rot is not None:
        c["pivot"] = [round(cx, 3), round(cy, 3), round(cz, 3)]
        c["rotation"] = [round(r, 2) for r in rot]
    return c

def build_stalker_geo():
    # Blender (x, y, z) meters -> Bedrock pixels: gx = x*16, gy = z*16, gz = y*16 (-Z forward, +Y up)
    S = 16.0
    def pt(bx, by, bz):
        return [round(bx * S, 3), round(bz * S, 3), round(by * S, 3)]

    bones = []

    # ROOT & PELVIS
    bones.append({"name": "root", "pivot": [0, 0, 0]})

    # PELVIS (slightly taller upward to overlap spine_01 cleanly during bends!)
    pelvis_cubes = [
        cube(0.0, 2.82 * S, 0.04 * S, 6.2, 5.2, 3.2, "body_flesh"),
        cube(-3.5, 2.86 * S, -0.02 * S, 2.6, 3.8, 2.8, "body_flesh", rot=[0, 0, -14]),
        cube( 3.5, 2.86 * S, -0.02 * S, 2.6, 3.8, 2.8, "body_flesh", rot=[0, 0,  14]),
        cube(-3.0, 2.82 * S, -1.15, 2.4, 1.1, 0.9, "exposed_bone", rot=[0, 12, -16]),
        cube( 3.0, 2.82 * S, -1.15, 2.4, 1.1, 0.9, "exposed_bone", rot=[0, -12, 16]),
    ]
    bones.append({"name": "pelvis", "parent": "root", "pivot": pt(0, 0.04, 2.74), "cubes": pelvis_cubes})

    # SPINE_01 (emaciated waist + protruding spine spikes)
    s1_cubes = [
        cube(0.0, 3.24 * S, 0.07 * S, 2.8, 6.8, 2.6, "body_flesh"),
        cube(0.0, 3.22 * S, 0.04 * S, 3.6, 6.4, 2.8, "rotting_core"),
        cube(-1.8, 3.25 * S, -1.1, 0.9, 6.6, 0.9, "body_flesh"),
        cube( 1.8, 3.25 * S, -1.1, 0.9, 6.6, 0.9, "body_flesh"),
    ]
    for z_m in (2.98, 3.16, 3.34):
        s1_cubes.append(cube(0.0, z_m * S, 2.45, 0.75, 0.85, 1.8, "exposed_bone", rot=[-18, 0, 0]))
    bones.append({"name": "spine_01", "parent": "pelvis", "pivot": pt(0, 0.06, 3.04), "cubes": s1_cubes})

    # SPINE_02 (lower ribcage + spine spikes)
    s2_cubes = [
        cube(0.0, 3.63 * S, 0.12 * S, 3.0, 6.4, 2.8, "body_flesh"),
        cube(0.0, 3.64 * S, 0.05 * S, 5.2, 6.2, 3.6, "rotting_core"),
    ]
    for z_m in (3.52, 3.70):
        s2_cubes.append(cube(0.0, z_m * S, 3.2, 0.80, 0.90, 2.0, "exposed_bone", rot=[-16, 0, 0]))
    # Lower floating exposed ribs
    for rib_z, wx in ((3.50, 3.9), (3.66, 4.7), (3.78, 5.3)):
        for side in (-1, 1):
            s2_cubes.append(cube(side * wx * 0.55, rib_z * S, 1.9, wx * 0.95, 0.65, 0.75, "exposed_bone", rot=[0, -side * 18, 0]))
            s2_cubes.append(cube(side * wx, rib_z * S - 0.5, 0.1, 0.80, 0.70, 3.6, "exposed_bone", rot=[8, 0, 0]))
            s2_cubes.append(cube(side * wx * 0.62, rib_z * S - 1.1, -1.9, wx * 0.68, 0.65, 0.75, "exposed_bone", rot=[0, side * 22, 0]))
    bones.append({"name": "spine_02", "parent": "spine_01", "pivot": pt(0, 0.09, 3.44), "cubes": s2_cubes})

    # CHEST (exposed skeletal 3D ribcage around dark rotting core + sternum + clavicles + hunched upper spine!)
    ch_cubes = [
        cube(0.0, 4.18 * S, 0.17 * S, 3.4, 12.2, 3.0, "body_flesh"),
        cube(0.0, 4.16 * S, 0.01 * S, 7.6, 11.4, 5.0, "rotting_core"),
        # Sternum
        cube(0.0, 4.16 * S, -3.55, 1.45, 10.6, 0.85, "exposed_bone", rot=[6, 0, 0]),
    ]
    for z_m in (3.88, 4.06, 4.24, 4.42):
        ch_cubes.append(cube(0.0, z_m * S, 4.1, 0.85, 0.95, 2.2, "exposed_bone", rot=[-14, 0, 0]))
    # 5 pairs of exposed wrap-around skeletal ribs!
    for idx, (rib_z, wx, zf) in enumerate(((3.92, 5.8, -3.5), (4.06, 6.3, -3.8), (4.20, 6.5, -4.0), (4.33, 6.1, -3.8), (4.46, 5.2, -3.1))):
        for side in (-1, 1):
            broken = (idx == 0 and side == 1)
            ch_cubes.append(cube(side * wx * 0.52, rib_z * S + 0.3, 2.2, wx * 1.0, 0.75, 0.85, "exposed_bone", rot=[0, -side * 16, 0]))
            ch_cubes.append(cube(side * wx, rib_z * S - 0.2, -0.5, 0.85, 0.78, 5.4, "exposed_bone", rot=[10, 0, 0]))
            if not broken:
                ch_cubes.append(cube(side * wx * 0.52, rib_z * S - 0.9, zf, wx * 0.95, 0.72, 0.82, "exposed_bone", rot=[0, side * 16, 0]))
            else:
                ch_cubes.append(cube(side * wx * 0.72, rib_z * S - 1.0, zf + 0.4, wx * 0.48, 0.68, 0.75, "exposed_bone", rot=[0, side * 26, -14]))
    # Clavicles & knobby skeletal shoulders
    for side in (-1, 1):
        ch_cubes.append(cube(side * 4.2, 4.50 * S, -1.6, 7.6, 1.05, 1.15, "exposed_bone", rot=[0, side * 14, -side * 7]))
        ch_cubes.append(cube(side * 7.8, 4.40 * S, 0.0, 3.2, 3.3, 3.1, "body_flesh"))
        ch_cubes.append(cube(side * 3.8, 4.26 * S, 3.4, 2.6, 4.8, 1.0, "body_flesh", rot=[0, -side * 14, 0]))
    bones.append({"name": "chest", "parent": "spine_02", "pivot": pt(0, 0.15, 3.82), "cubes": ch_cubes})

    # NECK (gaunt forward-craned neck with taut tendons)
    neck_cubes = [
        cube(0.0, 4.74 * S, -0.02 * S, 2.4, 5.8, 2.5, "body_flesh", rot=[22, 0, 0]),
        cube(-1.15, 4.72 * S, -1.1, 0.65, 5.4, 0.70, "body_flesh", rot=[18, 0, 5]),
        cube( 1.15, 4.72 * S, -1.1, 0.65, 5.4, 0.70, "body_flesh", rot=[18, 0, -5]),
    ]
    bones.append({"name": "neck", "parent": "chest", "pivot": pt(0, 0.05, 4.58), "cubes": neck_cubes})

    # ============================================================
    # HEAD: TRUE MULTI-CUBE 3D SCULPTED CRIMSON HORROR FACE! (NO EGG, NO PASTED STICKER!)
    # Angular forehead, deep blackened orbital sockets, bulging 3D bloodshot eyeballs,
    # HUGE pitch-black pupils, sculpted brow ridges, sharp cheekbones, hooked 3D nose,
    # upturned smiling crimson upper lip, hollow black mouth chasm, sharp upper 3D fangs!
    # ============================================================
    head_cubes = [
        # Main angular crimson cranium + broader brow crown (NOT egg-shaped!)
        cube(0.0, 82.8, -2.6, 6.2, 5.6, 6.2, "crimson_face"),
        cube(0.0, 84.8, -2.5, 5.8, 2.6, 5.6, "crimson_face"),
        # Back occipital skull tapering into neck
        cube(0.0, 81.2, -0.4, 5.0, 4.2, 2.4, "crimson_face"),
        # Heavy furrowed overhanging crimson brow ridges!
        cube(-1.45, 83.4, -5.75, 2.5, 1.0, 1.2, "crimson_face", rot=[0, 8, -10]),
        cube( 1.45, 83.4, -5.75, 2.5, 1.0, 1.2, "crimson_face", rot=[0, -8, 10]),
        # Sharp protruding sculpted cheekbones!
        cube(-2.75, 80.7, -5.15, 1.8, 1.6, 2.2, "crimson_face", rot=[0, 18, 12]),
        cube( 2.75, 80.7, -5.15, 1.8, 1.6, 2.2, "crimson_face", rot=[0, -18, -12]),
        # Sunken darkened cheek hollows beneath cheekbones
        cube(-2.20, 79.6, -4.40, 1.4, 1.5, 1.8, "socket_dark"),
        cube( 2.20, 79.6, -4.40, 1.4, 1.5, 1.8, "socket_dark"),
        # Deep darkened blackened eye-socket rings around both eyes!
        cube(-1.40, 82.1, -5.45, 2.4, 2.2, 1.0, "socket_dark"),
        cube( 1.40, 82.1, -5.45, 2.4, 2.2, 1.0, "socket_dark"),
        # REAL 3D BULGING BLOODSHOT WHITE EYEBALLS!
        cube(-1.38, 82.1, -5.85, 1.65, 1.55, 1.05, "eyeball_sclera"),
        cube( 1.38, 82.1, -5.85, 1.65, 1.55, 1.05, "eyeball_sclera"),
        # ENORMOUS PITCH-BLACK STARING 3D PUPILS (slightly asymmetric for eerie dread!)
        cube(-1.32, 82.06, -6.32, 1.02, 1.02, 0.45, "void_black"),
        cube( 1.35, 82.10, -6.32, 0.94, 0.94, 0.45, "void_black"),
        # Thin taut sculpted 3D upper & lower eyelids framing the staring eyes!
        cube(-1.38, 82.92, -6.00, 1.90, 0.34, 0.85, "crimson_face", rot=[8, 0, -6]),
        cube( 1.38, 82.92, -6.00, 1.90, 0.34, 0.85, "crimson_face", rot=[8, 0,  6]),
        cube(-1.38, 81.28, -5.98, 1.85, 0.30, 0.80, "crimson_face", rot=[-6, 0,  5]),
        cube( 1.38, 81.28, -5.98, 1.85, 0.30, 0.80, "crimson_face", rot=[-6, 0, -5]),
        # Prominent gaunt hooked 3D nose bridge + nose tip + dark nostrils!
        cube(0.0, 81.4, -6.05, 1.05, 2.2, 1.45, "crimson_face", rot=[-14, 0, 0]),
        cube(0.0, 80.1, -6.35, 1.25, 1.1, 1.25, "crimson_face", rot=[12, 0, 0]),
        cube(-0.42, 79.85, -5.95, 0.42, 0.38, 0.50, "void_black"),
        cube( 0.42, 79.85, -5.95, 0.42, 0.38, 0.50, "void_black"),
        # Upturned smiling crimson 3D upper lip arch!
        cube( 0.00, 78.95, -5.85, 2.4, 0.55, 1.15, "crimson_face"),
        cube(-1.55, 79.22, -5.55, 1.5, 0.52, 1.05, "crimson_face", rot=[0, 16, -18]),
        cube( 1.55, 79.22, -5.55, 1.5, 0.52, 1.05, "crimson_face", rot=[0, -16, 18]),
        # Deep pitch-black hollow throat chasm behind upper teeth!
        cube(0.0, 77.6, -3.55, 4.1, 4.6, 3.2, "void_black"),
    ]
    # Sharp stained 3D upper fangs!
    for fx, fz, flen in ((-1.85, -5.2, 0.72), (-1.28, -5.55, 0.96), (-0.72, -5.75, 0.70),
                         (-0.22, -5.82, 0.88), (0.28, -5.82, 0.68), (0.78, -5.74, 0.94),
                         (1.32, -5.52, 0.74), (1.85, -5.2, 0.82)):
        head_cubes.append(cube(fx, 78.62 - flen * 0.5, fz, 0.24, flen, 0.24, "stained_teeth"))
    bones.append({"name": "head", "parent": "neck", "pivot": pt(0, -0.10, 4.92), "cubes": head_cubes})

    # ARTICULATED ELONGATED 3D U-SHAPED LOWER JAW (SEPARATE BONE!)
    jaw_cubes = [
        # Seamless left & right descending crimson jaw sides curving down into gaunt pointed chin!
        cube(-2.05, 78.2, -4.45, 0.92, 3.2, 1.35, "crimson_face", rot=[12, 8, -10]),
        cube( 2.05, 78.2, -4.45, 0.92, 3.2, 1.35, "crimson_face", rot=[12, -8, 10]),
        cube(-1.52, 76.1, -5.20, 0.96, 2.6, 1.35, "crimson_face", rot=[18, 14, -22]),
        cube( 1.52, 76.1, -5.20, 0.96, 2.6, 1.35, "crimson_face", rot=[18, -14, 22]),
        cube( 0.00, 74.9, -5.75, 2.55, 1.25, 1.45, "crimson_face"),
        # Stretched bloody crimson cheek sinew strands inside corners of gaping grin!
        cube(-1.90, 77.8, -4.90, 0.34, 3.4, 0.38, "rotting_core", rot=[8, 0, -6]),
        cube( 1.90, 77.8, -4.90, 0.34, 3.4, 0.38, "rotting_core", rot=[8, 0,  6]),
        # Pitch-black inner mouth floor
        cube( 0.00, 75.8, -4.35, 3.1, 1.8, 2.2, "void_black"),
    ]
    # Sharp lower inner 3D fangs!
    for fx, fy, fz, flen in ((-1.35, 75.85, -5.10, 0.72), (-0.82, 75.55, -5.45, 0.88),
                             (-0.28, 75.45, -5.62, 0.68), (0.28, 75.45, -5.62, 0.86),
                             (0.82, 75.55, -5.45, 0.70), (1.35, 75.85, -5.10, 0.80)):
        jaw_cubes.append(cube(fx, fy + flen * 0.5, fz, 0.22, flen, 0.22, "stained_teeth"))
    bones.append({"name": "jaw", "parent": "head", "pivot": pt(0, -0.22, 5.00), "cubes": jaw_cubes})

    # ============================================================
    # LONG BONY ARMS & 5-FINGERED BLOODY CLAWED HANDS (L = -X, R = +X matching Blender!)
    # ============================================================
    for side, pref in ((-1, "L"), (1, "R")):
        sh_x, sh_y, sh_z = side * 0.49, 4.40, 0.00
        el_x, el_y, el_z = side * 0.60, 3.24, 0.07
        wr_x, wr_y, wr_z = side * 0.62, 1.98, -0.15
        hd_x, hd_y, hd_z = side * 0.63, 1.75, -0.21

        # Upper arm (extended slightly through shoulder & elbow pivots so joints never gap!)
        ua_cubes = [
            cube((sh_x + el_x) * 0.5 * S, (sh_y + el_y) * 0.5 * S, (sh_z + el_z) * 0.5 * S,
                 1.8, 20.6, 1.9, "body_flesh", rot=[-3.5, 0, -side * 5.2]),
            cube(el_x * S, el_y * S, el_z * S, 2.5, 2.8, 2.6, "body_flesh"),
        ]
        bones.append({"name": f"{pref}_upper_arm", "parent": "chest",
                      "pivot": [round(sh_x * S, 3), round(sh_y * S, 3), round(sh_z * S, 3)], "cubes": ua_cubes})

        # Forearm (extended slightly into elbow & wrist pivots so joints stay fused!)
        fa_cubes = [
            cube((el_x + wr_x) * 0.5 * S, (el_y + wr_y) * 0.5 * S, (el_z + wr_z) * 0.5 * S,
                 1.6, 22.0, 1.7, "body_flesh", rot=[9.5, 0, -side * 1.0]),
            cube(wr_x * S, wr_y * S, wr_z * S, 2.1, 2.2, 1.8, "body_flesh"),
        ]
        bones.append({"name": f"{pref}_forearm", "parent": f"{pref}_upper_arm",
                      "pivot": [round(el_x * S, 3), round(el_y * S, 3), round(el_z * S, 3)], "cubes": fa_cubes})

        # Palm / hand
        hand_cubes = [
            cube((wr_x + hd_x) * 0.5 * S, (wr_y + hd_y) * 0.5 * S, (wr_z + hd_z) * 0.5 * S,
                 2.4, 4.0, 1.2, "body_flesh", rot=[14.0, 0, 0]),
        ]
        bones.append({"name": f"{pref}_hand", "parent": f"{pref}_forearm",
                      "pivot": [round(wr_x * S, 3), round(wr_y * S, 3), round(wr_z * S, 3)], "cubes": hand_cubes})

        # 5 long bony fingers with razor bloody claws!
        fing_cubes = []
        for idx, (fx_o, fz_o, fl1, fl2, rot_z) in enumerate((
            (-side * 1.25, -0.4, 3.4, 2.1, side * 26),
            (-side * 0.85, -0.6, 4.8, 2.6, side * 8),
            ( 0.00,        -0.7, 5.4, 2.9, 0),
            ( side * 0.72, -0.6, 4.9, 2.6, -side * 8),
            ( side * 1.32, -0.4, 4.1, 2.2, -side * 16),
        )):
            base_x = hd_x * S + fx_o
            base_y = hd_y * S - 0.5
            base_z = hd_z * S + fz_o
            fing_cubes.append(cube(base_x, base_y - fl1 * 0.5, base_z - 0.55, 0.48, fl1, 0.48, "body_flesh", rot=[16, 0, rot_z]))
            fing_cubes.append(cube(base_x, base_y - fl1 - fl2 * 0.45, base_z - 1.35, 0.34, fl2, 0.34, "bloody_claws", rot=[28, 0, rot_z]))
        bones.append({"name": f"{pref}_fingers", "parent": f"{pref}_hand",
                      "pivot": [round(hd_x * S, 3), round(hd_y * S, 3), round(hd_z * S, 3)], "cubes": fing_cubes})

    # ============================================================
    # LONG EMACIATED LEGS & TALONED FEET
    # ============================================================
    for side, pref in ((-1, "L"), (1, "R")):
        hp_x, hp_y, hp_z = side * 0.24, 2.75, 0.01
        kn_x, kn_y, kn_z = side * 0.27, 1.46, -0.11
        an_x, an_y, an_z = side * 0.25, 0.18, 0.06

        th_cubes = [
            cube((hp_x + kn_x) * 0.5 * S, (hp_y + kn_y) * 0.5 * S, (hp_z + kn_z) * 0.5 * S,
                 2.2, 21.0, 2.5, "body_flesh", rot=[5.0, 0, -side * 1.4]),
            cube(kn_x * S, kn_y * S, kn_z * S, 2.6, 2.8, 2.9, "body_flesh"),
        ]
        bones.append({"name": f"{pref}_thigh", "parent": "pelvis",
                      "pivot": [round(hp_x * S, 3), round(hp_y * S, 3), round(hp_z * S, 3)], "cubes": th_cubes})

        sh_cubes = [
            cube((kn_x + an_x) * 0.5 * S, (kn_y + an_y) * 0.5 * S, (kn_z + an_z) * 0.5 * S,
                 1.7, 20.8, 2.0, "body_flesh", rot=[-7.5, 0, side * 1.0]),
            cube(an_x * S, an_y * S, an_z * S, 2.0, 2.0, 2.2, "body_flesh"),
        ]
        bones.append({"name": f"{pref}_shin", "parent": f"{pref}_thigh",
                      "pivot": [round(kn_x * S, 3), round(kn_y * S, 3), round(kn_z * S, 3)], "cubes": sh_cubes})

        ft_cubes = [
            cube(an_x * S, 1.15, an_z * S - 1.4, 2.4, 1.7, 5.8, "body_flesh"),
            cube(an_x * S - 0.9, 0.75, an_z * S - 5.2, 0.52, 0.75, 2.6, "bloody_claws", rot=[12, 8, 0]),
            cube(an_x * S,       0.75, an_z * S - 5.4, 0.56, 0.75, 2.8, "bloody_claws", rot=[12, 0, 0]),
            cube(an_x * S + 0.9, 0.75, an_z * S - 5.2, 0.52, 0.75, 2.6, "bloody_claws", rot=[12, -8, 0]),
        ]
        bones.append({"name": f"{pref}_foot", "parent": f"{pref}_shin",
                      "pivot": [round(an_x * S, 3), round(an_y * S, 3), round(an_z * S, 3)], "cubes": ft_cubes})

    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.hollow_stalker",
                    "texture_width": 256,
                    "texture_height": 256,
                    "visible_bounds_width": 6,
                    "visible_bounds_height": 7,
                    "visible_bounds_offset": [0, 3.0, 0],
                },
                "bones": bones,
            }
        ],
    }

def build_chest_hand_geo():
    # Standalone rising bony forearm + splayed bloody clawed fingers bursting out of chests!
    bones = [
        {
            "name": "arm_root",
            "pivot": [0, 0, 0],
            "cubes": [
                cube(0, 7.5, 0, 2.0, 15.0, 2.0, "body_flesh"),
                cube(0, 15.0, 0, 2.4, 2.0, 2.0, "body_flesh"),
            ],
        },
        {
            "name": "hand",
            "parent": "arm_root",
            "pivot": [0, 15.0, 0],
            "cubes": [
                cube(0, 17.5, 0, 3.2, 4.2, 1.4, "body_flesh"),
            ],
        },
        {
            "name": "fingers",
            "parent": "hand",
            "pivot": [0, 19.4, 0],
            "cubes": [
                cube(-1.5, 21.8, -0.3, 0.55, 4.2, 0.55, "body_flesh", rot=[-10, 0, -24]),
                cube(-1.8, 24.4, -0.8, 0.38, 2.4, 0.38, "bloody_claws", rot=[-24, 0, -24]),
                cube(-0.8, 22.6, -0.3, 0.55, 5.2, 0.55, "body_flesh", rot=[-10, 0, -8]),
                cube(-0.9, 25.8, -0.9, 0.38, 2.8, 0.38, "bloody_claws", rot=[-28, 0, -8]),
                cube( 0.0, 23.0, -0.3, 0.58, 5.8, 0.58, "body_flesh", rot=[-10, 0, 0]),
                cube( 0.0, 26.5, -1.0, 0.40, 3.0, 0.40, "bloody_claws", rot=[-28, 0, 0]),
                cube( 0.8, 22.6, -0.3, 0.55, 5.2, 0.55, "body_flesh", rot=[-10, 0, 8]),
                cube( 0.9, 25.8, -0.9, 0.38, 2.8, 0.38, "bloody_claws", rot=[-28, 0, 8]),
                cube( 1.5, 22.0, -0.3, 0.50, 4.5, 0.50, "body_flesh", rot=[-10, 0, 18]),
                cube( 1.7, 24.8, -0.8, 0.35, 2.4, 0.35, "bloody_claws", rot=[-26, 0, 18]),
            ],
        },
    ]
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.chest_hand",
                    "texture_width": 256,
                    "texture_height": 256,
                    "visible_bounds_width": 3,
                    "visible_bounds_height": 3,
                    "visible_bounds_offset": [0, 1.2, 0],
                },
                "bones": bones,
            }
        ],
    }

def build_blood_decal_geo():
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.blood_decal",
                    "texture_width": 16,
                    "texture_height": 16,
                    "visible_bounds_width": 2,
                    "visible_bounds_height": 1,
                    "visible_bounds_offset": [0, 0.25, 0],
                },
                "bones": [
                    {
                        "name": "decal",
                        "pivot": [0, 0, 0],
                        "cubes": [
                            {
                                "origin": [-8, 0.15, -8],
                                "size": [16, 0.2, 16],
                                "uv": {
                                    "up": {"uv": [0, 0], "uv_size": [16, 16]},
                                    "down": {"uv": [0, 0], "uv_size": [16, 16]},
                                    "north": {"uv": [0, 0], "uv_size": [1, 1]},
                                    "south": {"uv": [0, 0], "uv_size": [1, 1]},
                                    "east": {"uv": [0, 0], "uv_size": [1, 1]},
                                    "west": {"uv": [0, 0], "uv_size": [1, 1]},
                                },
                            }
                        ],
                    }
                ],
            }
        ],
    }

# ============================================================
# 5. EXPORT ALL 26 BLENDER ANIMATIONS INTO EXACT BEDROCK ANIMATION JSON!
# Exact verified Blockbench/Bedrock coordinate mapping:
#   Bedrock rotation = [rx_deg, -rz_deg, ry_deg]
#   Bedrock position = [loc_x * 16, loc_z * 16, loc_y * 16]
# ============================================================
def build_all_26_bedrock_animations():
    clips = {}

    def sample_clip(name, duration_sec, num_keys, loop, pose_fn):
        bones_out = {}
        for k in range(num_keys + 1):
            t_norm = k / float(num_keys)
            t_sec = round(t_norm * duration_sec, 3)
            ts = f"{t_sec:.3f}"
            frame_bones = {}

            def sb(bone_name, rx=0.0, ry=0.0, rz=0.0, loc=None):
                entry = {"rot": [round(rx, 2), round(-rz, 2), round(ry, 2)]}
                if loc is not None:
                    entry["pos"] = [round(loc[0] * 16.0, 2), round(loc[2] * 16.0, 2), round(loc[1] * 16.0, 2)]
                frame_bones[bone_name] = entry

            pose_fn(t_norm if not loop or k < num_keys else 0.0, sb)
            for bn, val in frame_bones.items():
                bdict = bones_out.setdefault(bn, {})
                bdict.setdefault("rotation", {})[ts] = val["rot"]
                if "pos" in val:
                    bdict.setdefault("position", {})[ts] = val["pos"]

        clips[f"animation.hollow_stalker.{name}"] = {
            "loop": loop if loop else "hold_on_last_frame",
            "animation_length": round(duration_sec, 3),
            "bones": bones_out,
        }

    # 1. idle
    def p_idle(t, sb):
        s = math.sin(t * 2 * math.pi); s2 = math.sin(t * 4 * math.pi)
        tw = math.exp(-((t - 0.76) / 0.04) ** 2) * 18.0
        sb("pelvis", 3 + s * 1.5, 0, 0, (0, 0, -0.05 + s * 0.02))
        sb("spine_01", 8 + s * 2.5); sb("spine_02", 10 + s * 2.0)
        sb("chest", 8 - s * 2.5, s * 2.0)
        sb("neck", -10 + s * 2.0, -4 + tw * 0.5)
        sb("head", -10, -6 + tw, s * 4.0)
        sb("jaw", 8 + abs(s2) * 5 + tw * 0.35)
        sb("L_upper_arm", -14 + s * 3, 6); sb("L_forearm", -18 - s * 3); sb("L_fingers", -15 + s2 * 8)
        sb("R_upper_arm", -16 - s * 3, -7); sb("R_forearm", -22 + s * 3); sb("R_fingers", -18 - s2 * 10)
        sb("L_thigh", -6); sb("L_shin", 10); sb("R_thigh", -5); sb("R_shin", 9)
    sample_clip("idle", 3.0, 12, True, p_idle)

    # 2. stalk_walk (improved eerie fluid lanky walk!)
    def p_stalk_walk(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a); s2 = math.sin(a * 2)
        bob = (1.0 - abs(c)) * 0.16 - 0.18
        tw = math.exp(-((t - 0.62) / 0.045) ** 2) * 11.0
        sb("pelvis", 8 + s2 * 2.5, s * 5.5, s * 9, (s * 0.08, 0, bob))
        sb("spine_01", 12 + s2 * 1.5, -s * 3.5, -s * 6)
        sb("spine_02", 13, -s * 4.5, -s * 5)
        sb("chest", 11, -s * 4, -s * 10)
        sb("neck", -17 - s2 * 2, s * 3)
        sb("head", -15, -6 + s * 4.5 + tw, s * 7.5)
        sb("jaw", 14 + abs(s) * 8 + tw * 0.3)
        sb("L_thigh", -32 * s - 9, 3); sb("L_shin", max(0, 48 * c) + 12 + max(0, 10 * s)); sb("L_foot", -max(0, 22 * c) + max(0, -16 * s))
        sb("R_thigh",  32 * s - 9, -3); sb("R_shin", max(0, -48 * c) + 12 + max(0, -10 * s)); sb("R_foot", -max(0, -22 * c) + max(0, 16 * s))
        sb("L_upper_arm", 26 * s - 22, 9 + c * 3); sb("L_forearm", -24 - max(0, -18 * s)); sb("L_hand", 10 * c); sb("L_fingers", -22 - 14 * max(0, -s))
        sb("R_upper_arm", -26 * s - 22, -9 - c * 3); sb("R_forearm", -24 - max(0, 18 * s)); sb("R_hand", -10 * c); sb("R_fingers", -22 - 14 * max(0, s))
    sample_clip("stalk_walk", 1.8, 12, True, p_stalk_walk)

    # 3. chase_run
    def p_chase_run(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 14, s * 6, s * 12, (0, 0, -0.26 + abs(s) * 0.28))
        sb("spine_01", 16); sb("spine_02", 15); sb("chest", 12, 0, -s * 16)
        sb("neck", -24); sb("head", -24, s * 8); sb("jaw", 34 + abs(s) * 12)
        sb("L_thigh", -48 * s - 14); sb("L_shin", max(0, 65 * c) + 18)
        sb("R_thigh",  48 * s - 14); sb("R_shin", max(0, -65 * c) + 18)
        sb("L_upper_arm", -68 + 38 * s, 18); sb("L_forearm", -42 + 18 * c); sb("L_fingers", -35)
        sb("R_upper_arm", -68 - 38 * s, -18); sb("R_forearm", -42 - 18 * c); sb("R_fingers", -35)
    sample_clip("chase_run", 0.85, 8, True, p_chase_run)

    # 4 & 5. peek_left / peek_right
    for pname, ds in (("peek_left", -1), ("peek_right", 1)):
        def make_pk(sign):
            def p_pk(t, sb):
                s = math.sin(t * 2 * math.pi)
                tw = math.exp(-((t - 0.65) / 0.05) ** 2) * 10 * sign
                sb("pelvis", 8, sign * 8, 0, (sign * 0.18, 0, -0.35))
                sb("spine_01", 10, sign * 16); sb("spine_02", 10, sign * 18 + s * 2)
                sb("chest", 6, sign * 14, -sign * 12)
                sb("neck", -10, sign * 14); sb("head", -10, sign * 18 + tw, sign * 12); sb("jaw", 10 + abs(s) * 6)
                sb("L_thigh", -26); sb("L_shin", 44); sb("R_thigh", -26); sb("R_shin", 44)
                if sign < 0:
                    sb("L_upper_arm", -65, 26); sb("L_forearm", -48); sb("L_fingers", -45)
                    sb("R_upper_arm", -25, -10); sb("R_forearm", -22)
                else:
                    sb("R_upper_arm", -65, -26); sb("R_forearm", -48); sb("R_fingers", -45)
                    sb("L_upper_arm", -25, 10); sb("L_forearm", -22)
            return p_pk
        sample_clip(pname, 2.0, 10, True, make_pk(ds))

    # 6. retreat_vanish
    def p_vanish(t, sb):
        e = t * t * (3 - 2 * t); snap = min(1.0, t * 2.5)
        sb("pelvis", -12 * e, 0, 24 * e, (0, 1.35 * e, -1.2 * (e ** 1.4)))
        sb("spine_01", 20 * e); sb("spine_02", 22 * e); sb("chest", 18 * e)
        sb("neck", -15 * snap, -22 * snap); sb("head", -18 * snap, -18 * snap); sb("jaw", 32 * snap)
        sb("L_thigh", -45 * e); sb("L_shin", 85 * e); sb("R_thigh", -52 * e); sb("R_shin", 90 * e)
        sb("L_upper_arm", -35 * snap, -12 * e); sb("L_forearm", -60 * e)
        sb("R_upper_arm", -35 * snap, 12 * e); sb("R_forearm", -60 * e)
    sample_clip("retreat_vanish", 1.2, 8, False, p_vanish)

    # 7. wave_far
    def p_wave(t, sb):
        w = math.sin(t * 4 * math.pi); s = math.sin(t * 2 * math.pi)
        sb("pelvis", 2, 0, 0, (0, 0, -0.02))
        sb("spine_01", 4, -4); sb("spine_02", 5, -5); sb("chest", 3, -5)
        sb("neck", -4, -12); sb("head", -4, -22 + s * 3); sb("jaw", 16 + abs(s) * 6)
        sb("R_upper_arm", -24, -102 + w * 10); sb("R_forearm", -22, -58 + w * 28); sb("R_hand", 0, w * 20); sb("R_fingers", 12)
        sb("L_upper_arm", -10, 7); sb("L_forearm", -14)
    sample_clip("wave_far", 2.4, 12, True, p_wave)

    # 8. door_bang
    def p_door_bang(t, sb):
        def bc(ph):
            p = ph % 1.0
            if p < 0.55: return -math.sin((p / 0.55) * math.pi * 0.5)
            elif p < 0.72: u = (p - 0.55) / 0.17; return -1.0 + 2.2 * u * u
            else: return 1.2 * (1.0 - (p - 0.72) / 0.28)
        rh = bc(t); lh = bc(t + 0.5); imp = max(0, rh) + max(0, lh)
        sb("pelvis", 12 + imp * 6, 0, 0, (0, 0, -0.45))
        sb("spine_01", 14 + imp * 5); sb("spine_02", 16 + imp * 5); sb("chest", 14 + imp * 6, 0, (lh - rh) * 16)
        sb("neck", -18 + imp * 8); sb("head", -14 + imp * 10); sb("jaw", 14 + imp * 22)
        sb("L_thigh", -34); sb("L_shin", 56); sb("R_thigh", -34); sb("R_shin", 56)
        sb("R_upper_arm", -72 - rh * 34, -16); sb("R_forearm", -52 + rh * 28); sb("R_fingers", -55)
        sb("L_upper_arm", -72 - lh * 34, 16); sb("L_forearm", -52 + lh * 28); sb("L_fingers", -55)
    sample_clip("door_bang", 1.6, 12, True, p_door_bang)

    # 9. trapdoor_open
    def p_trap(t, sb):
        if t < 0.45: reach, yank = t / 0.45, 0.0
        elif t < 0.80: u = (t - 0.45) / 0.35; reach, yank = 1 - u, u
        else: u = (t - 0.80) / 0.20; reach, yank = 0.0, 1 - u
        sb("pelvis", 18 + reach * 16, 0, 0, (0, 0, -0.65 * reach - 0.20 * yank))
        sb("spine_01", 18 + reach * 16 - yank * 12); sb("spine_02", 18 + reach * 16 - yank * 10); sb("chest", 16 + reach * 14 - yank * 14)
        sb("neck", -14); sb("head", -12 + reach * 15); sb("jaw", 12 + yank * 25)
        sb("L_thigh", -42 * reach - 18); sb("L_shin", 72 * reach + 28); sb("R_thigh", -42 * reach - 18); sb("R_shin", 72 * reach + 28)
        arx = -48 * reach - 135 * yank
        sb("L_upper_arm", arx, 14); sb("L_forearm", -35); sb("L_fingers", -65)
        sb("R_upper_arm", arx, -14); sb("R_forearm", -35); sb("R_fingers", -65)
    sample_clip("trapdoor_open", 1.2, 8, False, p_trap)

    # 10. climb_ladder
    def p_ladder(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 4, s * 7, 0, (0, 0.10, -0.15))
        sb("spine_01", 6, -s * 5); sb("spine_02", 6); sb("chest", 4, 0, s * 10)
        sb("neck", -22); sb("head", -26); sb("jaw", 24)
        sb("L_upper_arm", -125 + 38 * s, 14); sb("L_forearm", -42 - 25 * c); sb("L_fingers", -60)
        sb("R_upper_arm", -125 - 38 * s, -14); sb("R_forearm", -42 + 25 * c); sb("R_fingers", -60)
        sb("L_thigh", -45 - 28 * s); sb("L_shin", 72 + 25 * s); sb("R_thigh", -45 + 28 * s); sb("R_shin", 72 - 25 * s)
    sample_clip("climb_ladder", 1.1, 8, True, p_ladder)

    # 11. climb_blocks (also used for wall_walk!)
    def p_climb_blocks(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", -6, s * 12, 0, (s * 0.10, 0.16, -0.22 + abs(s) * 0.14))
        sb("spine_01", 12, -s * 9); sb("spine_02", 12, -s * 8); sb("chest", 10, 0, s * 18)
        sb("neck", -30); sb("head", -34, -s * 12); sb("jaw", 36 + abs(s) * 8)
        sb("L_upper_arm", -130 + 42 * s, 34 - 12 * c); sb("L_forearm", -55 - 22 * c, -18); sb("L_fingers", -75)
        sb("R_upper_arm", -130 - 42 * s, -34 + 12 * c); sb("R_forearm", -55 + 22 * c, 18); sb("R_fingers", -75)
        sb("L_thigh", -56 - 30 * s, 26); sb("L_shin", 86 + 26 * s); sb("R_thigh", -56 + 30 * s, -26); sb("R_shin", 86 - 26 * s)
    sample_clip("climb_blocks", 1.0, 8, True, p_climb_blocks)

    # 12. attack
    def p_attack(t, sb):
        if t < 0.35: wind, strike = t / 0.35, 0.0
        elif t < 0.65: u = (t - 0.35) / 0.30; wind, strike = 1 - u, u
        else: wind, strike = 0.0, 1 - (t - 0.65) / 0.35
        sb("pelvis", 8 + strike * 14, 0, 0, (0, -0.35 * strike, -0.18 * strike))
        sb("spine_01", 10 - wind * 14 + strike * 22); sb("spine_02", 10 - wind * 12 + strike * 20)
        sb("chest", 8 - wind * 10 + strike * 18, 0, wind * 18 - strike * 22)
        sb("neck", -15 - strike * 10); sb("head", -12 - strike * 10); sb("jaw", 44 * wind + 8 * strike)
        sb("R_upper_arm", -135 * wind - 85 * strike, -42 * wind + 22 * strike); sb("R_forearm", -48 * wind - 22 * strike); sb("R_fingers", -55 * strike)
        sb("L_upper_arm", -120 * wind - 75 * strike, 38 * wind - 18 * strike); sb("L_forearm", -44 * wind - 25 * strike); sb("L_fingers", -55 * strike)
    sample_clip("attack", 0.9, 8, False, p_attack)

    # 13. crawl_tunnel
    def p_crawl(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 85, s * 6, s * 7, (s * 0.06, 0.95, -2.38 + abs(s) * 0.04))
        sb("spine_01", 2, 0, -s * 6); sb("spine_02", -4, 0, -s * 8); sb("chest", -6, -s * 7, s * 10)
        sb("neck", -38); sb("head", -42, -s * 8); sb("jaw", 26 + abs(s) * 10)
        sb("L_upper_arm", -148 + 14 * s, 26 + 8 * c); sb("L_forearm", 26 + 14 * c, -18); sb("L_fingers", -55)
        sb("R_upper_arm", -148 - 14 * s, -26 - 8 * c); sb("R_forearm", 26 - 14 * c, 18); sb("R_fingers", -55)
        sb("L_thigh", -14 - 20 * s, 22 + 8 * c); sb("L_shin", 24 + 24 * s)
        sb("R_thigh", -14 + 20 * s, -22 - 8 * c); sb("R_shin", 24 - 24 * s)
    sample_clip("crawl_tunnel", 1.1, 8, True, p_crawl)

    # 14. crawl_emerge
    def p_emerge(t, sb):
        if t < 0.42: u = t / 0.42; grab, rise = u * u * (3 - 2 * u), 0.0
        elif t < 0.88: u = (t - 0.42) / 0.46; grab, rise = 1 - u * 0.75, u * u * (3 - 2 * u)
        else: grab, rise = 0.25 * (1 - (t - 0.88) / 0.12), 1.0
        sb("pelvis", 85 * (1 - rise) + 12 * rise, 0, 0, (0, 0.95 * (1 - rise) - 0.18 * grab, -2.38 * (1 - rise) - 0.14 * rise))
        sb("spine_01", 14 * rise + 4 * grab); sb("spine_02", 14 * rise - 6 * (1 - rise)); sb("chest", 10 * rise - 10 * grab)
        sb("neck", -38 * (1 - rise) - 18 * rise); sb("head", -40 * (1 - rise) - 16 * rise, 12 * math.sin(t * math.pi)); sb("jaw", 24 + 20 * grab)
        arx = -146 * (1 - rise) - 62 * rise
        sb("L_upper_arm", arx, -38 * (1 - rise) + 18 * rise); sb("L_forearm", 34 * (1 - rise) - 32 * rise, 22 * (1 - rise)); sb("L_fingers", -78 * grab - 20)
        sb("R_upper_arm", arx,  38 * (1 - rise) - 18 * rise); sb("R_forearm", 34 * (1 - rise) - 32 * rise, -22 * (1 - rise)); sb("R_fingers", -78 * grab - 20)
        cr = math.sin(rise * math.pi)
        sb("L_thigh", -18 * (1 - rise) - 52 * cr - 10 * rise); sb("L_shin", 28 * (1 - rise) + 88 * cr + 16 * rise)
        sb("R_thigh", -16 * (1 - rise) - 46 * cr - 10 * rise); sb("R_shin", 24 * (1 - rise) + 82 * cr + 16 * rise)
    sample_clip("crawl_emerge", 1.3, 8, False, p_emerge)

    # 15. window_watch
    def p_win_watch(t, sb):
        s = math.sin(t * 2 * math.pi); tw = math.exp(-((t - 0.68) / 0.035) ** 2) * 14.0
        sb("pelvis", 14, 0, 0, (0, 0.25, -1.55 + s * 0.03))
        sb("spine_01", 10); sb("spine_02", 10); sb("chest", 8, s * 2)
        sb("neck", -20); sb("head", -18, -7 + tw); sb("jaw", 14 + abs(s) * 5)
        sb("L_thigh", -64, 14); sb("L_shin", 112); sb("R_thigh", -64, -14); sb("R_shin", 112)
        sb("L_upper_arm", -102, 26); sb("L_forearm", -36, -14); sb("L_hand", 35); sb("L_fingers", 15)
        sb("R_upper_arm", -102, -26); sb("R_forearm", -36, 14); sb("R_hand", 35); sb("R_fingers", 15)
    sample_clip("window_watch", 3.0, 10, True, p_win_watch)

    # 16 & 17. tree_peek_wave_left / right
    for pname, ds in (("tree_peek_wave_left", -1), ("tree_peek_wave_right", 1)):
        def make_tpw(sign):
            def p_tpw(t, sb):
                w = math.sin(t * 4 * math.pi); s = math.sin(t * 2 * math.pi)
                sb("pelvis", 5, sign * 7, 0, (sign * 0.22, 0, -0.18))
                sb("spine_01", 7, sign * 14); sb("spine_02", 7, sign * 16 + s * 2); sb("chest", 5, sign * 12, -sign * 8)
                sb("neck", -7, sign * 10); sb("head", -6, sign * 18 + s * 3, sign * 8); sb("jaw", 14 + abs(s) * 5)
                sb("L_thigh", -18); sb("L_shin", 32); sb("R_thigh", -18); sb("R_shin", 32)
                if sign > 0:
                    sb("R_upper_arm", -22, -96 + w * 12); sb("R_forearm", -20, -52 + w * 26); sb("R_hand", 0, w * 18); sb("R_fingers", 12)
                    sb("L_upper_arm", -58, -14); sb("L_forearm", -45); sb("L_fingers", -55)
                else:
                    sb("L_upper_arm", -22, 96 - w * 12); sb("L_forearm", -20, 52 - w * 26); sb("L_hand", 0, -w * 18); sb("L_fingers", 12)
                    sb("R_upper_arm", -58, 14); sb("R_forearm", -45); sb("R_fingers", -55)
            return p_tpw
        sample_clip(pname, 2.4, 12, True, make_tpw(ds))

    # 18. tree_hide
    def p_tree_hide(t, sb):
        s = math.sin(t * 2 * math.pi)
        sb("pelvis", 10, 0, 0, (0, 0.28, -0.42))
        sb("spine_01", 12); sb("spine_02", 12); sb("chest", 10)
        sb("neck", -10, s * 3); sb("head", -12); sb("jaw", 8)
        sb("L_upper_arm", -55, -18); sb("L_forearm", -65); sb("L_fingers", -60)
        sb("R_upper_arm", -55,  18); sb("R_forearm", -65); sb("R_fingers", -60)
        sb("L_thigh", -28); sb("L_shin", 50); sb("R_thigh", -28); sb("R_shin", 50)
    sample_clip("tree_hide", 1.5, 6, True, p_tree_hide)

    # 19. quadruped_sprint (feral animal sprint after 5-second stare!)
    def p_quad(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        la = math.sin(a); ra = math.sin(a + 0.65); ll = math.sin(a + math.pi); rl = math.sin(a + math.pi + 0.55)
        sb("pelvis", 74 - 12 * s, s * 5, s * 6, (0, 0.52, -1.72 + 0.24 * max(0, c)))
        sb("spine_01", 10 * s); sb("spine_02", 12 * s); sb("chest", -8 + 10 * s, 0, -s * 8)
        sb("neck", -38); sb("head", -36, s * 7); sb("jaw", 42 + abs(s) * 8)
        sb("L_upper_arm", -108 + 44 * la, 18); sb("L_forearm", 18 + 26 * max(0, -la), -14); sb("L_hand", -35); sb("L_fingers", -45)
        sb("R_upper_arm", -108 + 44 * ra, -18); sb("R_forearm", 18 + 26 * max(0, -ra), 14); sb("R_hand", -35); sb("R_fingers", -45)
        sb("L_thigh", -46 + 48 * ll, 16); sb("L_shin", 66 - 44 * ll); sb("L_foot", -25)
        sb("R_thigh", -46 + 48 * rl, -16); sb("R_shin", 66 - 44 * rl); sb("R_foot", -25)
    sample_clip("quadruped_sprint", 0.65, 8, True, p_quad)

    # 20. squeeze_through
    def p_squeeze(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 14, s * 5, 32 + s * 10, (s * 0.05, 0.14, -1.25 + abs(s) * 0.08))
        sb("spine_01", 10, 0, 12); sb("spine_02", 10, 0, 10); sb("chest", 8, 0, -16 + s * 8)
        sb("neck", -22, 0, -18); sb("head", -20, -12 + s * 6, -18); sb("jaw", 24 + abs(s) * 8)
        sb("L_upper_arm", -94 + 26 * s, 8); sb("L_forearm", -40 - 16 * c); sb("L_fingers", -68)
        sb("R_upper_arm", -94 - 26 * s, -8); sb("R_forearm", -40 + 16 * c); sb("R_fingers", -68)
        sb("L_thigh", -62 - 18 * s); sb("L_shin", 104 + 18 * c); sb("R_thigh", -62 + 18 * s); sb("R_shin", 104 - 18 * c)
    sample_clip("squeeze_through", 1.1, 8, True, p_squeeze)

    # 21. window_break_enter
    def p_win_enter(t, sb):
        if t < 0.28:
            sm = math.sin((t / 0.28) * math.pi)
            sb("pelvis", 14 + sm * 10, 0, 0, (0, 0.10, -0.75))
            sb("spine_01", 12); sb("spine_02", 10); sb("chest", 10, 0, -24 * sm)
            sb("neck", -18); sb("head", -16); sb("jaw", 38 * sm + 12)
            sb("R_upper_arm", -118 * sm - 45, -22); sb("R_forearm", -28); sb("R_fingers", -65)
            sb("L_upper_arm", -72, 26); sb("L_forearm", -45); sb("L_fingers", -55)
            sb("L_thigh", -44); sb("L_shin", 76); sb("R_thigh", -44); sb("R_shin", 76)
        elif t < 0.78:
            u = (t - 0.28) / 0.50; v = math.sin(u * math.pi)
            sb("pelvis", 16 + 38 * v, 10 * math.sin(u * 2 * math.pi), 0, (0, 0.25 - 0.55 * u, -1.05 - 0.40 * v))
            sb("spine_01", 10); sb("spine_02", 10); sb("chest", 8)
            sb("neck", -28); sb("head", -26); sb("jaw", 32)
            sb("L_upper_arm", -102 + 36 * u, 34); sb("L_forearm", -42 + 20 * u, -18); sb("L_fingers", -30)
            sb("R_upper_arm", -102 + 36 * u, -34); sb("R_forearm", -42 + 20 * u, 18); sb("R_fingers", -30)
            sb("L_thigh", -76 * (1 - u) - 24 * u, 18); sb("L_shin", 108 * (1 - u) + 38 * u)
            sb("R_thigh", -32 * (1 - u) - 72 * v, -18); sb("R_shin", 55 * (1 - u) + 102 * v)
        else:
            u = (t - 0.78) / 0.22; r = u * u * (3 - 2 * u)
            sb("pelvis", 16 * (1 - r) + 10 * r, 0, 0, (0, -0.30 * (1 - r), -1.05 * (1 - r) - 0.16 * r))
            sb("spine_01", 12); sb("spine_02", 12); sb("chest", 10); sb("neck", -18); sb("head", -16); sb("jaw", 30)
            sb("L_upper_arm", -66, 20); sb("L_forearm", -36); sb("R_upper_arm", -66, -20); sb("R_forearm", -36)
            sb("L_thigh", -42 * (1 - r) - 10 * r); sb("L_shin", 72 * (1 - r) + 16 * r)
            sb("R_thigh", -42 * (1 - r) - 10 * r); sb("R_shin", 72 * (1 - r) + 16 * r)
    sample_clip("window_break_enter", 1.4, 10, False, p_win_enter)

    # 22. water_sprint
    def p_wsprint(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 20, s * 7, s * 14, (0, 0, -0.20 + abs(s) * 0.24))
        sb("spine_01", 16); sb("spine_02", 14); sb("chest", 10, 0, -s * 18)
        sb("neck", -26); sb("head", -24, s * 7); sb("jaw", 38 + abs(s) * 10)
        sb("L_thigh", -56 * s - 16); sb("L_shin", max(0, 74 * c) + 20)
        sb("R_thigh",  56 * s - 16); sb("R_shin", max(0, -74 * c) + 20)
        sb("L_upper_arm", -60 + 46 * s, 24); sb("L_forearm", -46 + 20 * c); sb("L_fingers", -40)
        sb("R_upper_arm", -60 - 46 * s, -24); sb("R_forearm", -46 - 20 * c); sb("R_fingers", -40)
    sample_clip("water_sprint", 0.75, 8, True, p_wsprint)

    # 23. water_reach
    def p_wreach(t, sb):
        u = math.sin(t * math.pi)
        sb("pelvis", 18 + 14 * u, 0, 0, (0, 0.12, -0.78 - 0.35 * u))
        sb("spine_01", 14 + 10 * u); sb("spine_02", 14 + 8 * u); sb("chest", 12 + 8 * u, 0, -18 * u)
        sb("neck", 10); sb("head", 16, -10 * u); sb("jaw", 34)
        sb("R_upper_arm", -26 - 14 * u, -10); sb("R_forearm", -12); sb("R_fingers", -65 * u - 15)
        sb("L_upper_arm", 18 * u - 14, 32); sb("L_forearm", -28)
        sb("L_thigh", -48); sb("L_shin", 82); sb("R_thigh", -52); sb("R_shin", 86)
    sample_clip("water_reach", 0.8, 6, False, p_wreach)

    # 24. swim_chase
    def p_swim(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 82, s * 8, s * 8, (0, 0.55, -1.68 + s * 0.08))
        sb("spine_01", 6 * s, 0, -s * 8); sb("spine_02", -6 * c, 0, -s * 10); sb("chest", -8, 0, s * 14)
        sb("neck", -36); sb("head", -38); sb("jaw", 36 + abs(s) * 8)
        sb("L_upper_arm", -140 + 36 * s, 30 + 20 * c); sb("L_forearm", 18 + 20 * c, -18); sb("L_fingers", -25)
        sb("R_upper_arm", -140 - 36 * s, -30 - 20 * c); sb("R_forearm", 18 - 20 * c, 18); sb("R_fingers", -25)
        sb("L_thigh", -10 + 28 * s, 10); sb("L_shin", 18 + 32 * max(0, -c))
        sb("R_thigh", -10 - 28 * s, -10); sb("R_shin", 18 + 32 * max(0, c))
    sample_clip("swim_chase", 0.8, 8, True, p_swim)

    # 25. bed_door_open
    def p_bed_door(t, sb):
        s = math.sin(t * 2 * math.pi); op = min(1.0, t / 0.30); e = op * op * (3 - 2 * op)
        tw = math.exp(-((t - 0.72) / 0.035) ** 2) * 14.0
        sb("pelvis", 10 * e + 4, 5 * e, 0, (0.14 * e, 0.22 - 0.28 * e, -1.25 * e - 0.12))
        sb("spine_01", 8 * e + 4, 6 * e); sb("spine_02", 8 * e + 4, 6 * e); sb("chest", 6 * e + 2, 0, -10 * e)
        sb("neck", -16 * e - 6, 8 * e); sb("head", -14 * e - 4, 14 * e + tw); sb("jaw", 16 + abs(s) * 6)
        sb("L_thigh", -58 * e - 10, 10); sb("L_shin", 100 * e + 18); sb("R_thigh", -58 * e - 10, -10); sb("R_shin", 100 * e + 18)
        sb("R_upper_arm", -86 - 18 * e, -16 - 24 * e); sb("R_forearm", -32 + 14 * e); sb("R_fingers", -52)
        sb("L_upper_arm", -76 * e - 20, 22 * e + 8); sb("L_forearm", -44 * e - 16); sb("L_fingers", -65)
    sample_clip("bed_door_open", 2.4, 10, True, p_bed_door)

    # 26. decapitate_kill
    def p_decap(t, sb):
        if t < 0.28:
            u = t / 0.28
            sb("pelvis", 10, 0, 0, (0, 0.12, -1.05)); sb("spine_01", 8); sb("spine_02", 8); sb("chest", 6, 0, 32 * u)
            sb("neck", -16); sb("head", -14); sb("jaw", 44)
            sb("R_upper_arm", -75, -72 * u - 18); sb("R_forearm", -25, -22 * u); sb("R_fingers", -20)
            sb("L_upper_arm", -102, 16); sb("L_forearm", -38); sb("L_fingers", -68)
        elif t < 0.54:
            u = (t - 0.28) / 0.26; sw = u * u * (3 - 2 * u)
            sb("pelvis", 12, 0, 0, (0, -0.25 * sw, -1.05)); sb("spine_01", 10); sb("spine_02", 10); sb("chest", 8, 0, 32 - 78 * sw)
            sb("neck", -16); sb("head", -14); sb("jaw", 46)
            sb("R_upper_arm", -86, -90 + 132 * sw); sb("R_forearm", -32, -22 + 48 * sw); sb("R_fingers", -35)
            sb("L_upper_arm", -90, 22); sb("L_forearm", -45)
        else:
            u = (t - 0.54) / 0.46
            sb("pelvis", 14, 0, 0, (0, -0.25, -1.05)); sb("spine_01", 12); sb("spine_02", 12); sb("chest", 10, 0, -46 * (1 - u * 0.7))
            sb("neck", 6 * u - 14 * (1 - u)); sb("head", 18 * u - 12 * (1 - u), -18 * u); sb("jaw", 32)
            sb("R_upper_arm", -42, 26 * (1 - u) - 16 * u); sb("R_forearm", -22)
            sb("L_upper_arm", -36, 16); sb("L_forearm", -24)
        sb("L_thigh", -52); sb("L_shin", 90); sb("R_thigh", -52); sb("R_shin", 90)
    sample_clip("decapitate_kill", 1.1, 10, False, p_decap)

    return {"format_version": "1.8.0", "animations": clips}

def build_chest_hand_animation():
    return {
        "format_version": "1.8.0",
        "animations": {
            "animation.chest_hand.emerge": {
                "loop": "hold_on_last_frame",
                "animation_length": 1.8,
                "bones": {
                    "arm_root": {
                        "position": {"0.0": [0, -18, 0], "0.4": [0, 2, 0], "0.95": [0, 3, -2], "1.4": [0, -5, 0], "1.8": [0, -22, 0]},
                        "rotation": {"0.0": [0, 0, 0], "0.4": [-12, 0, 0], "0.95": [-34, 16, 0], "1.4": [-18, -10, 0], "1.8": [0, 0, 0]},
                    },
                    "hand": {
                        "rotation": {"0.0": [0, 0, 0], "0.4": [-15, 0, 0], "0.95": [-45, 0, 0], "1.4": [-25, 0, 0], "1.8": [0, 0, 0]},
                    },
                    "fingers": {
                        "rotation": {"0.0": [15, 0, 0], "0.4": [22, 0, 0], "0.95": [-68, 0, 0], "1.4": [-75, 0, 0], "1.8": [-45, 0, 0]},
                    },
                },
            }
        },
    }

# ============================================================
# 6. BUILD COMPLETE RP & BP PACKS
# ============================================================
def build_packs():
    for d in (BP, RP):
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # Pack Icons (512x512 horror icon from PC mod!)
    icon_src = os.path.join(PC_ASSETS, "icon.png")
    shutil.copy2(icon_src, os.path.join(BP, "pack_icon.png"))
    shutil.copy2(icon_src, os.path.join(RP, "pack_icon.png"))

    # Manifests (Bedrock 1.21.40+ with stable @minecraft/server 1.15.0 — ZERO Beta toggle needed!)
    write_json(os.path.join(BP, "manifest.json"), {
        "format_version": 2,
        "header": {
            "name": "Hollow Stalker Horror Mod (BP)",
            "description": "3-player-tall 3D crimson horror stalker, ruined bloody 2-story house, VHS camcorder, screamer & decapitation, water chase, window & door breaking.",
            "uuid": BP_HEADER_UUID,
            "version": [1, 0, 0],
            "min_engine_version": [1, 21, 40],
        },
        "modules": [
            {"type": "data", "uuid": BP_DATA_UUID, "version": [1, 0, 0]},
            {"type": "script", "language": "javascript", "uuid": BP_SCRIPT_UUID, "version": [1, 0, 0], "entry": "scripts/main.js"},
        ],
        "dependencies": [
            {"uuid": RP_HEADER_UUID, "version": [1, 0, 0]},
            {"module_name": "@minecraft/server", "version": "1.15.0"},
        ],
    })

    write_json(os.path.join(RP, "manifest.json"), {
        "format_version": 2,
        "header": {
            "name": "Hollow Stalker Horror Mod (RP)",
            "description": "Pure-3D sculpted crimson horror monster (26 animations), retro old textures, dense horror fog, Folder 9/10/11 horror audio & VHS camcorder HUD.",
            "uuid": RP_HEADER_UUID,
            "version": [1, 0, 0],
            "min_engine_version": [1, 21, 40],
        },
        "modules": [
            {"type": "resources", "uuid": RP_RES_UUID, "version": [1, 0, 0]},
        ],
    })

    # ---- RESOURCE PACK: Models, Atlas, Animations, Controllers, Entities ----
    generate_entity_atlas(os.path.join(RP, "textures", "entity", "hollow_stalker.png"))
    write_json(os.path.join(RP, "models", "entity", "hollow_stalker.geo.json"), build_stalker_geo())
    write_json(os.path.join(RP, "models", "entity", "chest_hand.geo.json"), build_chest_hand_geo())
    write_json(os.path.join(RP, "models", "blocks", "blood_decal.geo.json"), build_blood_decal_geo())
    write_json(os.path.join(RP, "animations", "hollow_stalker.animation.json"), build_all_26_bedrock_animations())
    write_json(os.path.join(RP, "animations", "chest_hand.animation.json"), build_chest_hand_animation())

    # Animation Controller mapping q.property('hollowstalker:state') 0..27 -> exact 26 clips!
    state_map = [
        ("s_idle",             0,  "idle"),
        ("s_stalk_move",       1,  "stalk_walk"),
        ("s_peek_left",        2,  "peek_left"),
        ("s_peek_right",       3,  "peek_right"),
        ("s_vanish",           4,  "retreat_vanish"),
        ("s_wave_far",         5,  "wave_far"),
        ("s_chase",            6,  "chase_run"),
        ("s_door_bang",        7,  "door_bang"),
        ("s_trapdoor",         8,  "trapdoor_open"),
        ("s_climb_ladder",     9,  "climb_ladder"),
        ("s_climb_blocks",     10, "climb_blocks"),
        ("s_attack",           11, "attack"),
        ("s_crawl",            12, "crawl_tunnel"),
        ("s_emerge",           13, "crawl_emerge"),
        ("s_window_watch",     14, "window_watch"),
        ("s_tree_wave_left",   15, "tree_peek_wave_left"),
        ("s_tree_wave_right",  16, "tree_peek_wave_right"),
        ("s_tree_hide",        17, "tree_hide"),
        ("s_stare",            18, "idle"),
        ("s_quadruped",        19, "quadruped_sprint"),
        ("s_squeeze",          20, "squeeze_through"),
        ("s_window_enter",     21, "window_break_enter"),
        ("s_water_sprint",     22, "water_sprint"),
        ("s_water_reach",      23, "water_reach"),
        ("s_swim_chase",       24, "swim_chase"),
        ("s_bed_door",         25, "bed_door_open"),
        ("s_wall_walk",        26, "climb_blocks"),
        ("s_decapitate",       27, "decapitate_kill"),
    ]
    ac_states = {}
    for st_name, st_id, clip in state_map:
        transitions = []
        for o_name, o_id, _ in state_map:
            if o_id != st_id:
                transitions.append({o_name: f"q.property('hollowstalker:state') == {o_id}"})
        anim_entry = clip if st_id != 1 else {"stalk_walk": "q.ground_speed > 0.05"}
        anims_list = [anim_entry] if st_id != 1 else [{"stalk_walk": "q.ground_speed > 0.05"}, {"idle": "q.ground_speed <= 0.05"}]
        ac_states[st_name] = {
            "animations": anims_list,
            "blend_transition": 0.14,
            "transitions": transitions,
        }

    write_json(os.path.join(RP, "animation_controllers", "hollow_stalker.animation_controllers.json"), {
        "format_version": "1.10.0",
        "animation_controllers": {
            "controller.animation.hollow_stalker.main": {
                "initial_state": "s_stalk_move",
                "states": ac_states,
            }
        },
    })

    # Render Controllers
    write_json(os.path.join(RP, "render_controllers", "hollow_stalker.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.hollow_stalker": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
                "part_visibility": [{"*": "q.property('hollowstalker:vanish') < 0.94"}],
            }
        },
    })
    write_json(os.path.join(RP, "render_controllers", "chest_hand.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.chest_hand": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
            }
        },
    })

    # Client Entity Definitions
    anim_refs = {name: f"animation.hollow_stalker.{name}" for name in [
        "idle", "stalk_walk", "chase_run", "peek_left", "peek_right", "retreat_vanish",
        "wave_far", "door_bang", "trapdoor_open", "climb_ladder", "climb_blocks", "attack",
        "crawl_tunnel", "crawl_emerge", "window_watch", "tree_peek_wave_left", "tree_peek_wave_right",
        "tree_hide", "quadruped_sprint", "squeeze_through", "window_break_enter", "water_sprint",
        "water_reach", "swim_chase", "bed_door_open", "decapitate_kill",
    ]}
    anim_refs["ctrl"] = "controller.animation.hollow_stalker.main"

    write_json(os.path.join(RP, "entity", "hollow_stalker.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "hollowstalker:hollow_stalker",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/entity/hollow_stalker"},
                "geometry": {"default": "geometry.hollow_stalker"},
                "animations": anim_refs,
                "scripts": {"animate": ["ctrl"]},
                "render_controllers": ["controller.render.hollow_stalker"],
                "spawn_egg": {"base_color": "#1A1817", "overlay_color": "#7A0A0A"},
            }
        },
    })

    write_json(os.path.join(RP, "entity", "chest_hand.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "hollowstalker:chest_hand",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/entity/hollow_stalker"},
                "geometry": {"default": "geometry.chest_hand"},
                "animations": {"emerge": "animation.chest_hand.emerge"},
                "scripts": {"animate": ["emerge"]},
                "render_controllers": ["controller.render.chest_hand"],
            }
        },
    })

    # ---- RESOURCE PACK: Thick Horror Fog (applied per-player via /fog command in scripts!) ----
    write_json(os.path.join(RP, "fogs", "hollow_horror_fog.json"), {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": "hollowstalker:horror_fog"},
            "distance": {
                "air": {"fog_start": 9.0, "fog_end": 44.0, "fog_color": "#5C6468", "render_distance_type": "fixed"},
                "weather": {"fog_start": 6.0, "fog_end": 30.0, "fog_color": "#454C50", "render_distance_type": "fixed"},
                "water": {"fog_start": 2.0, "fog_end": 14.0, "fog_color": "#142428", "render_distance_type": "fixed"},
            },
        },
    })

    # ---- RESOURCE PACK: ALL User Audio (Folders 9, 10, 11 + Screamer + Strange Book + SFX) ----
    sounds_dst = os.path.join(RP, "sounds", "hollowstalker")
    os.makedirs(sounds_dst, exist_ok=True)
    pc_sounds = os.path.join(PC_ASSETS, "sounds")
    sound_defs = {}

    def reg_sound(event_id, file_stem, category="hostile", stream=False, vol=1.0):
        src = os.path.join(pc_sounds, f"{file_stem}.ogg")
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(sounds_dst, f"{file_stem}.ogg"))
        entry = {"name": f"sounds/hollowstalker/{file_stem}", "volume": vol}
        if stream:
            entry["stream"] = True
        sound_defs[event_id] = {"category": category, "sounds": [entry]}

    for i in range(1, 6):
        reg_sound(f"hollowstalker.approach_{i}", f"approach_{i}", category="music", stream=True, vol=0.95)
    reg_sound("hollowstalker.gameplay_ambient", "gameplay_ambient_1", category="music", stream=True, vol=0.55)
    reg_sound("hollowstalker.strange_book_music", "strange_book_music", category="music", stream=True, vol=0.88)
    reg_sound("hollowstalker.door_bang", "door_bang", category="hostile", stream=False, vol=1.4)
    reg_sound("hollowstalker.door_break", "door_break", category="hostile", stream=False, vol=1.2)
    reg_sound("hollowstalker.screamer", "screamer", category="hostile", stream=False, vol=1.4)
    reg_sound("hollowstalker.stalker_chase", "stalker_chase", category="hostile", stream=False, vol=1.2)
    reg_sound("hollowstalker.stalker_ambient", "stalker_ambient", category="hostile", stream=False, vol=0.85)
    reg_sound("hollowstalker.peek_whisper", "peek_whisper", category="hostile", stream=False, vol=1.0)
    reg_sound("hollowstalker.wave_eerie", "wave_eerie", category="hostile", stream=False, vol=1.1)
    reg_sound("hollowstalker.trapdoor_creak", "trapdoor_creak", category="hostile", stream=False, vol=1.0)
    reg_sound("hollowstalker.climb_scrape", "climb_scrape", category="hostile", stream=False, vol=1.0)
    reg_sound("hollowstalker.chest_hand", "chest_hand", category="hostile", stream=False, vol=1.15)

    write_json(os.path.join(RP, "sounds", "sound_definitions.json"), {
        "format_version": "1.14.0",
        "sound_definitions": sound_defs,
    })

    # ---- RESOURCE PACK: Ancient Old Retro Textures + Blood Decals + Book Icon ----
    blocks_dst = os.path.join(RP, "textures", "blocks")
    items_dst = os.path.join(RP, "textures", "items")
    cmap_dst = os.path.join(RP, "textures", "colormap")
    os.makedirs(blocks_dst, exist_ok=True)
    os.makedirs(items_dst, exist_ok=True)
    os.makedirs(cmap_dst, exist_ok=True)

    # Copy our 3 custom floor blood decal textures
    for bname in ("blood_splatter", "blood_trail", "blood_pool"):
        shutil.copy2(os.path.join(PC_ASSETS, "textures", "block", f"{bname}.png"),
                     os.path.join(blocks_dst, f"{bname}.png"))
    generate_iseeyou_book_icon(os.path.join(items_dst, "iseeyou_book.png"))

    # Copy 2010 Alpha Colormaps (authentic ancient neon-pale grass & leaves!)
    for cm in ("grass.png", "foliage.png"):
        src = os.path.join(PC_CLASSIC, "colormap", cm)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(cmap_dst, cm))

    # Map authentic Java Programmer Art textures -> Bedrock vanilla block texture paths!
    java_to_bedrock_blocks = {
        "grass_block_top.png": "grass_top.png",
        "grass_block_side.png": "grass_side_carried.png",
        "dirt.png": "dirt.png",
        "coarse_dirt.png": "coarse_dirt.png",
        "podzol_top.png": "dirt_podzol_top.png",
        "podzol_side.png": "dirt_podzol_side.png",
        "stone.png": "stone.png",
        "cobblestone.png": "cobblestone.png",
        "mossy_cobblestone.png": "cobblestone_mossy.png",
        "stone_bricks.png": "stonebrick.png",
        "cracked_stone_bricks.png": "stonebrick_cracked.png",
        "mossy_stone_bricks.png": "stonebrick_mossy.png",
        "bedrock.png": "bedrock.png",
        "sand.png": "sand.png",
        "gravel.png": "gravel.png",
        "oak_planks.png": "planks_oak.png",
        "spruce_planks.png": "planks_spruce.png",
        "birch_planks.png": "planks_birch.png",
        "dark_oak_planks.png": "planks_big_oak.png",
        "oak_log.png": "log_oak.png",
        "oak_log_top.png": "log_oak_top.png",
        "spruce_log.png": "log_spruce.png",
        "spruce_log_top.png": "log_spruce_top.png",
        "birch_log.png": "log_birch.png",
        "birch_log_top.png": "log_birch_top.png",
        "dark_oak_log.png": "log_big_oak.png",
        "dark_oak_log_top.png": "log_big_oak_top.png",
        "oak_leaves.png": "leaves_oak.png",
        "spruce_leaves.png": "leaves_spruce.png",
        "birch_leaves.png": "leaves_birch.png",
        "glass.png": "glass.png",
        "bricks.png": "brick.png",
        "bookshelf.png": "bookshelf.png",
        "obsidian.png": "obsidian.png",
        "netherrack.png": "netherrack.png",
        "glowstone.png": "glowstone.png",
        "coal_ore.png": "coal_ore.png",
        "iron_ore.png": "iron_ore.png",
        "gold_ore.png": "gold_ore.png",
        "diamond_ore.png": "diamond_ore.png",
        "redstone_ore.png": "redstone_ore.png",
        "lapis_ore.png": "lapis_ore.png",
        "crafting_table_top.png": "crafting_table_top.png",
        "crafting_table_front.png": "crafting_table_front.png",
        "crafting_table_side.png": "crafting_table_side.png",
        "furnace_front.png": "furnace_front_off.png",
        "furnace_front_on.png": "furnace_front_on.png",
        "furnace_side.png": "furnace_side.png",
        "furnace_top.png": "furnace_top.png",
        "oak_door_bottom.png": "door_wood_lower.png",
        "oak_door_top.png": "door_wood_upper.png",
        "spruce_door_bottom.png": "door_spruce_lower.png",
        "spruce_door_top.png": "door_spruce_upper.png",
        "dark_oak_door_bottom.png": "door_dark_oak_lower.png",
        "dark_oak_door_top.png": "door_dark_oak_upper.png",
        "oak_trapdoor.png": "trapdoor.png",
        "spruce_trapdoor.png": "spruce_trapdoor.png",
        "cobweb.png": "web.png",
        "ladder.png": "ladder.png",
        "torch.png": "torch_on.png",
        "tnt_side.png": "tnt_side.png",
        "tnt_top.png": "tnt_top.png",
        "cactus_side.png": "cactus_side.png",
        "cactus_top.png": "cactus_top.png",
        "clay.png": "clay.png",
        "snow.png": "snow.png",
        "ice.png": "ice.png",
        "soul_sand.png": "soul_sand.png",
    }
    copied_blocks = 0
    for jname, bname in java_to_bedrock_blocks.items():
        src = os.path.join(PC_CLASSIC, "block", jname)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(blocks_dst, bname))
            copied_blocks += 1

    # Classic old item textures (tools, weapons, food, ores)
    java_to_bedrock_items = {
        "wooden_sword.png": "wood_sword.png", "stone_sword.png": "stone_sword.png",
        "iron_sword.png": "iron_sword.png", "diamond_sword.png": "diamond_sword.png",
        "wooden_pickaxe.png": "wood_pickaxe.png", "stone_pickaxe.png": "stone_pickaxe.png",
        "iron_pickaxe.png": "iron_pickaxe.png", "diamond_pickaxe.png": "diamond_pickaxe.png",
        "wooden_axe.png": "wood_axe.png", "stone_axe.png": "stone_axe.png",
        "iron_axe.png": "iron_axe.png", "diamond_axe.png": "diamond_axe.png",
        "apple.png": "apple.png", "bread.png": "bread.png", "coal.png": "coal.png",
        "iron_ingot.png": "iron_ingot.png", "gold_ingot.png": "gold_ingot.png",
        "diamond.png": "diamond.png", "bone.png": "bone.png", "rotten_flesh.png": "rotten_flesh.png",
        "stick.png": "stick.png", "string.png": "string.png", "flint_and_steel.png": "flint_and_steel.png",
        "bucket.png": "bucket_empty.png", "water_bucket.png": "bucket_water.png",
        "book.png": "book_normal.png", "written_book.png": "book_written.png",
    }
    copied_items = 0
    for jname, bname in java_to_bedrock_items.items():
        src = os.path.join(PC_CLASSIC, "item", jname)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(items_dst, bname))
            copied_items += 1

    # Register blood decal & cursed book texture atlases
    write_json(os.path.join(RP, "textures", "terrain_texture.json"), {
        "resource_pack_name": "hollowstalker",
        "texture_name": "atlas.terrain",
        "texture_data": {
            "hollowstalker_blood_splatter": {"textures": "textures/blocks/blood_splatter"},
            "hollowstalker_blood_trail": {"textures": "textures/blocks/blood_trail"},
            "hollowstalker_blood_pool": {"textures": "textures/blocks/blood_pool"},
        },
    })
    write_json(os.path.join(RP, "textures", "item_texture.json"), {
        "resource_pack_name": "hollowstalker",
        "texture_name": "atlas.items",
        "texture_data": {
            "hollowstalker_iseeyou_book": {"textures": "textures/items/iseeyou_book"},
        },
    })

    # ---- RESOURCE PACK: First-Person VHS Camcorder HUD + Full-Screen Screamer UI ----
    ui_tex_dir = os.path.join(RP, "textures", "ui")
    os.makedirs(ui_tex_dir, exist_ok=True)
    generate_vhs_overlay_png(os.path.join(ui_tex_dir, "vhs_overlay.png"))
    shutil.copy2(os.path.join(PC_ASSETS, "textures", "gui", "screamer_face.png"),
                 os.path.join(ui_tex_dir, "screamer_face.png"))

    # Safe non-destructive Bedrock JSON UI extension of hud.root_panel!
    write_json(os.path.join(RP, "ui", "hud_screen.json"), {
        "namespace": "hud",
        "hollow_vhs_overlay": {
            "type": "image",
            "texture": "textures/ui/vhs_overlay",
            "layer": -2,
            "size": ["100%", "100%"],
            "fill": True,
            "alpha": 0.84,
            "ignored": False,
        },
        "hollow_screamer_overlay": {
            "type": "panel",
            "layer": 160,
            "size": ["100%", "100%"],
            "controls": [
                {
                    "screamer_bg": {
                        "type": "image",
                        "texture": "textures/ui/screamer_face",
                        "size": ["100%", "100%"],
                        "fill": True,
                        "layer": 161,
                    }
                }
            ],
            "bindings": [
                {"binding_name": "#hud_title_text_string"},
                {
                    "binding_type": "view",
                    "source_property_name": "(#hud_title_text_string = '§h§s§c§r')",
                    "target_property_name": "#visible",
                },
            ],
        },
        "root_panel": {
            "modifications": [
                {
                    "array_name": "controls",
                    "operation": "insert_front",
                    "value": [
                        {"hollow_vhs_overlay@hud.hollow_vhs_overlay": {}},
                        {"hollow_screamer_overlay@hud.hollow_screamer_overlay": {}},
                    ],
                }
            ]
        },
    })

    # Localization (EN & RU)
    write_text(os.path.join(RP, "texts", "en_US.lang"), "\n".join([
        "entity.hollowstalker:hollow_stalker.name=Hollow Stalker",
        "item.spawn_egg.entity.hollowstalker:hollow_stalker.name=Spawn Hollow Stalker",
        "entity.hollowstalker:chest_hand.name=Chest Hand",
        "tile.hollowstalker:blood_splatter.name=Blood Splatter",
        "tile.hollowstalker:blood_trail.name=Blood Trail",
        "tile.hollowstalker:blood_pool.name=Blood Pool",
        "item.hollowstalker:iseeyou_book.name=...",
    ]) + "\n")
    write_text(os.path.join(RP, "texts", "ru_RU.lang"), "\n".join([
        "entity.hollowstalker:hollow_stalker.name=Полый Преследователь",
        "item.spawn_egg.entity.hollowstalker:hollow_stalker.name=Яйцо призыва Полого Преследователя",
        "entity.hollowstalker:chest_hand.name=Рука из сундука",
        "tile.hollowstalker:blood_splatter.name=Брызги крови",
        "tile.hollowstalker:blood_trail.name=Кровавый след",
        "tile.hollowstalker:blood_pool.name=Лужа крови",
        "item.hollowstalker:iseeyou_book.name=...",
    ]) + "\n")
    write_json(os.path.join(RP, "texts", "languages.json"), ["en_US", "ru_RU"])

    # ---- BEHAVIOR PACK: Entities, Blood Blocks, Cursed Book Item ----
    write_json(os.path.join(BP, "entities", "hollow_stalker.json"), {
        "format_version": "1.20.80",
        "minecraft:entity": {
            "description": {
                "identifier": "hollowstalker:hollow_stalker",
                "is_spawnable": True,
                "is_summonable": True,
                "is_experimental": False,
                "properties": {
                    "hollowstalker:state": {
                        "type": "int",
                        "range": [0, 27],
                        "default": 1,
                        "client_sync": True,
                    },
                    "hollowstalker:vanish": {
                        "type": "float",
                        "range": [0.0, 1.0],
                        "default": 0.0,
                        "client_sync": True,
                    },
                },
            },
            "component_groups": {
                "hollowstalker:dims_standing": {"minecraft:collision_box": {"width": 0.72, "height": 1.90}},
                "hollowstalker:dims_squeeze":  {"minecraft:collision_box": {"width": 0.54, "height": 1.80}},
                "hollowstalker:dims_quad":     {"minecraft:collision_box": {"width": 0.72, "height": 1.15}},
                "hollowstalker:dims_crawl":    {"minecraft:collision_box": {"width": 0.65, "height": 0.85}},
                "hs:ai_frozen": {
                    "minecraft:movement": {"value": 0.0},
                },
                "hs:ai_stalk": {
                    "minecraft:movement": {"value": 0.22},
                    "minecraft:behavior.nearest_attackable_target": {
                        "priority": 1,
                        "must_see": False,
                        "within_radius": 96.0,
                        "entity_types": [
                            {
                                "filters": {"test": "is_family", "subject": "other", "value": "player"},
                                "max_dist": 96.0,
                            }
                        ],
                    },
                    "minecraft:behavior.melee_attack": {
                        "priority": 2,
                        "speed_multiplier": 1.0,
                        "track_target": True,
                    },
                },
                "hs:ai_chase": {
                    "minecraft:movement": {"value": 0.40},
                    "minecraft:behavior.nearest_attackable_target": {
                        "priority": 1,
                        "must_see": False,
                        "within_radius": 96.0,
                        "entity_types": [
                            {
                                "filters": {"test": "is_family", "subject": "other", "value": "player"},
                                "max_dist": 96.0,
                            }
                        ],
                    },
                    "minecraft:behavior.melee_attack": {
                        "priority": 2,
                        "speed_multiplier": 1.0,
                        "track_target": True,
                    },
                },
                "hs:ai_quad": {
                    "minecraft:movement": {"value": 0.55},
                    "minecraft:behavior.nearest_attackable_target": {
                        "priority": 1,
                        "must_see": False,
                        "within_radius": 96.0,
                        "entity_types": [
                            {
                                "filters": {"test": "is_family", "subject": "other", "value": "player"},
                                "max_dist": 96.0,
                            }
                        ],
                    },
                    "minecraft:behavior.melee_attack": {
                        "priority": 2,
                        "speed_multiplier": 1.0,
                        "track_target": True,
                    },
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["hollow_stalker", "mob"]},
                "minecraft:collision_box": {"width": 0.72, "height": 1.90},
                "minecraft:health": {"value": 9999, "max": 9999},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:breathable": {
                    "total_supply": 15,
                    "suffocate_time": 0,
                    "breathes_air": True,
                    "breathes_water": True,
                },
                "minecraft:damage_sensor": {
                    "triggers": [
                        {"cause": "all", "deals_damage": False},
                    ]
                },
                "minecraft:follow_range": {"value": 96, "max": 96},
                "minecraft:movement.basic": {},
                "minecraft:jump.static": {},
                "minecraft:can_climb": {},
                "minecraft:navigation.walk": {
                    "can_path_over_water": True,
                    "avoid_water": False,
                    "avoid_damage_blocks": True,
                    "can_pass_doors": False,
                    "can_open_doors": False,
                    "can_break_doors": False,
                    "avoid_portals": True,
                    "can_walk": True,
                },
                "minecraft:attack": {"damage": 0},
                "minecraft:physics": {"has_gravity": True, "has_collision": True},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:persistent": {},
            },
            "events": {
                "minecraft:entity_spawned": {
                    "add": {"component_groups": ["hs:ai_frozen"]},
                },
                "hs:to_stalk": {
                    "remove": {"component_groups": ["hs:ai_chase", "hs:ai_quad", "hs:ai_frozen"]},
                    "add": {"component_groups": ["hs:ai_stalk"]},
                },
                "hs:to_chase": {
                    "remove": {"component_groups": ["hs:ai_stalk", "hs:ai_quad", "hs:ai_frozen"]},
                    "add": {"component_groups": ["hs:ai_chase"]},
                },
                "hs:to_quad": {
                    "remove": {"component_groups": ["hs:ai_stalk", "hs:ai_chase", "hs:ai_frozen"]},
                    "add": {"component_groups": ["hs:ai_quad"]},
                },
                "hs:to_frozen": {
                    "remove": {"component_groups": ["hs:ai_stalk", "hs:ai_chase", "hs:ai_quad"]},
                    "add": {"component_groups": ["hs:ai_frozen"]},
                },
                "hollowstalker:set_standing": {
                    "remove": {"component_groups": ["hollowstalker:dims_squeeze", "hollowstalker:dims_quad", "hollowstalker:dims_crawl"]},
                    "add": {"component_groups": ["hollowstalker:dims_standing"]},
                },
                "hollowstalker:set_squeeze": {
                    "remove": {"component_groups": ["hollowstalker:dims_standing", "hollowstalker:dims_quad", "hollowstalker:dims_crawl"]},
                    "add": {"component_groups": ["hollowstalker:dims_squeeze"]},
                },
                "hollowstalker:set_quad": {
                    "remove": {"component_groups": ["hollowstalker:dims_standing", "hollowstalker:dims_squeeze", "hollowstalker:dims_crawl"]},
                    "add": {"component_groups": ["hollowstalker:dims_quad"]},
                },
                "hollowstalker:set_crawl": {
                    "remove": {"component_groups": ["hollowstalker:dims_standing", "hollowstalker:dims_squeeze", "hollowstalker:dims_quad"]},
                    "add": {"component_groups": ["hollowstalker:dims_crawl"]},
                },
            },
        },
    })

    write_json(os.path.join(BP, "entities", "chest_hand.json"), {
        "format_version": "1.20.80",
        "minecraft:entity": {
            "description": {
                "identifier": "hollowstalker:chest_hand",
                "is_spawnable": False,
                "is_summonable": True,
                "is_experimental": False,
            },
            "components": {
                "minecraft:collision_box": {"width": 0.4, "height": 0.8},
                "minecraft:health": {"value": 999, "max": 999},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": False}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            },
        },
    })

    # Custom Blood Floor Decal Blocks
    for bname in ("blood_splatter", "blood_trail", "blood_pool"):
        write_json(os.path.join(BP, "blocks", f"{bname}.json"), {
            "format_version": "1.20.80",
            "minecraft:block": {
                "description": {
                    "identifier": f"hollowstalker:{bname}",
                    "menu_category": {"category": "construction"},
                },
                "components": {
                    "minecraft:collision_box": False,
                    "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 1, 16]},
                    "minecraft:geometry": "geometry.blood_decal",
                    "minecraft:material_instances": {
                        "*": {
                            "texture": f"hollowstalker_{bname}",
                            "render_method": "alpha_test",
                            "ambient_occlusion": False,
                        }
                    },
                    "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.05},
                    "minecraft:light_dampening": 0,
                },
            },
        })

    # Custom Red "I SEE YOU" Cursed Book Item
    write_json(os.path.join(BP, "items", "iseeyou_book.json"), {
        "format_version": "1.20.80",
        "minecraft:item": {
            "description": {
                "identifier": "hollowstalker:iseeyou_book",
                "menu_category": {"category": "items"},
            },
            "components": {
                "minecraft:icon": {"textures": {"default": "hollowstalker_iseeyou_book"}},
                "minecraft:max_stack_size": 1,
                "minecraft:display_name": {"value": "item.hollowstalker:iseeyou_book.name"},
            },
        },
    })

    # Copy master scripts from scripts_src/ into BP/scripts/ so rebuilds never wipe them!
    scripts_src = os.path.join(OUT_ROOT, "scripts_src")
    scripts_dst = os.path.join(BP, "scripts")
    if os.path.isdir(scripts_src):
        shutil.copytree(scripts_src, scripts_dst, dirs_exist_ok=True)
    else:
        os.makedirs(scripts_dst, exist_ok=True)

    return {
        "bp": BP,
        "rp": RP,
        "sounds": len(sound_defs),
        "classic_blocks": copied_blocks,
        "classic_items": copied_items,
        "animations": 26,
    }

if __name__ == "__main__":
    print(build_packs())
