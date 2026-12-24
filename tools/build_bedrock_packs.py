# C:\Users\user\.gemini\antigravity\scratch\hollow-stalker-bedrock\build_bedrock_packs.py
import json
import math
import os
import shutil
import struct
import zlib

PC_ROOT = r"C:\Users\user\.gemini\antigravity\scratch\hollow-stalker-mod"
PC_RES = os.path.join(PC_ROOT, "src", "main", "resources")
PC_ASSETS = os.path.join(PC_RES, "assets", "hollowstalker")
PC_CLASSIC = os.path.join(PC_RES, "resourcepacks", "classic_old_horror", "assets", "minecraft", "textures")

OUT_ROOT = r"C:\Users\user\.gemini\antigravity\scratch\hollow-stalker-bedrock"
CUSTOM_AUDIO = os.path.join(OUT_ROOT, "audio_custom")
BP = os.path.join(OUT_ROOT, "CrimsonStalker_BP")
RP = os.path.join(OUT_ROOT, "CrimsonStalker_RP")

BP_HEADER_UUID = "7f3e9b41-2d6a-48c4-b175-3e8a4c92d201"
BP_DATA_UUID   = "7f3e9b41-2d6a-48c4-b175-3e8a4c92d202"
BP_SCRIPT_UUID = "7f3e9b41-2d6a-48c4-b175-3e8a4c92d203"
RP_HEADER_UUID = "7f3e9b41-2d6a-48c4-b175-3e8a4c92d204"
RP_RES_UUID    = "7f3e9b41-2d6a-48c4-b175-3e8a4c92d205"

# ============================================================
# PURE-PYTHON PNG WRITER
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
# 1. PHOTOREALISTIC 1024x1024 HORROR ENTITY ATLAS (4x4 grid of 256x256 tiles!)
# Vectorized NumPy multi-octave FBM, branching capillaries, wet glossy specular sheen,
# coagulated dried blood vs fresh arterial drips, cracked decayed bone & bloodshot wet eyes!
# ============================================================
TILE_UV = {
    "face_front":     (4,   4,   248, 248),  # (0,0) realistic flayed wet crimson skull face front
    "crimson_face":   (260, 4,   248, 248),  # (1,0) raw glistening clotted crimson skull tissue
    "socket_dark":    (516, 4,   248, 248),  # (2,0) bruised purple-black necrotic orbital hollow
    "eyeball_sclera": (772, 4,   248, 248),  # (3,0) wet bloodshot staring human eyeball + glint
    "void_black":     (4,   260, 248, 248),  # (0,1) pitch-black throat abyss / void pupil
    "exposed_bone":   (260, 260, 248, 248),  # (1,1) cracked decayed marrow bone & blood smears
    "body_flesh":     (516, 260, 248, 248),  # (2,1) livor-mortis striated corpse flesh & tendons
    "rotting_core":   (772, 260, 248, 248),  # (3,1) glistening torn arterial visceral core
    "bloody_claws":   (4,   516, 248, 248),  # (0,2) obsidian keratin tipped in fresh wet blood
    "stained_teeth":  (260, 516, 248, 248),  # (1,2) bloody root -> decayed yellow-ivory razor tip
    "jaw_front":      (516, 516, 248, 248),  # (2,2) stretched torn chin skin + dripping blood
    "cheek_sinew":    (772, 516, 248, 248),  # (3,2) shredded wet muscle fibers & pale fascia
    "dark_flesh":     (4,   772, 248, 248),  # (0,3) deep bruised maroon inner muscle / waist / hollows
    "pale_tendon":    (260, 772, 248, 248),  # (1,3) taut glistening pinkish-ivory tendons & ligaments
}

def per_face_uv(tile_name, front_tile=None):
    u, v, w, h = TILE_UV[tile_name]
    face = {"uv": [u, v], "uv_size": [w, h]}
    out = {k: dict(face) for k in ("north", "south", "east", "west", "up", "down")}
    if front_tile is not None:
        fu, fv, fw, fh = TILE_UV[front_tile]
        out["north"] = {"uv": [fu, fv], "uv_size": [fw, fh]}
    return out

def generate_entity_atlas(out_path):
    import numpy as np
    TS = 256
    W, H = TS * 4, TS * 4
    atlas = np.zeros((H, W, 4), dtype=np.uint8)
    atlas[..., 3] = 255

    def vnoise(xs, ys, scale, seed):
        fx = xs / scale
        fy = ys / scale
        ix = np.floor(fx).astype(np.int64)
        iy = np.floor(fy).astype(np.int64)
        tx = fx - ix; tx = tx * tx * (3.0 - 2.0 * tx)
        ty = fy - iy; ty = ty * ty * (3.0 - 2.0 * ty)
        def h(gx, gy):
            n = (gx * 374761393 + gy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
            n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
            return ((n ^ (n >> 16)) & 0xFFFF).astype(np.float32) / 65535.0
        v00 = h(ix, iy); v10 = h(ix + 1, iy); v01 = h(ix, iy + 1); v11 = h(ix + 1, iy + 1)
        return (v00 + (v10 - v00) * tx) + ((v01 + (v11 - v01) * tx) - (v00 + (v10 - v00) * tx)) * ty

    def fbm(xs, ys, seed):
        return (vnoise(xs, ys, 54.0, seed) * 0.42
                + vnoise(xs, ys, 24.0, seed + 17) * 0.27
                + vnoise(xs, ys, 10.5, seed + 41) * 0.17
                + vnoise(xs, ys, 4.5,  seed + 73) * 0.09
                + vnoise(xs, ys, 2.0,  seed + 109) * 0.05)

    gx, gy = np.meshgrid(np.arange(TS, dtype=np.float32), np.arange(TS, dtype=np.float32))
    u = gx / (TS - 1.0)
    v = gy / (TS - 1.0)

    def put_tile(tx, ty, r, g, b):
        ox, oy = tx * TS, ty * TS
        atlas[oy:oy + TS, ox:ox + TS, 0] = np.clip(r, 0, 255).astype(np.uint8)
        atlas[oy:oy + TS, ox:ox + TS, 1] = np.clip(g, 0, 255).astype(np.uint8)
        atlas[oy:oy + TS, ox:ox + TS, 2] = np.clip(b, 0, 255).astype(np.uint8)

    # (0,0) face_front: photorealistic wet flayed crimson horror skull
    n = fbm(gx, gy, 11); n2 = fbm(gx * 1.8, gy * 1.2, 31); n3 = vnoise(gx, gy, 3.0, 57)
    vein = np.abs(np.sin(gx * 0.09 + n * 6.5) * np.cos(gy * 0.07 - n2 * 5.2))
    cap = np.clip(1.0 - vein * 4.4, 0.0, 1.0)
    muscle = np.sin((u - 0.5) * 58.0 + n * 4.5) * 0.5 + 0.5
    wet = np.clip((n2 - 0.58) * 3.8, 0.0, 1.0) * (0.4 + 0.6 * muscle)
    r = 42.0 + n * 78.0 + muscle * 20.0 - cap * 30.0 + wet * 48.0
    g = 5.0 + n * 10.0 - cap * 4.0 + wet * 14.0
    b = 6.0 + n * 10.0 - cap * 3.0 + wet * 16.0
    # Subtle bruised necrotic darkening around oval silhouette & temples
    oval = np.hypot((u - 0.5) / 0.46, (v - 0.50) / 0.52)
    vig = np.clip(1.0 - np.maximum(0.0, oval - 0.36) * 1.50, 0.0, 1.0)
    r *= (0.12 + 0.88 * vig); g *= (0.09 + 0.91 * vig); b *= (0.12 + 0.88 * vig)
    # Realistic fine horizontal skin wrinkles + glabella frown
    wr = np.exp(-((np.sin(v * 64.0 + n * 2.2)) ** 2) * 12.0) * np.exp(-((u - 0.5) / 0.32) ** 2) * ((v > 0.08) & (v < 0.30))
    r *= (1.0 - 0.48 * wr); g *= (1.0 - 0.56 * wr); b *= (1.0 - 0.52 * wr)
    # Pale bone-tension highlights on gaunt cheekbones & nasal ridge
    cheek_hi = np.exp(-((np.abs(u - 0.5) - 0.29) / 0.09) ** 2) * np.exp(-((v - 0.61) / 0.075) ** 2)
    r += cheek_hi * 62.0; g += cheek_hi * 18.0; b += cheek_hi * 15.0
    # Deep hollowed black-bruised sockets + realistic glistening blood tears!
    for ex, ey in ((0.28, 0.40), (0.72, 0.39)):
        d = np.hypot((u - ex) / 0.21, (v - ey) / 0.20)
        sock = np.clip(1.0 - d, 0.0, 1.0); sock = sock * sock * (3.0 - 2.0 * sock)
        r *= (1.0 - 0.97 * sock); g *= (1.0 - 0.98 * sock); b *= (1.0 - 0.96 * sock)
        for tx_o in (-0.06, -0.01, 0.05, 0.09):
            td = np.abs(u - (ex + tx_o + (n2 - 0.5) * 0.025))
            drip = np.clip(1.0 - td / 0.014, 0.0, 1.0) * ((v > ey + 0.07) & (v < 0.93)) * np.clip(1.0 - (v - ey) * 0.65, 0.0, 1.0)
            r = r * (1.0 - drip * 0.65) + (18.0 + wet * 42.0) * drip
            g *= (1.0 - drip * 0.92); b *= (1.0 - drip * 0.90)
    # Pores/micro-grit & deep mouth shadow
    m_sock = np.clip(1.0 - np.hypot((u - 0.5) / 0.36, (v - 0.89) / 0.24), 0.0, 1.0)
    r *= (1.0 - 0.95 * m_sock); g *= (1.0 - 0.96 * m_sock); b *= (1.0 - 0.96 * m_sock)
    grit = 0.90 + 0.16 * n3
    put_tile(0, 0, r * grit, g * grit, b * grit)

    # (1,0) crimson_face: wet glistening raw flayed skull flesh & branching capillaries
    n = fbm(gx, gy, 23); n2 = fbm(gx * 2.1, gy * 1.4, 47); n3 = vnoise(gx, gy, 2.5, 83)
    vein = np.abs(np.sin(gx * 0.10 + n * 7.2) * np.cos(gy * 0.09 - n2 * 6.0))
    cap = np.clip(1.0 - vein * 4.8, 0.0, 1.0)
    fascia = np.clip((n2 - 0.68) * 5.0, 0.0, 1.0)
    wet = np.clip((fbm(gx * 0.7, gy * 1.5, 91) - 0.56) * 3.2, 0.0, 1.0)
    r = (44.0 + n * 74.0 - cap * 28.0 + fascia * 52.0 + wet * 38.0) * (0.88 + 0.20 * n3)
    g = (5.0 + n * 10.0 - cap * 4.0 + fascia * 22.0 + wet * 10.0) * (0.88 + 0.20 * n3)
    b = (6.0 + n * 11.0 - cap * 3.0 + fascia * 20.0 + wet * 12.0) * (0.88 + 0.20 * n3)
    put_tile(1, 0, r, g, b)

    # (2,0) socket_dark: bruised necrotic black-purple-crimson orbital hollow
    n = fbm(gx, gy, 37); n2 = vnoise(gx, gy, 4.0, 61)
    put_tile(2, 0, 14.0 + n * 24.0 + n2 * 6.0, 2.0 + n * 4.0, 5.0 + n * 7.0)

    # (3,0) eyeball_sclera: PHOTOREALISTIC wet bloodshot staring human eyeball + glossy corneal glint!
    # Preserves EXACT iconic pale staring wide eye + dark pupil!
    n = fbm(gx, gy, 53); n2 = fbm(gx * 2.5, gy * 2.5, 79)
    dx = (u - 0.5) * 2.0; dy = (v - 0.5) * 2.0
    rad = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    # Branching bloodshot capillaries crawling radially from outer sclera edge!
    v1 = np.abs(np.sin(ang * 14.0 + n * 5.8 + rad * 3.0))
    v2 = np.abs(np.sin(ang * 23.0 - n2 * 6.4 + rad * 5.2))
    cap = (np.clip(1.0 - v1 * 7.0, 0.0, 1.0) * 0.8 + np.clip(1.0 - v2 * 9.0, 0.0, 1.0) * 0.6)
    blood_reach = np.clip((rad - 0.34) / 0.58, 0.0, 1.0) ** 1.15
    blood = np.clip(cap * blood_reach * 1.45, 0.0, 1.0)
    # Natural eyelid ambient occlusion darkening top/outer corners softly
    lid_ao = np.clip((rad - 0.55) / 0.38, 0.0, 1.0) ** 1.55
    top_ao = np.clip((-dy - 0.28) / 0.65, 0.0, 1.0) * 0.45
    sclera = (232.0 - n * 22.0) * (1.0 - 0.78 * lid_ao) * (1.0 - top_ao)
    r = sclera + blood * 55.0
    g = sclera * 0.94 - blood * 145.0
    b = sclera * 0.88 - blood * 148.0
    # Bruised dark iris limbal ring + deep abyssal pupil (slightly asymmetric eerie stare!)
    iris_d = np.hypot(dx + 0.04, dy - 0.02)
    limbal = (iris_d >= 0.27) & (iris_d < 0.35)
    r = np.where(limbal, 48.0 + n * 22.0, r)
    g = np.where(limbal, 14.0 + n * 8.0, g)
    b = np.where(limbal, 14.0 + n * 8.0, b)
    pupil = iris_d < 0.27
    r = np.where(pupil, 2.0, r); g = np.where(pupil, 1.0, g); b = np.where(pupil, 3.0, b)
    # Crisp wet glassy corneal specular pinpoint highlight (makes eyes look ALIVE & terrifying!)
    glint1 = np.exp(-((dx + 0.14) ** 2 + (dy + 0.14) ** 2) / 0.0028)
    glint2 = np.exp(-((dx - 0.10) ** 2 + (dy - 0.10) ** 2) / 0.0009) * 0.55
    glint = np.clip(glint1 + glint2, 0.0, 1.0) * (rad < 0.86)
    r = r * (1.0 - glint) + 250.0 * glint
    g = g * (1.0 - glint) + 248.0 * glint
    b = b * (1.0 - glint) + 244.0 * glint
    # Pitch-black outer crater blend
    outside = rad > 0.92
    r = np.where(outside, 2.0, r); g = np.where(outside, 1.0, g); b = np.where(outside, 2.0, b)
    put_tile(3, 0, r, g, b)

    # (0,1) void_black
    put_tile(0, 1, np.full_like(u, 2.0), np.full_like(u, 1.0), np.full_like(u, 2.0))

    # (1,1) exposed_bone: realistic cracked porous decayed marrow ivory + dried blood stains
    n = fbm(gx, gy, 67); n2 = vnoise(gx, gy, 2.2, 103); n3 = fbm(gx * 0.6, gy * 2.2, 113)
    crack = np.clip(1.0 - np.abs(np.sin(gx * 0.06 + n * 8.0) - np.cos(gy * 0.08 - n * 6.0)) * 9.0, 0.0, 1.0) * 0.55
    stain = np.clip((0.40 - n) * 2.5, 0.0, 1.0)
    end_ao = np.clip((np.abs(u - 0.5) - 0.30) * 2.2, 0.0, 1.0) * 0.35
    base = (158.0 + n * 42.0 - n2 * 18.0 + (n3 - 0.5) * 20.0) * (1.0 - end_ao) * (1.0 - crack * 0.65)
    put_tile(1, 1, base - stain * 58.0, base * 0.87 - stain * 98.0, base * 0.74 - stain * 92.0)

    # (2,1) body_flesh: realistic livor-mortis organic flayed muscle (softer organic bundles, no corduroy stripes!)
    n = fbm(gx, gy, 97); n2 = fbm(gx * 1.6, gy * 0.48, 131); n3 = vnoise(gx, gy, 3.4, 151)
    bundle = np.sin(u * 18.0 + n * 2.8) * 0.5 + 0.5
    fiber = np.sin(u * 56.0 + n * 4.2) * 0.5 + 0.5
    crevice = np.clip((0.22 - bundle) * 2.2, 0.0, 1.0)
    tendon = np.clip((bundle - 0.84) * 3.0, 0.0, 1.0) * np.clip(n2 * 1.25, 0.0, 1.0)
    bruise = np.clip((n - 0.52) * 2.6, 0.0, 1.0)
    wet = np.clip((n2 - 0.66) * 3.8, 0.0, 1.0) * (0.4 + 0.6 * bundle)
    joint_ao = np.clip((np.abs(v - 0.5) - 0.36) * 1.8, 0.0, 1.0)
    r = (70.0 + n * 42.0 + bundle * 15.0 + fiber * 6.0 + tendon * 22.0 - bruise * 18.0 - crevice * 15.0 - joint_ao * 12.0 + wet * 32.0) * (0.88 + 0.20 * n3)
    g = (17.0 + n * 14.0 + bundle * 5.0 + fiber * 2.0 + tendon * 14.0 - bruise * 9.0 - crevice * 6.0 - joint_ao * 5.0 + wet * 9.0) * (0.88 + 0.20 * n3)
    b = (19.0 + n * 13.0 + bundle * 4.0 + fiber * 2.0 + tendon * 12.0 + bruise * 4.0 - crevice * 6.0 - joint_ao * 4.0 + wet * 10.0) * (0.88 + 0.20 * n3)
    put_tile(2, 1, r, g, b)

    # (3,1) rotting_core: dark wet arterial torn visceral tissue
    n = fbm(gx, gy, 163); n2 = fbm(gx * 2.0, gy * 2.0, 179)
    wet = np.clip((n2 - 0.62) * 3.6, 0.0, 1.0)
    clot = np.clip((0.38 - n) * 3.2, 0.0, 1.0)
    put_tile(3, 1, 56.0 + n * 46.0 - clot * 32.0 + wet * 48.0, 5.0 + n * 9.0 + wet * 10.0, 6.0 + n * 9.0 + wet * 12.0)

    # (0,2) bloody_claws: obsidian keratin fading into glossy crusted wet blood tips
    n = fbm(gx, gy, 191); tip = np.clip((v - 0.30) / 0.70, 0.0, 1.0)
    gloss = np.clip(np.sin(u * 20.0 + n * 3.0) * 0.5 + 0.5, 0.0, 1.0) * tip
    put_tile(0, 2, 24.0 + n * 16.0 + tip * 92.0 + gloss * 42.0, 8.0 + n * 7.0 - tip * 5.0 + gloss * 8.0, 9.0 + n * 7.0 - tip * 5.0 + gloss * 8.0)

    # (1,2) stained_teeth: bloody gumline -> translucent yellowed enamel -> razor ivory tip
    n = fbm(gx, gy, 211); crack = np.clip(1.0 - np.abs(np.sin(u * 38.0 + n * 2.0)) * 9.0, 0.0, 1.0) * 0.3
    r = (118.0 + v * 98.0 - n * 22.0) * (1.0 - crack)
    g = (32.0 + (v ** 0.78) * 168.0 - n * 28.0) * (1.0 - crack)
    b = (26.0 + (v ** 0.85) * 140.0 - n * 24.0) * (1.0 - crack)
    put_tile(1, 2, r, g, b)

    # (2,2) jaw_front: stretched torn crimson chin skin + glistening blood drip streaks
    n = fbm(gx, gy, 227); n2 = vnoise(gx, gy, 5.0, 241)
    drip = np.clip(1.0 - np.abs(np.sin(u * 24.0 + n * 3.4)) * 2.8, 0.0, 1.0) * (1.0 - v * 0.55)
    wet = np.clip((n2 - 0.65) * 4.0, 0.0, 1.0) * drip
    put_tile(2, 2, 42.0 + n * 64.0 - drip * 22.0 + wet * 48.0, 4.0 + n * 9.0 - drip * 4.0 + wet * 8.0, 5.0 + n * 8.0 - drip * 4.0 + wet * 10.0)

    # (3,2) cheek_sinew: shredded wet crimson muscle fibers + pale fascia
    n = fbm(gx, gy, 251); strand = np.abs(np.sin(u * 36.0 + n * 2.2))
    gloss = np.clip((strand - 0.78) * 5.0, 0.0, 1.0)
    put_tile(3, 2, 38.0 + strand * 84.0 + n * 20.0 + gloss * 45.0, 4.0 + strand * 12.0 + gloss * 18.0, 4.0 + strand * 10.0 + gloss * 16.0)

    # (0,3) dark_flesh: deep bruised maroon-necrotic muscle hollows & intercostals for anatomical depth
    n = fbm(gx, gy, 277); n2 = fbm(gx * 2.2, gy * 0.65, 293)
    cap = np.clip(1.0 - np.abs(np.sin(gx * 0.05 + n * 5.0)) * 7.0, 0.0, 1.0) * 0.6
    wet = np.clip((n2 - 0.66) * 3.8, 0.0, 1.0)
    put_tile(0, 3, 30.0 + n * 34.0 - cap * 16.0 + wet * 26.0, 8.0 + n * 10.0 + wet * 6.0, 11.0 + n * 12.0 + wet * 8.0)

    # (1,3) pale_tendon: taut glistening pinkish-ivory tendons & ligaments over dark fascia
    n = fbm(gx, gy, 307); ridge = np.sin(u * 20.0 + n * 1.4) * 0.5 + 0.5
    sheen = np.clip((ridge - 0.65) * 3.2, 0.0, 1.0)
    put_tile(1, 3, 98.0 + ridge * 58.0 + sheen * 28.0 - n * 22.0, 62.0 + ridge * 46.0 + sheen * 24.0 - n * 18.0, 58.0 + ridge * 42.0 + sheen * 22.0 - n * 16.0)

    write_png_rgba(out_path, W, H, atlas.tobytes())

# ============================================================
# 2. FIRST-PERSON VHS OVERLAY & CURSED BOOK ICON
# ============================================================
def generate_vhs_overlay_png(out_path):
    W, H = 640, 360
    buf = bytearray(W * H * 4)

    def put_px(x, y, r, g, b, a):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 4
            sa, da = a / 255.0, buf[i + 3] / 255.0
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

    for y in range(H):
        ny = (y / (H - 1.0)) * 2.0 - 1.0
        scan = 26 if (y % 3 == 0) else 0
        for x in range(W):
            nx = (x / (W - 1.0)) * 2.0 - 1.0
            rad = math.hypot(nx * 0.92, ny * 1.05)
            vig = max(0.0, min(1.0, (rad - 0.42) / 0.78))
            base_a = min(235, 30 + scan + int((vig * vig) * 198.0))
            i = (y * W + x) * 4
            buf[i] = 5; buf[i + 1] = 8; buf[i + 2] = 9; buf[i + 3] = base_a

    fill_rect(0, 292, W, 300, 210, 224, 220, 26)
    fill_rect(0, 294, W, 296, 12, 16, 20, 44)
    fill_rect(64, 84, 310, 86, 255, 32, 48, 34)
    fill_rect(68, 84, 314, 86, 32, 240, 255, 34)
    fill_rect(260, 226, 590, 227, 242, 248, 246, 46)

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

    FONT = {
        'C': ["01110","10001","10000","10000","10000","10001","01110"],
        'D': ["11110","10001","10001","10001","10001","10001","11110"],
        'E': ["11111","10000","10000","11110","10000","10000","11111"],
        'H': ["10001","10001","10001","11111","10001","10001","10001"],
        'P': ["11110","10001","10001","11110","10000","10000","10000"],
        'R': ["11110","10001","10001","11110","10100","10010","10001"],
        'S': ["01111","10000","10000","01110","00001","00001","11110"],
        'V': ["10001","10001","10001","10001","10001","01010","00100"],
        '1': ["00100","01100","00100","00100","00100","00100","01110"],
        '2': ["01110","10001","00001","00110","01000","10000","11111"],
        '6': ["01110","10000","11110","10001","10001","10001","01110"],
        '9': ["01110","10001","10001","01111","00001","00010","01100"],
        ' ': ["00000","00000","00000","00000","00000","00000","00000"],
    }

    def draw_text(txt, x0, y0, scale, color):
        cx = x0
        for ch in txt:
            for gy, row in enumerate(FONT.get(ch, FONT[' '])):
                for gx, bit in enumerate(row):
                    if bit == '1':
                        fill_rect(cx + gx * scale + 1, y0 + gy * scale + 1, cx + (gx + 1) * scale + 1, y0 + (gy + 1) * scale + 1, 0, 0, 0, 150)
                        fill_rect(cx + gx * scale, y0 + gy * scale, cx + (gx + 1) * scale, y0 + (gy + 1) * scale, *color)
            cx += 6 * scale

    fill_rect(pad + 10, pad + 11, pad + 20, pad + 21, 232, 26, 26, 235)
    draw_text("REC", pad + 26, pad + 10, 2, (236, 240, 238, 220))
    draw_text("SP  VHS", W - pad - 92, pad + 10, 2, (230, 236, 234, 200))
    draw_text("DEC 21 1996", pad + 10, H - pad - 18, 2, (220, 228, 226, 175))
    write_png_rgba(out_path, W, H, buf)

def generate_iseeyou_book_icon(out_path):
    W, H = 16, 16
    buf = bytearray(W * H * 4)
    def px(x, y, r, g, b, a=255):
        i = (y * W + x) * 4
        buf[i] = r; buf[i + 1] = g; buf[i + 2] = b; buf[i + 3] = a
    for y in range(2, 15):
        for x in range(3, 14):
            if x == 3 or x == 13 or y == 2 or y == 14: px(x, y, 22, 8, 8)
            elif y == 13 and 5 <= x <= 12: px(x, y, 180, 162, 140)
            elif x == 4: px(x, y, 42, 10, 10)
            else: px(x, y, 66, 14, 14)
    for (bx, by) in [(7, 6), (8, 6), (9, 6), (6, 7), (10, 7), (7, 8), (8, 8), (9, 8)]: px(bx, by, 185, 16, 16)
    px(8, 7, 10, 2, 2); px(7, 7, 220, 210, 200); px(9, 7, 220, 210, 200)
    px(11, 10, 140, 10, 10); px(11, 11, 110, 8, 8)
    write_png_rgba(out_path, W, H, buf)

# ============================================================
# 3. RE-SCULPTED TERRIFYING 3D BEDROCK GEOMETRY (512x512 atlas!)
# Gaunt elongated skull, deep hollowed blackened eye sockets, sunken bloodshot
# staring eyes with uneven abyssal pupils, jagged uneven needle fangs,
# stretched bloody cheek sinews, fused elbow/knee/pelvis joints!
# ============================================================
def cube(cx, cy, cz, sx, sy, sz, tile, rot=None, front_tile=None, raw_rot=False):
    c = {
        "origin": [round(cx - sx * 0.5, 3), round(cy - sy * 0.5, 3), round(cz - sz * 0.5, 3)],
        "size":   [round(sx, 3), round(sy, 3), round(sz, 3)],
        "uv":     per_face_uv(tile, front_tile=front_tile),
    }
    if rot is not None:
        c["pivot"] = [round(cx, 3), round(cy, 3), round(cz, 3)]
        if raw_rot:
            c["rotation"] = [round(r, 2) for r in rot]
        else:
            # Convert intuitive right-handed Euler (rx, ry, rz) -> Bedrock rotation [-rx, -ry, rz]!
            c["rotation"] = [round(-rot[0], 2), round(-rot[1], 2), round(rot[2], 2)]
    return c

def _rot_mat_bed(rx_d, ry_d, rz_d):
    rx, ry, rz = math.radians(-rx_d), math.radians(-ry_d), math.radians(rz_d)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    return (
        (cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
        (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
        (-sy,     cy * sx,                cy * cx),
    )

def _mat_mul3(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))

def _bedrock_euler_from_mat(R):
    sy = max(-1.0, min(1.0, -R[2][0]))
    ry = math.asin(sy)
    cy = math.cos(ry)
    if abs(cy) > 1e-5:
        rx = math.atan2(R[2][1], R[2][2])
        rz = math.atan2(R[1][0], R[0][0])
    else:
        rx = math.atan2(-R[1][2], R[1][1])
        rz = 0.0
    return [-math.degrees(rx), -math.degrees(ry), math.degrees(rz)]

def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

def _norm(v):
    l = math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2])
    return (v[0]/l, v[1]/l, v[2]/l) if l > 1e-6 else (0.0, -1.0, 0.0)

def _seg_basis(p0, p1):
    """Twist-free orthonormal Bedrock matrix where local -Y points along p0->p1."""
    d = _norm((p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]))
    ref = (0.0, 0.0, -1.0) if abs(d[2]) < 0.88 else (1.0, 0.0, 0.0)
    right = _norm(_cross(d, ref))
    fwd = _norm(_cross(right, d))
    R = (
        (right[0], -d[0], -fwd[0]),
        (right[1], -d[1], -fwd[1]),
        (right[2], -d[2], -fwd[2]),
    )
    return R, right, d, fwd

def rounded_cube(cx, cy, cz, sx, sy, sz, tile, axis="y", rot=None):
    """Add an octagonal chamfered bevel (0° + 45° rotated inner core) keeping exact silhouette."""
    out = [cube(cx, cy, cz, sx, sy, sz, tile, rot=rot)]
    if axis == "y":
        out.append(cube(cx, cy, cz, sx * 0.88, sy * 0.96, sz * 0.88, tile, rot=[rot[0], rot[1] + 45, rot[2]] if rot else [0, 45, 0]))
    elif axis == "z":
        out.append(cube(cx, cy, cz, sx * 0.88, sy * 0.88, sz * 0.96, tile, rot=[rot[0], rot[1], rot[2] + 45] if rot else [0, 0, 45]))
    elif axis == "x":
        out.append(cube(cx, cy, cz, sx * 0.96, sy * 0.88, sz * 0.88, tile, rot=[rot[0] + 45, rot[1], rot[2]] if rot else [45, 0, 0]))
    return out

def joint_cube(p0, p1, w, d, tile, rounded=False):
    """Build a twist-free 3D segment (optionally clean 8-sided cylinder!) flush from p0 to p1."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    cx, cy, cz = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5
    if length < 1e-4:
        return [cube(cx, cy, cz, w, 1.0, d, tile)] if rounded else cube(cx, cy, cz, w, 1.0, d, tile)
    R_base, _, _, _ = _seg_basis(p0, p1)
    e0 = _bedrock_euler_from_mat(R_base)
    base = cube(cx, cy, cz, w, length + 0.65, d, tile, rot=e0, raw_rot=True)
    if not rounded:
        return base
    e45 = _bedrock_euler_from_mat(_mat_mul3(R_base, _rot_mat_bed(0.0, -45.0, 0.0)))
    bev = cube(cx, cy, cz, w * 0.89, length + 0.58, d * 0.89, tile, rot=e45, raw_rot=True)
    return [base, bev]

def loft_limb(p0, p1, stations):
    """Multi-ring tapered organic muscle loft! Twist-free 8-sided cross-sections along p0->p1.
    stations: list of (t, w, d, fwd_off, tile) where t in [0..1] along p0->p1."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    R_base, _, _, fwd = _seg_basis(p0, p1)
    e0 = _bedrock_euler_from_mat(R_base)
    e45 = _bedrock_euler_from_mat(_mat_mul3(R_base, _rot_mat_bed(0.0, -45.0, 0.0)))
    out = []
    n = len(stations)
    for i, (t, w, d, z_off, tile) in enumerate(stations):
        t_prev = 0.0 if i == 0 else (stations[i - 1][0] + t) * 0.5
        t_next = 1.0 if i == n - 1 else (t + stations[i + 1][0]) * 0.5
        span = max(1.4, (t_next - t_prev) * length + 1.05)
        tm = (t_prev + t_next) * 0.5
        cx = p0[0] + dx * tm + fwd[0] * z_off
        cy = p0[1] + dy * tm + fwd[1] * z_off
        cz = p0[2] + dz * tm + fwd[2] * z_off
        out.append(cube(cx, cy, cz, w, span, d, tile, rot=e0, raw_rot=True))
        out.append(cube(cx, cy, cz, w * 0.88, span * 0.94, d * 0.88, tile, rot=e45, raw_rot=True))
    return out

def needle_fang(fx, fy, fz, flen, root_w, direction_y, rz_deg):
    """Two-stage razor-sharp straight tapered fang (dark bloody root -> needle-thin pale ivory spike!)."""
    mid_y = fy + direction_y * flen * 0.30
    tip_y = fy + direction_y * flen * 0.76
    dx_tip = -math.sin(math.radians(rz_deg)) * direction_y * flen * 0.42
    dx_mid = -math.sin(math.radians(rz_deg)) * direction_y * flen * 0.13
    rx_t = -4 if direction_y < 0 else 4
    return [
        cube(fx + dx_mid, mid_y, fz, root_w, flen * 0.56, root_w, "stained_teeth", rot=[rx_t, 0, rz_deg]),
        cube(fx + dx_tip, tip_y, fz - 0.02,
             max(0.08, root_w * 0.45), flen * 0.50, max(0.08, root_w * 0.45), "exposed_bone", rot=[rx_t, 0, rz_deg]),
    ]

def round_eyeball(cx, cy, cz, diam, depth):
    """Exact same pale bloodshot staring eye with black void pupil & wet glint — smooth octagonal orb!"""
    return [
        cube(cx, cy, cz + depth * 0.24, diam * 1.24, diam * 1.22, depth * 0.85, "void_black"),
        cube(cx, cy, cz + depth * 0.26, diam * 1.18, diam * 1.16, depth * 0.82, "void_black", rot=[0, 0, 45]),
        cube(cx, cy, cz, diam, diam * 0.96, depth, "eyeball_sclera"),
        cube(cx, cy, cz + 0.03, diam * 0.88, diam * 0.88, depth * 0.92, "eyeball_sclera", rot=[0, 0, 45]),
    ]

def build_stalker_geo():
    """Organically sculpted, muscular-emaciated 3-player-tall flayed horror predator (ZERO glued sticks!)."""
    S = 16.0
    def pt(bx, by, bz):
        return [round(bx * S, 3), round(bz * S, 3), round(by * S, 3)]

    bones = []
    bones.append({"name": "root", "pivot": [0, 0, 0]})

    # ============================================================
    # PELVIS: broad sculpted hip girdle, glutes & exposed iliac crest ridges
    # ============================================================
    pelvis_cubes = []
    pelvis_cubes += rounded_cube(0.0, 45.2, 0.7, 8.8, 6.2, 5.2, "body_flesh", axis="y")
    pelvis_cubes += rounded_cube(0.0, 42.6, 0.5, 6.8, 3.8, 4.4, "dark_flesh", axis="y")  # solid groin bridge
    for side in (-1, 1):
        pelvis_cubes += rounded_cube(side * 4.1, 44.6, 0.2, 4.2, 5.8, 4.8, "body_flesh", axis="y", rot=[0, 0, -side * 12])
        pelvis_cubes += rounded_cube(side * 2.5, 44.0, 2.3, 3.8, 4.8, 2.8, "body_flesh", axis="y", rot=[8, -side * 10, 0])  # glute mass
        pelvis_cubes.append(cube(side * 3.8, 46.8, -1.65, 3.4, 1.15, 1.10, "exposed_bone", rot=[6, side * 22, -side * 14]))  # iliac crest
    bones.append({"name": "pelvis", "parent": "root", "pivot": [0.0, 44.0, 0.4], "cubes": pelvis_cubes})

    # ============================================================
    # SPINE 01 (ABDOMEN): gaunt sucked-in hourglass belly, obliques & lumbar spine
    # ============================================================
    s1_cubes = []
    s1_cubes += rounded_cube(0.0, 51.6, 1.25, 6.6, 7.6, 4.4, "dark_flesh", axis="y")
    s1_cubes += rounded_cube(0.0, 51.8, 1.85, 5.6, 7.8, 3.8, "body_flesh", axis="y")
    for side in (-1, 1):
        s1_cubes += rounded_cube(side * 2.85, 51.8, 0.9, 2.6, 7.8, 4.0, "body_flesh", axis="y", rot=[0, 0, side * 6])  # obliques
        s1_cubes.append(cube(side * 1.15, 51.6, -1.15, 1.15, 7.2, 0.95, "pale_tendon", rot=[4, side * 6, 0]))  # taut rectus cord
    for y_m in (48.0, 50.8, 53.6):
        s1_cubes.append(cube(0.0, y_m, 3.2, 0.95, 1.05, 1.65, "exposed_bone", rot=[-16, 0, 0]))
    bones.append({"name": "spine_01", "parent": "pelvis", "pivot": [0.0, 48.4, 0.9], "cubes": s1_cubes})

    # ============================================================
    # SPINE 02 (LOWER RIBCAGE): flaring muscular rib barrel + hugging curved ribs!
    # ============================================================
    s2_cubes = []
    s2_cubes += rounded_cube(0.0, 58.2, 1.4, 9.2, 7.4, 5.8, "dark_flesh", axis="y")
    s2_cubes += rounded_cube(0.0, 58.0, 0.6, 7.8, 6.6, 5.0, "rotting_core", axis="y")
    for side in (-1, 1):
        s2_cubes += rounded_cube(side * 3.1, 58.2, 2.8, 3.4, 7.8, 2.8, "body_flesh", axis="y", rot=[4, -side * 12, -side * 6])  # erectors/lats
    for y_m in (56.2, 59.0):
        s2_cubes.append(cube(0.0, y_m, 4.1, 1.0, 1.1, 1.8, "exposed_bone", rot=[-14, 0, 0]))
    for rib_y, wx in ((56.0, 4.4), (58.2, 5.1), (60.4, 5.7)):
        for side in (-1, 1):
            s2_cubes.append(cube(side * wx * 0.56, rib_y + 0.3, 2.75, wx * 0.96, 0.85, 0.95, "exposed_bone", rot=[0, -side * 22, 0]))
            s2_cubes.append(cube(side * wx * 0.98, rib_y - 0.1, 0.65, 0.95, 0.88, 3.8, "exposed_bone", rot=[8, 0, 0]))
            s2_cubes.append(cube(side * wx * 0.62, rib_y - 0.7, -1.75, wx * 0.72, 0.82, 0.92, "exposed_bone", rot=[0, side * 24, 0]))
    bones.append({"name": "spine_02", "parent": "spine_01", "pivot": [0.0, 55.0, 1.4], "cubes": s2_cubes})

    # ============================================================
    # CHEST (UPPER THORAX): hunched muscular barrel chest, torn pectorals,
    # curved hugging ribcage, visceral sternum hollow, broad trapezius & scapulae!
    # ============================================================
    ch_cubes = []
    ch_cubes += rounded_cube(0.0, 66.8, 1.4, 11.4, 12.2, 7.2, "dark_flesh", axis="y")
    ch_cubes += rounded_cube(0.0, 66.6, 0.0, 8.6, 10.6, 5.8, "rotting_core", axis="y")
    # Hunched muscular trapezius slope fusing chest seamlessly up into neck
    ch_cubes += rounded_cube(0.0, 72.1, 1.35, 8.8, 4.6, 5.4, "body_flesh", axis="y", rot=[18, 0, 0])
    # Sculpted curved bone sternum sitting slightly proud over dark visceral chest hollow
    ch_cubes.append(cube(0.0, 67.2, -3.55, 1.65, 10.2, 1.05, "exposed_bone", rot=[5, 0, 0]))
    for y_m in (62.2, 65.2, 68.2, 71.0):
        ch_cubes.append(cube(0.0, y_m, 4.95, 1.05, 1.15, 2.0, "exposed_bone", rot=[-14, 0, 0]))
    # 4 pairs of thick curved hugging ribs wrapping tightly into the intercostal flesh
    for idx, (rib_y, wx, zf) in enumerate(((62.8, 5.85, -2.5), (65.0, 6.25, -2.8), (67.2, 6.45, -3.0), (69.4, 6.05, -2.7))):
        for side in (-1, 1):
            broken = (idx == 0 and side == 1)
            ch_cubes.append(cube(side * wx * 0.56, rib_y + 0.35, 3.0, wx * 0.96, 0.92, 1.0, "exposed_bone", rot=[0, -side * 18, 0]))
            ch_cubes.append(cube(side * wx * 0.98, rib_y - 0.1, 0.25, 1.02, 0.96, 5.2, "exposed_bone", rot=[9, 0, 0]))
            if not broken:
                ch_cubes.append(cube(side * wx * 0.56, rib_y - 0.65, zf, wx * 0.90, 0.88, 0.96, "exposed_bone", rot=[0, side * 18, 0]))
            else:
                ch_cubes.append(cube(side * wx * 0.72, rib_y - 0.8, zf + 0.45, wx * 0.46, 0.82, 0.88, "exposed_bone", rot=[0, side * 26, -16]))
    for side in (-1, 1):
        # Broad sculpted torn pectoral plate angled snugly around upper ribcage (no floating boxes!)
        ch_cubes += rounded_cube(side * 3.95, 69.2, -1.95, 5.1, 4.1, 2.5, "body_flesh", axis="y", rot=[14, -side * 22, -side * 14])
        # Broad sculpted dorsal latissimus muscle sweeping cleanly across back around spine groove
        ch_cubes += rounded_cube(side * 3.45, 66.4, 2.95, 5.2, 11.2, 3.5, "body_flesh", axis="y", rot=[4, -side * 10, side * 8])
        # Curved clavicle collarbones tucked flush above pectorals
        ch_cubes.append(cube(side * 4.5, 72.1, -1.65, 6.8, 1.05, 1.12, "exposed_bone", rot=[4, side * 15, -side * 10]))
        # Smooth sloped muscular shoulder/deltoid dome (NO square corner ledges!)
        ch_cubes += rounded_cube(side * 7.6, 70.1, 0.15, 4.4, 4.8, 4.5, "body_flesh", axis="y", rot=[0, 0, -side * 18])
        # Cleanly seated protruding bony scapulae on hunched back (zero z-clipping!)
        ch_cubes.append(cube(side * 4.05, 68.4, 4.78, 2.45, 4.7, 0.68, "exposed_bone", rot=[4, -side * 14, side * 10]))
        # Wet torn fascia/tendon strands bridging pectorals to sternum
        ch_cubes.append(cube(side * 2.0, 66.6, -3.4, 0.34, 6.4, 0.32, "cheek_sinew", rot=[6, 0, side * 14]))
        ch_cubes.append(cube(side * 1.45, 65.4, -3.25, 0.28, 4.8, 0.26, "pale_tendon", rot=[4, 0, side * 20]))
    bones.append({"name": "chest", "parent": "spine_02", "pivot": [0.0, 61.2, 2.2], "cubes": ch_cubes})

    # ============================================================
    # NECK: thick forward-hunched muscular column + taut tendons & trachea
    # ============================================================
    neck_cubes = []
    neck_cubes += loft_limb((0.0, 72.2, 1.2), (0.0, 78.6, -1.4), [
        (0.00, 4.2, 4.4, 0.0, "body_flesh"),
        (0.42, 3.6, 3.9, 0.0, "body_flesh"),
        (0.82, 3.3, 3.5, 0.0, "dark_flesh"),
        (1.00, 3.5, 3.7, 0.0, "body_flesh"),
    ])
    for side in (-1, 1):
        neck_cubes.append(joint_cube((side * 1.55, 72.2, -1.1), (side * 1.25, 78.4, -2.5), 0.72, 0.72, "pale_tendon"))
    neck_cubes.append(joint_cube((0.0, 72.6, -1.2), (0.0, 77.6, -2.8), 1.05, 0.85, "cheek_sinew"))
    bones.append({"name": "neck", "parent": "chest", "pivot": [0.0, 72.4, 0.9], "cubes": neck_cubes})

    # ============================================================
    # COHESIVE TERRIFYING FLAYED SKULL (same iconic bloodshot pale staring eyes
    # + wet corneal glint + gaping abyssal grin + razor needle fangs!)
    # Smooth ovoid cranium, continuous brow, masseter jaw walls — NO Lego steps or floating twigs!
    # ============================================================
    head_cubes = [
        # Seamless rounded ovoid cranial vault (uniform crimson_face — NO black horizontal band across forehead!)
        cube(0.0, 82.8, -1.7, 6.0, 6.0, 6.0, "crimson_face"),
        cube(0.0, 82.8, -1.7, 5.2, 5.8, 5.2, "crimson_face", rot=[0, 45, 0]),
        cube(0.0, 82.8, -1.7, 5.6, 5.2, 5.6, "crimson_face", rot=[45, 0, 0]),
        cube(0.0, 85.4, -1.5, 5.0, 2.2, 5.0, "crimson_face", rot=[6, 0, 0]),
        cube(0.0, 85.4, -1.5, 4.4, 2.0, 4.4, "crimson_face", rot=[6, 45, 0]),
        cube(0.0, 86.2, -1.4, 3.8, 1.4, 4.0, "crimson_face", rot=[8, 0, 0]),
        # Smooth continuous sculpted rear occiput fusing down into neck
        cube(0.0, 80.6, 0.35, 4.8, 5.0, 2.8, "dark_flesh", rot=[-8, 0, 0]),
        # Continuous heavy furrowed brow ridge (melts straight into cranium, NO hovering bricks!)
        cube(0.0, 84.15, -4.55, 5.2, 1.05, 1.35, "crimson_face", rot=[12, 0, 0]),
        cube(-1.75, 84.08, -4.62, 2.2, 0.92, 1.25, "crimson_face", rot=[12, 14, 9]),
        cube( 1.75, 84.08, -4.62, 2.2, 0.92, 1.25, "crimson_face", rot=[12, -14, -9]),
        cube( 0.00, 83.90, -4.85, 1.25, 0.90, 1.00, "socket_dark"),
        # Deep hollow black orbital backing
        cube(-1.50, 82.28, -4.95, 2.55, 2.75, 1.15, "void_black"),
        cube( 1.50, 82.34, -4.95, 2.55, 2.68, 1.15, "void_black"),
        # Smooth sculpted zygomatic cheekbones & continuous temple-to-jaw flayed side walls (NO floating holes!)
        cube(-2.65, 80.90, -3.35, 1.55, 4.4, 3.2, "crimson_face", rot=[0, 12, -6]),
        cube( 2.65, 80.90, -3.35, 1.55, 4.4, 3.2, "crimson_face", rot=[0, -12, 6]),
        cube(-2.22, 80.78, -4.40, 1.25, 1.15, 2.0, "crimson_face", rot=[0, 20, -10]),
        cube( 2.22, 80.78, -4.40, 1.25, 1.15, 2.0, "crimson_face", rot=[0, -20, 10]),
        # Thin gaunt drooping hooked nose bridge & deep recessed nostrils
        cube(0.0, 81.48, -5.42, 0.80, 2.35, 1.18, "crimson_face", rot=[12, 0, 0]),
        cube(0.0, 80.18, -5.66, 0.98, 0.88, 1.02, "crimson_face", rot=[-14, 0, 0]),
        cube(-0.32, 79.88, -5.50, 0.30, 0.34, 0.40, "void_black"),
        cube( 0.32, 79.88, -5.50, 0.30, 0.34, 0.40, "void_black"),
        # Continuous stretched torn crimson upper gum/lip arch (NO detached mustache bars!)
        cube( 0.00, 79.22, -5.08, 2.85, 0.72, 1.25, "jaw_front"),
        cube(-1.82, 79.46, -4.68, 1.75, 0.76, 1.25, "jaw_front", rot=[0, 20, 14]),
        cube( 1.82, 79.46, -4.68, 1.75, 0.76, 1.25, "jaw_front", rot=[0, -20, -14]),
        # Deep pitch-black hollow abyssal mouth/throat cavern
        cube(0.0, 77.5, -2.55, 4.7, 5.4, 3.6, "void_black"),
    ]
    # Exact same iconic pale bloodshot staring wide eyes + dark pupil + wet corneal glint!
    head_cubes += round_eyeball(-1.46, 82.28, -5.52, 1.76, 0.58)
    head_cubes += round_eyeball( 1.46, 82.34, -5.52, 1.70, 0.58)
    # Seamless dark bruised orbital lids framing the rounded orbs
    head_cubes += [
        cube(-1.46, 83.38, -5.36, 2.38, 0.42, 0.56, "socket_dark", rot=[0, 0, 8]),
        cube( 1.46, 83.44, -5.36, 2.38, 0.42, 0.56, "socket_dark", rot=[0, 0, -8]),
        cube(-1.46, 81.20, -5.38, 2.25, 0.36, 0.52, "socket_dark", rot=[0, 0, -6]),
        cube( 1.46, 81.28, -5.38, 2.25, 0.36, 0.52, "socket_dark", rot=[0, 0,  6]),
    ]
    # Dense razor-sharp curved upper fang row rooted cleanly in crimson gum ridge
    for fx, fy, fz, flen, rw, rz in (
        (-2.12, 79.44, -4.52, 1.05, 0.22, 11), (-1.68, 79.16, -4.84, 1.56, 0.25, 6),
        (-1.24, 79.00, -5.06, 0.94, 0.19, -2), (-0.82, 78.92, -5.18, 1.38, 0.22, 2),
        (-0.42, 78.88, -5.24, 0.92, 0.18, -3), ( 0.00, 78.86, -5.26, 1.48, 0.23, 2),
        ( 0.42, 78.88, -5.24, 0.90, 0.18, -4), ( 0.82, 78.92, -5.18, 1.40, 0.22, -3),
        ( 1.24, 79.00, -5.06, 0.96, 0.19,  2), ( 1.68, 79.16, -4.84, 1.60, 0.25, -7),
        ( 2.12, 79.44, -4.52, 1.04, 0.22, -11),
    ):
        head_cubes += needle_fang(fx, fy, fz, flen, rw, -1.0, rz)
    bones.append({"name": "head", "parent": "neck", "pivot": [0.0, 78.4, -1.6], "cubes": head_cubes})

    # SEPARATE ARTICULATED SOLID SCULPTED LOWER JAW + torn cheek sinews + upward razor spikes!
    jaw_cubes = [
        # Solid curved mandible sides seamlessly meeting upper cheekbones/masseters
        cube(-2.24, 78.1, -3.62, 1.38, 4.5, 2.55, "jaw_front", rot=[-6, 12, 10]),
        cube( 2.24, 78.1, -3.62, 1.38, 4.5, 2.55, "jaw_front", rot=[-6, -12, -10]),
        cube(-1.58, 75.5, -4.55, 1.18, 3.0, 1.85, "jaw_front", rot=[-14, 18, 22]),
        cube( 1.58, 75.5, -4.55, 1.18, 3.0, 1.85, "jaw_front", rot=[-14, -18, -22]),
        cube( 0.00, 74.35, -5.12, 2.95, 1.55, 1.72, "jaw_front"),
        cube( 0.00, 74.35, -5.12, 2.25, 1.32, 1.48, "jaw_front", rot=[0, 0, 45]),
        # Continuous jaw underside closing gap back into neck
        cube( 0.00, 75.2, -3.15, 3.8, 2.1, 3.0, "dark_flesh"),
        # Wet torn arterial crimson sinew strings stretching inside mouth corners!
        cube(-1.92, 77.7, -4.58, 0.24, 4.2, 0.26, "cheek_sinew", rot=[-4, 0, 6]),
        cube(-1.60, 77.5, -4.68, 0.16, 3.8, 0.18, "cheek_sinew", rot=[-6, 0, 11]),
        cube( 1.92, 77.7, -4.58, 0.24, 4.2, 0.26, "cheek_sinew", rot=[-4, 0, -6]),
        cube( 1.60, 77.5, -4.68, 0.16, 3.8, 0.18, "cheek_sinew", rot=[-6, 0, -11]),
        # Subtle short wet blood droplets hugging chin edge (no long rigid sticks!)
        cube(-0.62, 73.52, -5.42, 0.18, 0.42, 0.18, "bloody_claws"),
        cube( 0.44, 73.44, -5.48, 0.16, 0.56, 0.16, "bloody_claws"),
    ]
    for fx, fy, fz, flen, rw, rz in (
        (-1.66, 75.90, -4.52, 1.24, 0.23, 10), (-1.20, 75.60, -4.88, 1.52, 0.24, 5),
        (-0.74, 75.40, -5.08, 1.00, 0.19, -2), (-0.28, 75.34, -5.14, 1.48, 0.23, 2),
        ( 0.20, 75.34, -5.14, 1.02, 0.19, -3), ( 0.66, 75.42, -5.04, 1.50, 0.24, -4),
        ( 1.14, 75.62, -4.84, 1.04, 0.19,  3), ( 1.60, 75.90, -4.52, 1.24, 0.23, -10),
    ):
        jaw_cubes += needle_fang(fx, fy, fz, flen, rw, 1.0, rz)
    bones.append({"name": "jaw", "parent": "head", "pivot": [0.0, 79.4, -2.9], "cubes": jaw_cubes})

    # ============================================================
    # SCULPTED MUSCULAR-GAUNT LONG ARMS & BLOODY CLAWED HANDS
    # (Full deltoid -> bicep/tricep -> elbow -> thick forearm -> tapered wrist!)
    # ============================================================
    for side, pref in ((-1, "L"), (1, "R")):
        sh = (side * 8.3, 69.8, 0.2)
        el = (side * 9.8, 51.4, 1.1)
        wr = (side * 10.2, 31.8, -1.8)
        hd = (side * 10.3, 27.6, -2.6)

        ua_cubes = loft_limb(sh, el, [
            (0.00, 4.10, 4.35, 0.0,   "body_flesh"),  # smooth deltoid shoulder cap
            (0.20, 3.70, 3.95, -0.05, "body_flesh"),  # deltoid->bicep taper
            (0.42, 3.30, 3.60, 0.05,  "body_flesh"),  # bicep/tricep muscle belly
            (0.64, 2.95, 3.25, 0.05,  "body_flesh"),  # lower bicep
            (0.84, 2.68, 2.90, 0.10,  "body_flesh"),  # smooth elbow transition (no black cuff!)
            (1.00, 2.75, 2.95, 0.15,  "body_flesh"),  # rounded elbow capsule
        ])
        # Subtle bony elbow olecranon knob behind elbow joint
        ua_cubes += rounded_cube(el[0], el[1], el[2] + 1.15, 1.30, 1.60, 1.20, "exposed_bone", axis="y")
        bones.append({"name": f"{pref}_upper_arm", "parent": "chest",
                      "pivot": [round(v, 3) for v in sh], "cubes": ua_cubes})

        fa_cubes = loft_limb(el, wr, [
            (0.00, 2.82, 3.00, 0.0,   "body_flesh"),  # elbow overlap
            (0.20, 2.98, 2.98, -0.12, "body_flesh"),  # smooth brachioradialis flexor flare!
            (0.44, 2.68, 2.62, -0.05, "body_flesh"),  # mid forearm taper
            (0.68, 2.34, 2.22, 0.0,   "body_flesh"),  # distal forearm
            (0.86, 2.08, 1.92, 0.0,   "pale_tendon"), # gaunt wrist tendons
            (1.00, 2.08, 1.85, 0.0,   "body_flesh"),  # bony wrist joint
        ])
        bones.append({"name": f"{pref}_forearm", "parent": f"{pref}_upper_arm",
                      "pivot": [round(v, 3) for v in el], "cubes": fa_cubes})

        hand_cubes = loft_limb(wr, hd, [
            (0.00, 2.55, 1.65, 0.0, "body_flesh"),
            (0.55, 3.15, 1.70, 0.0, "body_flesh"),
            (1.00, 3.25, 1.60, 0.0, "body_flesh"),
        ])
        # Muscular thumb eminence pad on inner side of palm
        hand_cubes += rounded_cube(hd[0] - side * 1.4, wr[1] - 2.3, hd[2] - 0.15, 1.35, 2.2, 1.35, "dark_flesh", axis="y")
        bones.append({"name": f"{pref}_hand", "parent": f"{pref}_forearm",
                      "pivot": [round(v, 3) for v in wr], "cubes": hand_cubes})

        fing_cubes = []
        for fx_o, fl1, fl2, spread, w1 in (
            (-side * 1.35, 3.6, 2.3, -side * 1.0, 0.68),  # thumb
            (-side * 0.78, 4.9, 2.8, -side * 0.36, 0.62), # index
            ( 0.00,        5.5, 3.1,  0.00,       0.64),  # middle
            ( side * 0.74, 4.9, 2.7,  side * 0.36, 0.60), # ring
            ( side * 1.30, 4.1, 2.3,  side * 0.72, 0.54), # pinky
        ):
            k0 = (hd[0] + fx_o, hd[1] + 0.15, hd[2])
            k1 = (k0[0] + spread, k0[1] - fl1, k0[2] - 0.55)
            k2 = (k1[0] + spread * 0.45, k1[1] - fl2, k1[2] - 1.05)
            fing_cubes.append(joint_cube(k0, k1, w1, w1, "body_flesh"))
            fing_cubes.append(joint_cube(k1, k2, w1 * 0.62, w1 * 0.62, "bloody_claws"))
        bones.append({"name": f"{pref}_fingers", "parent": f"{pref}_hand",
                      "pivot": [round(v, 3) for v in hd], "cubes": fing_cubes})

    # ============================================================
    # SCULPTED EMACIATED-MUSCULAR LEGS & TALONED FEET
    # (Broad thigh fusing into glutes -> kneecap -> bulging calf -> Achilles -> arch & claws!)
    # ============================================================
    for side, pref in ((-1, "L"), (1, "R")):
        hp = (side * 4.2, 44.0, 0.2)
        kn = (side * 4.6, 23.0, -1.6)
        an = (side * 4.3, 3.1, 1.0)

        th_cubes = loft_limb(hp, kn, [
            (0.00, 4.45, 4.85, 0.35, "body_flesh"),  # smooth hip/glute fusion
            (0.20, 4.15, 4.55, 0.18, "body_flesh"),  # upper quadriceps/hamstring belly
            (0.42, 3.72, 4.15, 0.05, "body_flesh"),  # mid thigh taper
            (0.64, 3.30, 3.68, -0.05,"body_flesh"),  # lower thigh
            (0.84, 3.00, 3.30, -0.12,"body_flesh"),  # smooth knee transition (no black cuff!)
            (1.00, 2.95, 3.25, -0.22,"body_flesh"),  # rounded knee capsule
        ])
        # Subtle bony kneecap (patella)
        th_cubes += rounded_cube(kn[0], kn[1] + 0.3, kn[2] - 1.45, 1.60, 1.90, 1.00, "exposed_bone", axis="y")
        bones.append({"name": f"{pref}_thigh", "parent": "pelvis",
                      "pivot": [round(v, 3) for v in hp], "cubes": th_cubes})

        sh_cubes = loft_limb(kn, an, [
            (0.00, 2.88, 3.15, 0.00, "body_flesh"),  # knee socket
            (0.20, 3.28, 3.85, 0.55, "body_flesh"),  # bulging gastrocnemius calf!
            (0.42, 2.95, 3.45, 0.40, "body_flesh"),  # lower calf taper
            (0.66, 2.52, 2.88, 0.22, "body_flesh"),  # distal shin
            (0.84, 2.22, 2.48, 0.12, "pale_tendon"), # Achilles tendon!
            (1.00, 2.38, 2.58, 0.00, "body_flesh"),  # ankle malleoli
        ])
        bones.append({"name": f"{pref}_shin", "parent": f"{pref}_thigh",
                      "pivot": [round(v, 3) for v in kn], "cubes": sh_cubes})

        ft_cubes = [
            # Rounded heel pad, raised arch & broad forefoot ball (flat bottom at Y=0.0!)
            cube(an[0], 1.25, an[2] + 0.35, 2.55, 2.25, 2.75, "body_flesh"),
            cube(an[0], 0.95, an[2] - 1.85, 2.95, 1.90, 3.85, "body_flesh"),
            cube(an[0], 0.85, an[2] - 3.65, 3.30, 1.70, 2.35, "dark_flesh"),
            joint_cube((an[0] - 1.15, 0.95, an[2] - 4.4), (an[0] - 1.45, 0.36, an[2] - 6.9), 0.64, 0.70, "bloody_claws"),
            joint_cube((an[0] - 0.38, 0.95, an[2] - 4.5), (an[0] - 0.45, 0.36, an[2] - 7.3), 0.68, 0.70, "bloody_claws"),
            joint_cube((an[0] + 0.40, 0.95, an[2] - 4.5), (an[0] + 0.48, 0.36, an[2] - 7.2), 0.66, 0.70, "bloody_claws"),
            joint_cube((an[0] + 1.15, 0.95, an[2] - 4.4), (an[0] + 1.42, 0.36, an[2] - 6.7), 0.60, 0.68, "bloody_claws"),
        ]
        bones.append({"name": f"{pref}_foot", "parent": f"{pref}_shin",
                      "pivot": [round(v, 3) for v in an], "cubes": ft_cubes})

    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.hollow_stalker",
                    "texture_width": 1024,
                    "texture_height": 1024,
                    "visible_bounds_width": 7,
                    "visible_bounds_height": 7,
                    "visible_bounds_offset": [0, 3.0, 0],
                },
                "bones": bones,
            }
        ],
    }

def build_chest_hand_geo():
    bones = [
        {"name": "arm_root", "pivot": [0, 0, 0], "cubes": [
            cube(0, 7.5, 0, 2.0, 15.0, 2.0, "body_flesh"),
            cube(0, 15.0, 0, 2.4, 2.0, 2.0, "body_flesh"),
        ]},
        {"name": "hand", "parent": "arm_root", "pivot": [0, 15.0, 0], "cubes": [
            cube(0, 17.5, 0, 3.2, 4.2, 1.4, "body_flesh"),
        ]},
        {"name": "fingers", "parent": "hand", "pivot": [0, 19.4, 0], "cubes": [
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
        ]},
    ]
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.chest_hand",
                "texture_width": 1024, "texture_height": 1024,
                "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.2, 0],
            },
            "bones": bones,
        }],
    }

def build_blood_decal_geo():
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.blood_decal",
                "texture_width": 16, "texture_height": 16,
                "visible_bounds_width": 2, "visible_bounds_height": 1, "visible_bounds_offset": [0, 0.25, 0],
            },
            "bones": [{"name": "decal", "pivot": [0, 0, 0], "cubes": [{
                "origin": [-8, 0.15, -8], "size": [16, 0.2, 16],
                "uv": {
                    "up": {"uv": [0, 0], "uv_size": [16, 16]}, "down": {"uv": [0, 0], "uv_size": [16, 16]},
                    "north": {"uv": [0, 0], "uv_size": [1, 1]}, "south": {"uv": [0, 0], "uv_size": [1, 1]},
                    "east": {"uv": [0, 0], "uv_size": [1, 1]}, "west": {"uv": [0, 0], "uv_size": [1, 1]},
                },
            }]}],
        }],
    }

# ============================================================
# 4. EXACT BEDROCK FORWARD-KINEMATICS FLOOR AUTO-GROUNDER!
# Guarantees EVERY single frame of ground animations has min_y == 0.00 px
# (ZERO legs/arms sinking under the floor AND ZERO floating/jumping in the air!)
# ============================================================
def _rot_mat_bedrock(rx_d, ry_d, rz_d):
    """Exact Bedrock bone/cube rotation matrix in Bedrock right-handed coords."""
    rx, ry, rz = math.radians(-rx_d), math.radians(-ry_d), math.radians(rz_d)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    # Rz @ Ry @ Rx
    return (
        (cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
        (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
        (-sy,     cy * sx,                cy * cx),
    )

def _mat_mul3(A, B):
    return tuple(
        tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3))
        for i in range(3)
    )

def _mv3(M, v):
    return (
        M[0][0] * v[0] + M[0][1] * v[1] + M[0][2] * v[2],
        M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2],
        M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2],
    )

def compute_pose_min_y(geo_bones, frame_bones):
    bmap = {b["name"]: b for b in geo_bones}
    world_cache = {}

    def get_world(bn):
        if bn in world_cache:
            return world_cache[bn]
        b = bmap[bn]
        piv = tuple(b.get("pivot", (0.0, 0.0, 0.0)))
        fb = frame_bones.get(bn, {})
        rot = fb.get("rot", (0.0, 0.0, 0.0))
        pos = fb.get("pos", (0.0, 0.0, 0.0))
        R = _rot_mat_bedrock(rot[0], rot[1], rot[2])
        # T(piv + pos) @ R @ T(-piv): x' = R*(x - piv) + piv + pos
        Rp = _mv3(R, (-piv[0], -piv[1], -piv[2]))
        T = (Rp[0] + piv[0] + pos[0], Rp[1] + piv[1] + pos[1], Rp[2] + piv[2] + pos[2])
        par = b.get("parent")
        if par and par in bmap:
            PR, PT = get_world(par)
            WR = _mat_mul3(PR, R)
            WT_off = _mv3(PR, T)
            WT = (WT_off[0] + PT[0], WT_off[1] + PT[1], WT_off[2] + PT[2])
        else:
            WR, WT = R, T
        world_cache[bn] = (WR, WT)
        return WR, WT

    min_y = 1e9
    for b in geo_bones:
        WR, WT = get_world(b["name"])
        for c in b.get("cubes", []):
            ox, oy, oz = c["origin"]
            sx, sy, sz = c["size"]
            cpiv = c.get("pivot", (ox + sx * 0.5, oy + sy * 0.5, oz + sz * 0.5))
            crot = c.get("rotation", (0.0, 0.0, 0.0))
            cR = _rot_mat_bedrock(crot[0], crot[1], crot[2]) if any(crot) else ((1,0,0),(0,1,0),(0,0,1))
            for cx_b in (ox, ox + sx):
                for cy_b in (oy, oy + sy):
                    for cz_b in (oz, oz + sz):
                        lv = _mv3(cR, (cx_b - cpiv[0], cy_b - cpiv[1], cz_b - cpiv[2]))
                        bv = (lv[0] + cpiv[0], lv[1] + cpiv[1], lv[2] + cpiv[2])
                        wv = _mv3(WR, bv)
                        wy = wv[1] + WT[1]
                        if wy < min_y:
                            min_y = wy
    return min_y

# ============================================================
# 5. ALL 34 BEDROCK ANIMATIONS (GROUNDED! NO FLOOR SINKING! NO JUMPING!)
# 26 original/fixed + 8 BRAND-NEW terrifying animations!
# ============================================================
def build_all_34_bedrock_animations(geo):
    geo_bones = geo["minecraft:geometry"][0]["bones"]
    clips = {}

    def sample_clip(name, duration_sec, num_keys, loop, pose_fn, auto_ground=True):
        bones_out = {}
        min_y_after = 1e9
        max_y_after = -1e9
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

            # Exact FK floor clamp so ZERO hands/feet/knees sink below Y=0 OR jump/float!
            if auto_ground:
                my = compute_pose_min_y(geo_bones, frame_bones)
                p_ent = frame_bones.setdefault("pelvis", {"rot": [0.0, 0.0, 0.0]})
                cur_pos = list(p_ent.get("pos", [0.0, 0.0, 0.0]))
                cur_pos[1] = round(cur_pos[1] - my, 2)
                p_ent["pos"] = cur_pos
                my2 = compute_pose_min_y(geo_bones, frame_bones)
                min_y_after = min(min_y_after, my2)
                max_y_after = max(max_y_after, my2)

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
        return round(min_y_after, 2), round(max_y_after, 2)

    ground_report = {}
    def add(name, dur, keys, loop, fn, ag=True):
        ground_report[name] = sample_clip(name, dur, keys, loop, fn, auto_ground=ag)

    # 1. idle — EERIE MOTIONLESS STATUE (arms hang straight DOWN dead limp at sides!)
    def p_idle(t, sb):
        s = math.sin(t * 2 * math.pi); s2 = math.sin(t * 4 * math.pi)
        tw = math.exp(-((t - 0.76) / 0.04) ** 2) * 14.0
        sb("pelvis", 0 + s * 0.6, 0, 0, (0, 0, 0))
        sb("spine_01", 2 + s * 1.0); sb("spine_02", 2 + s * 1.0)
        sb("chest", 2 - s * 1.2, s * 1.2)
        sb("neck", -3 + s * 1.0, -3 + tw * 0.4)
        sb("head", -2, -4 + tw, s * 3.0)
        sb("jaw", 10 + abs(s2) * 5 + tw * 0.3)
        # Straight dead limp statue arms hanging right at his sides!
        sb("L_upper_arm", -1 + s * 1.2, -3); sb("L_forearm", -3); sb("L_fingers", -4 + s2 * 3)
        sb("R_upper_arm",  0 - s * 1.2,  3); sb("R_forearm", -3); sb("R_fingers", -4 - s2 * 3)
        sb("L_thigh", -1); sb("L_shin", 2); sb("L_foot", -1)
        sb("R_thigh", -1); sb("R_shin", 2); sb("R_foot", -1)
    add("idle", 3.0, 12, True, p_idle)

    # 2. stalk_walk — upright lanky mannequin stride, straight relaxed hanging pendulum arms!
    def p_stalk_walk(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a); s2 = math.sin(a * 2)
        tw = math.exp(-((t - 0.62) / 0.045) ** 2) * 9.0
        sb("pelvis", 2 + s2 * 1.2, s * 3.0, s * 5, (s * 0.05, 0, 0))
        sb("spine_01", 3, -s * 2.0, -s * 4)
        sb("spine_02", 3, -s * 2.5, -s * 4)
        sb("chest", 3, -s * 2.5, -s * 6)
        sb("neck", -5, s * 2.0)
        sb("head", -4, -3 + s * 3.5 + tw, s * 4.5)
        sb("jaw", 14 + abs(s) * 6 + tw * 0.3)
        sb("L_thigh", -24 * s - 4, -2); sb("L_shin", max(0, 36 * c) + 6); sb("L_foot", -max(0, 14 * c) + max(0, -10 * s))
        sb("R_thigh",  24 * s - 4,  2); sb("R_shin", max(0, -36 * c) + 6); sb("R_foot", -max(0, -14 * c) + max(0, 10 * s))
        # Natural dead-weight pendulum arms hanging straight down!
        sb("L_upper_arm",  14 * s - 2, -4); sb("L_forearm", -5 - max(0, -6 * s)); sb("L_fingers", -6)
        sb("R_upper_arm", -14 * s - 2,  4); sb("R_forearm", -5 - max(0,  6 * s)); sb("R_fingers", -6)
    add("stalk_walk", 1.8, 12, True, p_stalk_walk)

    # 3. chase_run (grounded ferocious bipedal sprint — fixed outward ry signs!)
    def p_chase_run(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 14, s * 5, s * 10, (0, 0, 0))
        sb("spine_01", 14); sb("spine_02", 12); sb("chest", 10, 0, -s * 14)
        sb("neck", -20); sb("head", -20, s * 6); sb("jaw", 36 + abs(s) * 12)
        sb("L_thigh", -44 * s - 12); sb("L_shin", max(0, 58 * c) + 16); sb("L_foot", -8)
        sb("R_thigh",  44 * s - 12); sb("R_shin", max(0, -58 * c) + 16); sb("R_foot", -8)
        sb("L_upper_arm", -58 + 30 * s, -10); sb("L_forearm", -36 + 14 * c); sb("L_fingers", -30)
        sb("R_upper_arm", -58 - 30 * s,  10); sb("R_forearm", -36 - 14 * c); sb("R_fingers", -30)
    add("chase_run", 0.78, 8, True, p_chase_run)

    # 4 & 5. peek_left / peek_right — natural upright lean peeking smoothly around corner/tree!
    for pname, ds in (("peek_left", -1), ("peek_right", 1)):
        def make_pk(sign):
            def p_pk(t, sb):
                s = math.sin(t * 2 * math.pi)
                tw = math.exp(-((t - 0.65) / 0.05) ** 2) * 8 * sign
                sb("pelvis", 2, sign * 4, 0, (sign * 0.14, 0, 0))
                sb("spine_01", 2, sign * 7); sb("spine_02", 3, sign * 9 + s * 1.5)
                sb("chest", 2, sign * 6, -sign * 5)
                sb("neck", -3, sign * 6); sb("head", -2, sign * 8 + tw, sign * 6); sb("jaw", 12 + abs(s) * 5)
                sb("L_thigh", -6); sb("L_shin", 12); sb("L_foot", -6)
                sb("R_thigh", -6); sb("R_shin", 12); sb("R_foot", -6)
                # Outer arm hangs dead limp at side; inner arm rests lightly forward against corner wall!
                if sign < 0:
                    sb("L_upper_arm", -2, -4); sb("L_forearm", -5); sb("L_fingers", -6)
                    sb("R_upper_arm", -32, 6); sb("R_forearm", -40); sb("R_fingers", -25)
                else:
                    sb("R_upper_arm", -2,  4); sb("R_forearm", -5); sb("R_fingers", -6)
                    sb("L_upper_arm", -32, -6); sb("L_forearm", -40); sb("L_fingers", -25)
            return p_pk
        add(pname, 2.0, 10, True, make_pk(ds))

    # 6. retreat_vanish
    def p_vanish(t, sb):
        e = t * t * (3 - 2 * t); snap = min(1.0, t * 2.5)
        sb("pelvis", -8 * e, 0, 18 * e, (0, 1.35 * e, -1.0 * (e ** 1.4)))
        sb("spine_01", 12 * e); sb("spine_02", 12 * e); sb("chest", 10 * e)
        sb("neck", -12 * snap, -18 * snap); sb("head", -14 * snap, -14 * snap); sb("jaw", 30 * snap)
        sb("L_thigh", -30 * e); sb("L_shin", 58 * e); sb("R_thigh", -36 * e); sb("R_shin", 64 * e)
        sb("L_upper_arm", -18 * snap, -10 * e); sb("L_forearm", -28 * e)
        sb("R_upper_arm", -18 * snap,  10 * e); sb("R_forearm", -28 * e)
    add("retreat_vanish", 1.2, 8, False, p_vanish, ag=False)

    # 7. wave_far — upright eerie statue body, left arm dead limp, right arm raised OUTWARD waving smoothly!
    def p_wave(t, sb):
        w = math.sin(t * 4 * math.pi); s = math.sin(t * 2 * math.pi)
        sb("pelvis", 0, 0, 0, (0, 0, 0))
        sb("spine_01", 2, -2); sb("spine_02", 2, -2); sb("chest", 2, -2)
        sb("neck", -2, -5); sb("head", -2, -10 + s * 3); sb("jaw", 16 + abs(s) * 5)
        # Positive ry raises RIGHT arm cleanly outward to the RIGHT (+X) above shoulder!
        sb("R_upper_arm", -10, 118 + w * 6); sb("R_forearm", -8, 18 + w * 22); sb("R_hand", 0, w * 14); sb("R_fingers", 0)
        sb("L_upper_arm", -1, -3); sb("L_forearm", -3); sb("L_fingers", -4)
        sb("L_thigh", -1); sb("L_shin", 2); sb("L_foot", -1)
        sb("R_thigh", -1); sb("R_shin", 2); sb("R_foot", -1)
    add("wave_far", 2.4, 12, True, p_wave)

    # 8. door_bang (fixed outward ry!)
    def p_door_bang(t, sb):
        def bc(ph):
            p = ph % 1.0
            if p < 0.55: return -math.sin((p / 0.55) * math.pi * 0.5)
            elif p < 0.72: u = (p - 0.55) / 0.17; return -1.0 + 2.2 * u * u
            else: return 1.2 * (1.0 - (p - 0.72) / 0.28)
        rh = bc(t); lh = bc(t + 0.5); imp = max(0, rh) + max(0, lh)
        sb("pelvis", 10 + imp * 5, 0, 0, (0, 0, 0))
        sb("spine_01", 10 + imp * 4); sb("spine_02", 10 + imp * 4); sb("chest", 10 + imp * 4, 0, (lh - rh) * 14)
        sb("neck", -14 + imp * 6); sb("head", -10 + imp * 8); sb("jaw", 14 + imp * 22)
        sb("L_thigh", -24); sb("L_shin", 40); sb("L_foot", -16)
        sb("R_thigh", -24); sb("R_shin", 40); sb("R_foot", -16)
        sb("R_upper_arm", -68 - rh * 32,  10); sb("R_forearm", -48 + rh * 24); sb("R_fingers", -50)
        sb("L_upper_arm", -68 - lh * 32, -10); sb("L_forearm", -48 + lh * 24); sb("L_fingers", -50)
    add("door_bang", 1.6, 12, True, p_door_bang)

    # 9. trapdoor_open (fixed outward ry!)
    def p_trap(t, sb):
        if t < 0.45: reach, yank = t / 0.45, 0.0
        elif t < 0.80: u = (t - 0.45) / 0.35; reach, yank = 1 - u, u
        else: u = (t - 0.80) / 0.20; reach, yank = 0.0, 1 - u
        sb("pelvis", 16 + reach * 14, 0, 0, (0, 0, 0))
        sb("spine_01", 14 + reach * 14 - yank * 10); sb("spine_02", 14 + reach * 12 - yank * 8); sb("chest", 12 + reach * 12 - yank * 12)
        sb("neck", -12); sb("head", -10 + reach * 14); sb("jaw", 12 + yank * 24)
        sb("L_thigh", -34 * reach - 12); sb("L_shin", 60 * reach + 20); sb("L_foot", -26 * reach - 8)
        sb("R_thigh", -34 * reach - 12); sb("R_shin", 60 * reach + 20); sb("R_foot", -26 * reach - 8)
        arx = -48 * reach - 115 * yank
        sb("L_upper_arm", arx, -10); sb("L_forearm", -30); sb("L_fingers", -60)
        sb("R_upper_arm", arx,  10); sb("R_forearm", -30); sb("R_fingers", -60)
    add("trapdoor_open", 1.2, 8, False, p_trap)

    # 10. climb_ladder (vertical, zero ry twist near -90°)
    def p_ladder(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 4, s * 6, 0, (0, 0.10, -0.15))
        sb("spine_01", 6, -s * 5); sb("spine_02", 6); sb("chest", 4, 0, s * 8)
        sb("neck", -22); sb("head", -26); sb("jaw", 24)
        sb("L_upper_arm", -125 + 36 * s, 0,  14); sb("L_forearm", -40 - 22 * c); sb("L_fingers", -55)
        sb("R_upper_arm", -125 - 36 * s, 0, -14); sb("R_forearm", -40 + 22 * c); sb("R_fingers", -55)
        sb("L_thigh", -45 - 28 * s); sb("L_shin", 72 + 25 * s); sb("R_thigh", -45 + 28 * s); sb("R_shin", 72 - 25 * s)
    add("climb_ladder", 1.1, 8, True, p_ladder, ag=False)

    # 11. climb_blocks (vertical, clean rz outward abduction — zero twisted arms!)
    def p_climb_blocks(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", -6, s * 10, 0, (s * 0.10, 0.16, -0.22 + abs(s) * 0.10))
        sb("spine_01", 12, -s * 8); sb("spine_02", 12, -s * 6); sb("chest", 10, 0, s * 14)
        sb("neck", -30); sb("head", -34, -s * 10); sb("jaw", 36 + abs(s) * 8)
        sb("L_upper_arm", -126 + 38 * s, 0,  22 + 8 * c); sb("L_forearm", -46 - 22 * c); sb("L_fingers", -70)
        sb("R_upper_arm", -126 - 38 * s, 0, -22 - 8 * c); sb("R_forearm", -46 + 22 * c); sb("R_fingers", -70)
        sb("L_thigh", -56 - 30 * s, -12); sb("L_shin", 84 + 24 * s); sb("R_thigh", -56 + 30 * s, 12); sb("R_shin", 84 - 24 * s)
    add("climb_blocks", 1.0, 8, True, p_climb_blocks, ag=False)

    # 12. attack (clean rz lateral spread — zero inward twist!)
    def p_attack(t, sb):
        if t < 0.35: wind, strike = t / 0.35, 0.0
        elif t < 0.65: u = (t - 0.35) / 0.30; wind, strike = 1 - u, u
        else: wind, strike = 0.0, 1 - (t - 0.65) / 0.35
        sb("pelvis", 6 + strike * 10, 0, 0, (0, 0, 0))
        sb("spine_01", 8 - wind * 10 + strike * 18); sb("spine_02", 8 - wind * 10 + strike * 16)
        sb("chest", 6 - wind * 8 + strike * 14, 0, wind * 12 - strike * 16)
        sb("neck", -12 - strike * 8); sb("head", -10 - strike * 8); sb("jaw", 44 * wind + 14 * strike)
        sb("R_upper_arm", -118 * wind - 72 * strike, 0, -(26 * wind - 6 * strike)); sb("R_forearm", -36 * wind - 18 * strike); sb("R_fingers", -48 * strike)
        sb("L_upper_arm", -108 * wind - 66 * strike, 0,  (24 * wind - 6 * strike)); sb("L_forearm", -34 * wind - 20 * strike); sb("L_fingers", -48 * strike)
    add("attack", 0.9, 8, False, p_attack)

    def ik_2bone(dz, dy, L1, L2, parent_wrx, bend_sign):
        """Exact 2-bone analytical IK in Bedrock (Y up, -Z forward) returning (rx_upper, rx_lower, world_rx_lower)."""
        d = math.hypot(dz, dy)
        d = max(abs(L1 - L2) + 0.6, min(L1 + L2 - 0.6, d))
        alpha = math.atan2(dz, -dy)
        cb = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d)))
        cg = max(-1.0, min(1.0, (L1 * L1 + L2 * L2 - d * d) / (2.0 * L1 * L2)))
        w1 = alpha + bend_sign * math.acos(cb)
        w2 = -bend_sign * (math.pi - math.acos(cg))
        rx_u = math.degrees(w1) - parent_wrx
        rx_l = math.degrees(w2)
        return rx_u, rx_l, math.degrees(w1 + w2)

    # Exact segment lengths dynamically read from sculpted geo_bones!
    b_piv = {b["name"]: b["pivot"] for b in geo_bones}
    def _bdist(a, b):
        pa, pb = b_piv[a], b_piv[b]
        return math.sqrt(sum((pb[i] - pa[i]) ** 2 for i in range(3)))
    PEL_Y0 = b_piv["pelvis"][1]
    SH_DIST = b_piv["L_upper_arm"][1] - PEL_Y0
    HP_DIST = b_piv["L_thigh"][1] - PEL_Y0
    ARM_L1 = _bdist("L_upper_arm", "L_forearm")
    ARM_L2 = _bdist("L_forearm", "L_hand")
    LEG_L1 = _bdist("L_thigh", "L_shin")
    LEG_L2 = _bdist("L_shin", "L_foot")
    def torso_joint_world(pelvis_y_px, torso_rx_deg, spine_dist_px):
        rad = math.radians(torso_rx_deg)
        return (-math.sin(rad) * spine_dist_px, pelvis_y_px + math.cos(rad) * spine_dist_px)

    def _mat_T(M):
        return ((M[0][0], M[1][0], M[2][0]), (M[0][1], M[1][1], M[2][1]), (M[0][2], M[1][2], M[2][2]))

    def _mv3(M, v):
        return (M[0][0]*v[0]+M[0][1]*v[1]+M[0][2]*v[2], M[1][0]*v[0]+M[1][1]*v[1]+M[1][2]*v[2], M[2][0]*v[0]+M[2][1]*v[1]+M[2][2]*v[2])

    def _basis_y_down_z_hint(p0, p1, hint_z):
        d = _norm((p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]))
        y_ax = (-d[0], -d[1], -d[2])  # local +Y points opposite p0->p1
        x_ax = _norm(_cross(y_ax, hint_z))
        z_ax = _norm(_cross(x_ax, y_ax))
        return (
            (x_ax[0], y_ax[0], z_ax[0]),
            (x_ax[1], y_ax[1], z_ax[1]),
            (x_ax[2], y_ax[2], z_ax[2]),
        )

    def _sb_mat(sb, bn, R_local):
        ex, ey, ez = _bedrock_euler_from_mat(R_local)
        # sb(bn, rx, ry, rz) stores [rx, -rz, ry], so passing (ex, ez, -ey) stores exact [ex, ey, ez]!
        sb(bn, ex, ez, -ey)

    def solve_crawl_arm(sb, pref, side, R_chest, sh_world, wr_target, pole_dir, hand_fwd_dir, hand_up=(0.0, 1.0, 0.0)):
        """Exact 3D 2-bone IK in world space with outward/up elbow pole — ZERO mantis elbows, ZERO floating hands!"""
        dv = (wr_target[0]-sh_world[0], wr_target[1]-sh_world[1], wr_target[2]-sh_world[2])
        dist = math.sqrt(dv[0]*dv[0] + dv[1]*dv[1] + dv[2]*dv[2])
        d_cl = max(abs(ARM_L1 - ARM_L2) + 0.8, min(ARM_L1 + ARM_L2 - 0.8, dist))
        u = (dv[0]/max(1e-6, dist), dv[1]/max(1e-6, dist), dv[2]/max(1e-6, dist))
        wr_c = (sh_world[0] + u[0]*d_cl, sh_world[1] + u[1]*d_cl, sh_world[2] + u[2]*d_cl)
        dot_p = pole_dir[0]*u[0] + pole_dir[1]*u[1] + pole_dir[2]*u[2]
        p_perp = _norm((pole_dir[0]-u[0]*dot_p, pole_dir[1]-u[1]*dot_p, pole_dir[2]-u[2]*dot_p))
        a = (ARM_L1*ARM_L1 - ARM_L2*ARM_L2 + d_cl*d_cl) / (2.0 * d_cl)
        h = math.sqrt(max(0.0, ARM_L1*ARM_L1 - a*a))
        el = (sh_world[0] + u[0]*a + p_perp[0]*h, sh_world[1] + u[1]*a + p_perp[1]*h, sh_world[2] + u[2]*a + p_perp[2]*h)
        # Keep elbow cleanly off dirt!
        if el[1] < 3.4:
            el = (el[0], 3.4, el[2])
        hint_el = (side * 0.55, 0.85, 0.0)
        R_ua_w = _basis_y_down_z_hint(sh_world, el, hint_el)
        R_fa_w = _basis_y_down_z_hint(el, wr_c, (0.0, 1.0, 0.0))
        # Flat palm-down hand pointing along hand_fwd_dir (-Z forward)!
        hf = _norm(hand_fwd_dir)
        R_hd_w = _basis_y_down_z_hint((0,0,0), hf, hand_up)
        _sb_mat(sb, f"{pref}_upper_arm", _mat_mul3(_mat_T(R_chest), R_ua_w))
        _sb_mat(sb, f"{pref}_forearm",   _mat_mul3(_mat_T(R_ua_w), R_fa_w))
        _sb_mat(sb, f"{pref}_hand",      _mat_mul3(_mat_T(R_fa_w), R_hd_w))

    def _chest_world_frame(pel_y, pel_rx, pel_ry, pel_rz, s1_rx, s2_rx, ch_rx, ch_ry, ch_rz):
        Rp = _rot_mat_bed(pel_rx, -pel_rz, pel_ry)
        Rs1 = _rot_mat_bed(s1_rx, 0, 0)
        Rs2 = _rot_mat_bed(s2_rx, 0, 0)
        Rch = _rot_mat_bed(ch_rx, -ch_rz, ch_ry)
        p_pel = (0.0, pel_y, 0.4)
        def chain(R0, T0, piv, Rl):
            d = _mv3(R0, (piv[0]-T0[0], piv[1]-T0[1], piv[2]-T0[2]))
            return _mat_mul3(R0, Rl), (T0[0]+d[0], T0[1]+d[1], T0[2]+d[2])
        # Compute exact world shoulder positions using pivot deltas in local rest space
        R1 = _mat_mul3(Rp, Rs1)
        R2 = _mat_mul3(R1, Rs2)
        Rc = _mat_mul3(R2, Rch)
        piv_s1 = b_piv["spine_01"]; piv_s2 = b_piv["spine_02"]; piv_ch = b_piv["chest"]; piv_pl = b_piv["pelvis"]
        def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
        def add3(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
        o_s1 = add3(p_pel, _mv3(Rp, sub(piv_s1, piv_pl)))
        o_s2 = add3(o_s1,  _mv3(R1, sub(piv_s2, piv_s1)))
        o_ch = add3(o_s2,  _mv3(R2, sub(piv_ch, piv_s2)))
        shL = add3(o_ch, _mv3(Rc, sub(b_piv["L_upper_arm"], piv_ch)))
        shR = add3(o_ch, _mv3(Rc, sub(b_piv["R_upper_arm"], piv_ch)))
        return Rc, shL, shR

    # 13. crawl_tunnel — TRUE HORIZONTAL 1-BLOCK COMMANDO/PREDATOR CRAWL!
    # Arms reach STRAIGHT FORWARD ahead of his head, elbows splayed OUTWARD above floor, palms FLAT pulling forward!
    def p_crawl(t, sb):
        a = t * 2 * math.pi; s = math.sin(a)
        torso_rx = 89.0
        pel_y = 6.2
        sb("pelvis", torso_rx, s * 2.5, s * 3.5, (s * 0.03, (pel_y - PEL_Y0) / 16.0, 0.0))
        sb("spine_01", 0); sb("spine_02", -1); sb("chest", -2, -s * 3.5, s * 4.5)
        sb("neck", -48); sb("head", -40, -s * 5.0); sb("jaw", 26 + abs(s) * 8)
        Rc, shL, shR = _chest_world_frame(pel_y, torso_rx, s*2.5, s*3.5, 0, -1, -2, -s*3.5, s*4.5)
        for pref, side, ph_a, sh_w in (("L", -1, a, shL), ("R", 1, a + math.pi, shR)):
            reach = math.sin(ph_a)            # +1 far forward, -1 pulled back beside shoulder
            lift = max(0.0, math.cos(ph_a))   # slightly lifted while reaching forward, planted flat while pulling!
            wr_x = side * (9.5 + 3.8 * (1.0 - max(0.0, reach)))
            wr_y = 1.4 + 1.8 * lift
            wr_z = sh_w[2] - 24.5 - 10.5 * reach  # WAY ahead of shoulders & head (-42..-58 px)!
            pole = (side * 1.0, 0.24, 0.12)       # elbow flares OUTWARD low along ground (well under 1-block ceiling!)
            solve_crawl_arm(sb, pref, side, Rc, sh_w, (wr_x, wr_y, wr_z), pole, (-side * 0.08, 0.0, -1.0))
            sb(f"{pref}_fingers", 4.0 if lift < 0.2 else -10.0)
            # Wide splayed trailing legs resting low on the dirt (side * 12 = L outward, R outward — NO crossed legs!)
            sb(f"{pref}_thigh", 3.5 + 2.0 * (-reach), side * 12.0)
            sb(f"{pref}_shin", 2.0 + 3.0 * max(0.0, -reach))
            sb(f"{pref}_foot", -torso_rx + 18.0)
    add("crawl_tunnel", 1.05, 16, True, p_crawl)

    # 14. crawl_emerge — grounded hauling upright (palms planted FLAT pressing floor, ZERO sky-wrists!)
    def p_emerge(t, sb):
        if t < 0.42: u = t / 0.42; grab, rise = u * u * (3 - 2 * u), 0.0
        elif t < 0.88: u = (t - 0.42) / 0.46; grab, rise = 1 - u * 0.75, u * u * (3 - 2 * u)
        else: grab, rise = 0.25 * (1 - (t - 0.88) / 0.12), 1.0
        pel_rx = 88 * (1 - rise) + 12 * rise
        pel_y = 6.6 * (1 - rise) + 41.0 * rise
        sb("pelvis", pel_rx, 0, 0, (0, (pel_y - PEL_Y0) / 16.0, 0))
        s1_r, s2_r, ch_r = 10 * rise, 10 * rise - 4 * (1 - rise), 8 * rise - 6 * (1 - rise)
        sb("spine_01", s1_r); sb("spine_02", s2_r); sb("chest", ch_r)
        sb("neck", -46 * (1 - rise) - 18 * rise); sb("head", -40 * (1 - rise) - 16 * rise, 10 * math.sin(t * math.pi)); sb("jaw", 24 + 20 * grab)
        Rc, shL, shR = _chest_world_frame(pel_y, pel_rx, 0, 0, s1_r, s2_r, ch_r, 0, 0)
        for pref, side, sh_w in (("L", -1, shL), ("R", 1, shR)):
            wr_x = side * (11.5 * (1 - rise) + 9.5 * rise)
            wr_y = 1.65 * (1 - rise) + 28.0 * rise
            wr_z = (sh_w[2] - 28.0) * (1 - rise) + (sh_w[2] - 18.0) * rise
            pole = (side * 1.0, 0.45, 0.18)
            solve_crawl_arm(sb, pref, side, Rc, sh_w, (wr_x, wr_y, wr_z), pole, (0.0, -0.10, -1.0))
            sb(f"{pref}_fingers", -12.0 * grab - 8.0)
        cr = math.sin(rise * math.pi)
        sb("L_thigh", -4 * (1 - rise) - 52 * cr - 10 * rise, -10 * (1 - rise)); sb("L_shin", 8 * (1 - rise) + 86 * cr + 16 * rise)
        sb("R_thigh", -4 * (1 - rise) - 46 * cr - 10 * rise,  10 * (1 - rise)); sb("R_shin", 8 * (1 - rise) + 80 * cr + 16 * rise)
    add("crawl_emerge", 1.3, 12, False, p_emerge)

    # 15. window_watch — tall ominous statue silhouette staring through glass (arms relaxed down!)
    def p_win_watch(t, sb):
        s = math.sin(t * 2 * math.pi); tw = math.exp(-((t - 0.68) / 0.035) ** 2) * 10.0
        sb("pelvis", 3, 0, 0, (0, 0, 0))
        sb("spine_01", 4); sb("spine_02", 4); sb("chest", 3, s * 1.5)
        sb("neck", -6); sb("head", -4, -4 + tw); sb("jaw", 16 + abs(s) * 4)
        sb("L_thigh", -6); sb("L_shin", 12); sb("L_foot", -6)
        sb("R_thigh", -6); sb("R_shin", 12); sb("R_foot", -6)
        sb("L_upper_arm", -5, -4); sb("L_forearm", -8); sb("L_fingers", -6)
        sb("R_upper_arm", -5,  4); sb("R_forearm", -8); sb("R_fingers", -6)
    add("window_watch", 3.0, 10, True, p_win_watch)

    # 16 & 17. tree_peek_wave_left / right — COMPLETELY REBUILT! Upright lean, outer hand waves cleanly, inner hand holds trunk!
    for pname, ds in (("tree_peek_wave_left", -1), ("tree_peek_wave_right", 1)):
        def make_tpw(sign):
            def p_tpw(t, sb):
                w = math.sin(t * 4 * math.pi); s = math.sin(t * 2 * math.pi)
                sb("pelvis", 2, sign * 3, 0, (sign * 0.14, 0, 0))
                sb("spine_01", 2, sign * 5); sb("spine_02", 2, sign * 7 + s * 1.5); sb("chest", 2, sign * 5, -sign * 4)
                sb("neck", -2, sign * 5); sb("head", -2, sign * 6 + s * 2, sign * 4); sb("jaw", 16 + abs(s) * 4)
                sb("L_thigh", -4); sb("L_shin", 8); sb("L_foot", -4)
                sb("R_thigh", -4); sb("R_shin", 8); sb("R_foot", -4)
                if sign > 0:
                    # Peeking past RIGHT side of tree: RIGHT arm waves clearly beside shoulder/head (+ry), LEFT rests lightly down!
                    sb("R_upper_arm", -10, 96 + w * 5); sb("R_forearm", -12, 34 + w * 24); sb("R_hand", 0, w * 14); sb("R_fingers", 0)
                    sb("L_upper_arm", -16, -6); sb("L_forearm", -20); sb("L_fingers", -10)
                else:
                    # Exact mirror peeking past LEFT side of tree: LEFT arm waves clearly beside shoulder/head (-ry), RIGHT rests lightly down!
                    sb("L_upper_arm", -10, -96 - w * 5); sb("L_forearm", -12, -34 - w * 24); sb("L_hand", 0, -w * 14); sb("L_fingers", 0)
                    sb("R_upper_arm", -16,  6); sb("R_forearm", -20); sb("R_fingers", -10)
            return p_tpw
        add(pname, 2.4, 12, True, make_tpw(ds))

    # 18. tree_hide — upright concealed behind trunk, arms tucked straight down!
    def p_tree_hide(t, sb):
        s = math.sin(t * 2 * math.pi)
        sb("pelvis", 4, 0, 0, (0, 0, 0))
        sb("spine_01", 4); sb("spine_02", 4); sb("chest", 3)
        sb("neck", -4, s * 2); sb("head", -4); sb("jaw", 8)
        sb("L_upper_arm", -6, 4); sb("L_forearm", -12); sb("L_fingers", -10)
        sb("R_upper_arm", -6, -4); sb("R_forearm", -12); sb("R_fingers", -10)
        sb("L_thigh", -8); sb("L_shin", 16); sb("L_foot", -8)
        sb("R_thigh", -8); sb("R_shin", 16); sb("R_foot", -8)
    add("tree_hide", 1.5, 6, True, p_tree_hide)

    # 19. QUADRUPED_SPRINT (EXACT 2-BONE IK! LOW CROUCHED PREDATORY BEAST! ALL 4 LIMBS ON Y=0! ZERO JUMPING!)
    def p_quad(t, sb):
        a = t * 2 * math.pi
        torso_rx = 82.0
        # Pelvis height 29.5 px (~1.84m): knees hover athletically off the dirt while ALL 4 paws/feet hit Y=0!
        pel_y = 29.5
        s = math.sin(a)
        sb("pelvis", torso_rx, s * 2.5, s * 4.5, (s * 0.03, (pel_y - PEL_Y0) / 16.0, 0.0))
        sb("spine_01", 0.0, 0, -s * 3.0)
        sb("spine_02", -2.0, 0, -s * 3.0)
        sb("chest", -2.0, -s * 3.0, s * 4.0)
        sb("neck", -38.0)
        sb("head", -42.0, s * 4.0, 0.0)
        sb("jaw", 38.0 + abs(s) * 8.0)

        wrx_chest = torso_rx - 4.0
        sh_z, sh_y = torso_joint_world(pel_y, wrx_chest, SH_DIST)
        hp_z, hp_y = torso_joint_world(pel_y, torso_rx, HP_DIST)

        for pref, side, ph in (("L", -1, s), ("R", 1, -s)):
            swing_a = max(0.0, math.cos(a + (0.0 if side < 0 else math.pi)))
            az = sh_z - 9.0 - 8.5 * ph
            ay = 2.6 + 2.5 * swing_a
            ru, rl, wl = ik_2bone(az - sh_z, ay - sh_y, ARM_L1, ARM_L2, wrx_chest, +1)
            sb(f"{pref}_upper_arm", ru, 0.0, -side * 8.0)
            sb(f"{pref}_forearm", min(-4.0, rl), 0.0, 0.0)
            sb(f"{pref}_hand", -88.0 - wl)
            sb(f"{pref}_fingers", 8.0)

            leg_ph = -ph
            swing_l = max(0.0, math.cos(a + (math.pi if side < 0 else 0.0)))
            lz = hp_z + 7.5 - 8.0 * leg_ph
            ly = 1.6 + 2.4 * swing_l
            lru, lrl, lwl = ik_2bone(lz - hp_z, ly - hp_y, LEG_L1, LEG_L2, torso_rx, -1)
            sb(f"{pref}_thigh", lru, -side * 8.0)
            sb(f"{pref}_shin", max(0.0, lrl))
            sb(f"{pref}_foot", -lwl)
    add("quadruped_sprint", 0.56, 16, True, p_quad)

    # 20. squeeze_through (fixed outward ry!)
    def p_squeeze(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 8, s * 4, 24 + s * 8, (s * 0.04, 0, 0))
        sb("spine_01", 6, 0, 10); sb("spine_02", 6, 0, 8); sb("chest", 6, 0, -12 + s * 6)
        sb("neck", -12, 0, -14); sb("head", -10, -8 + s * 5, -14); sb("jaw", 22 + abs(s) * 6)
        sb("L_upper_arm", -10 + 18 * s, 6); sb("L_forearm", -18 - 10 * c); sb("L_fingers", -24)
        sb("R_upper_arm", -10 - 18 * s, -6); sb("R_forearm", -18 + 10 * c); sb("R_fingers", -24)
        sb("L_thigh", -22 - 14 * s); sb("L_shin", 40 + 14 * c); sb("L_foot", -16)
        sb("R_thigh", -22 + 14 * s); sb("R_shin", 40 - 14 * c); sb("R_foot", -16)
    add("squeeze_through", 1.1, 8, True, p_squeeze)

    # 21. window_break_enter (fixed outward ry!)
    def p_win_enter(t, sb):
        if t < 0.28:
            sm = math.sin((t / 0.28) * math.pi)
            sb("pelvis", 10 + sm * 8, 0, 0, (0, 0.05, 0))
            sb("spine_01", 8); sb("spine_02", 8); sb("chest", 8, 0, -18 * sm)
            sb("neck", -12); sb("head", -10); sb("jaw", 34 * sm + 12)
            sb("R_upper_arm", -104 * sm - 20, 0, -14); sb("R_forearm", -24); sb("R_fingers", -45)
            sb("L_upper_arm", -12, -8); sb("L_forearm", -18); sb("L_fingers", -20)
            sb("L_thigh", -20); sb("L_shin", 38); sb("L_foot", -18)
            sb("R_thigh", -20); sb("R_shin", 38); sb("R_foot", -18)
        elif t < 0.78:
            u = (t - 0.28) / 0.50; v = math.sin(u * math.pi)
            sb("pelvis", 14 + 34 * v, 8 * math.sin(u * 2 * math.pi), 0, (0, 0.20 - 0.45 * u, 0))
            sb("spine_01", 8); sb("spine_02", 8); sb("chest", 6)
            sb("neck", -24); sb("head", -22); sb("jaw", 32)
            sb("L_upper_arm", -88 + 30 * u, 0,  18); sb("L_forearm", -36 + 18 * u); sb("L_fingers", -25)
            sb("R_upper_arm", -88 + 30 * u, 0, -18); sb("R_forearm", -36 + 18 * u); sb("R_fingers", -25)
            sb("L_thigh", -60 * (1 - u) - 20 * u, -10); sb("L_shin", 88 * (1 - u) + 32 * u)
            sb("R_thigh", -28 * (1 - u) - 62 * v,  10); sb("R_shin", 48 * (1 - u) + 92 * v)
        else:
            u = (t - 0.78) / 0.22; r = u * u * (3 - 2 * u)
            sb("pelvis", 10 * (1 - r) + 4 * r, 0, 0, (0, 0, 0))
            sb("spine_01", 6); sb("spine_02", 6); sb("chest", 5); sb("neck", -10); sb("head", -8); sb("jaw", 24)
            sb("L_upper_arm", -28 * (1 - r), -8); sb("L_forearm", -18 * (1 - r))
            sb("R_upper_arm", -28 * (1 - r),  8); sb("R_forearm", -18 * (1 - r))
            sb("L_thigh", -22 * (1 - r) - 4 * r); sb("L_shin", 40 * (1 - r) + 8 * r)
            sb("R_thigh", -22 * (1 - r) - 4 * r); sb("R_shin", 40 * (1 - r) + 8 * r)
    add("window_break_enter", 1.4, 10, False, p_win_enter)

    # 22. water_sprint (fixed outward ry!)
    def p_wsprint(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 16, s * 6, s * 12, (0, 0, 0))
        sb("spine_01", 12); sb("spine_02", 12); sb("chest", 8, 0, -s * 14)
        sb("neck", -20); sb("head", -18, s * 6); sb("jaw", 36 + abs(s) * 10)
        sb("L_thigh", -46 * s - 12); sb("L_shin", max(0, 62 * c) + 16); sb("L_foot", -8)
        sb("R_thigh",  46 * s - 12); sb("R_shin", max(0, -62 * c) + 16); sb("R_foot", -8)
        sb("L_upper_arm", -48 + 38 * s, -14); sb("L_forearm", -38 + 16 * c); sb("L_fingers", -35)
        sb("R_upper_arm", -48 - 38 * s,  14); sb("R_forearm", -38 - 16 * c); sb("R_fingers", -35)
    add("water_sprint", 0.72, 10, True, p_wsprint)

    # 23. water_reach — dramatic forward crouch reaching BOTH long arms straight down into water!
    def p_wreach(t, sb):
        u = math.sin(t * math.pi)
        sb("pelvis", 22 + 16 * u, 0, 0, (0, 0.12, -0.45 - 0.25 * u))
        sb("spine_01", 12 + 10 * u); sb("spine_02", 12 + 8 * u); sb("chest", 10 + 8 * u, 0, -10 * u)
        sb("neck", -8 + 12 * u); sb("head", -6 + 16 * u, -8 * u); sb("jaw", 36)
        sb("R_upper_arm", -54 - 22 * u, 0, -12); sb("R_forearm", -18); sb("R_fingers", -50 * u - 10)
        sb("L_upper_arm", -36 - 14 * u, 0,  14); sb("L_forearm", -22); sb("L_fingers", -30 * u - 10)
        sb("L_thigh", -42); sb("L_shin", 76); sb("R_thigh", -46); sb("R_shin", 80)
    add("water_reach", 0.8, 6, False, p_wreach, ag=False)

    # 24. swim_chase — fluid, terrifying predatory FREESTYLE FRONT-CRAWL!
    # Clean rz outward recovery, ZERO ry twist, ZERO backward elbow bends, crisp flutter kick!
    def p_swim(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 86, s * 6, s * 4, (0, 0.45, -1.25))
        sb("spine_01", 3 * s, 0, -s * 5)
        sb("spine_02", -3 * c, 0, -s * 6)
        sb("chest", -4, 0, s * 9)
        sb("neck", -38); sb("head", -42, -s * 5); sb("jaw", 36 + abs(s) * 8)
        for pref, side, ph in (("L", -1, a), ("R", 1, a + math.pi)):
            sp = math.sin(ph); cp = math.cos(ph)
            pull = max(0.0, -cp)      # underwater catch & pull down-back
            rec  = max(0.0,  cp)      # clean lateral recovery swinging forward
            # rx sweeps smoothly: -158° (entry ahead) -> -102° (catch) -> -46° (push past hip) -> -102° (recovery)
            ua_rx = -102.0 + 56.0 * sp
            # rz abducts outward cleanly (L=+rz, R=-rz), zero wrist-twisting ry!
            ua_rz = -side * (16.0 + 22.0 * rec)
            # elbow ALWAYS bent naturally (-10°..-52°, NEVER positive!)
            fa_rx = -14.0 - 38.0 * pull - 18.0 * rec
            sb(f"{pref}_upper_arm", ua_rx, 0.0, ua_rz)
            sb(f"{pref}_forearm", fa_rx, 0.0, 0.0)
            sb(f"{pref}_hand", -8.0 - 10.0 * pull)
            sb(f"{pref}_fingers", -14.0 - 16.0 * pull)
        # Alternating crisp flutter kick (knees bend naturally backward ONLY >= +6°, pointed toes!)
        sb("L_thigh", -8 + 18 * math.sin(a * 2), -6); sb("L_shin", 10 + 20 * max(0.0, -math.cos(a * 2))); sb("L_foot", 34)
        sb("R_thigh", -8 - 18 * math.sin(a * 2),  6); sb("R_shin", 10 + 20 * max(0.0,  math.cos(a * 2))); sb("R_foot", 34)
    add("swim_chase", 0.92, 16, True, p_swim, ag=False)

    # 25. bed_door_open — stands tall at door, one arm swings door open, other hangs dead down!
    def p_bed_door(t, sb):
        s = math.sin(t * 2 * math.pi); op = min(1.0, t / 0.30); e = op * op * (3 - 2 * op)
        tw = math.exp(-((t - 0.72) / 0.035) ** 2) * 12.0
        sb("pelvis", 2, 3 * e, 0, (0.08 * e, 0, 0))
        sb("spine_01", 3, 4 * e); sb("spine_02", 3, 4 * e); sb("chest", 2, 0, -6 * e)
        sb("neck", -4, 6 * e); sb("head", -4, 10 * e + tw); sb("jaw", 16 + abs(s) * 5)
        sb("L_thigh", -4); sb("L_shin", 8); sb("L_foot", -4)
        sb("R_thigh", -4); sb("R_shin", 8); sb("R_foot", -4)
        sb("R_upper_arm", -54 - 14 * e, 10 + 16 * e); sb("R_forearm", -24 + 10 * e); sb("R_fingers", -35)
        sb("L_upper_arm", -2, -3); sb("L_forearm", -5); sb("L_fingers", -6)
    add("bed_door_open", 2.4, 10, True, p_bed_door)

    # 26. decapitate_kill (fixed outward ry!)
    def p_decap(t, sb):
        if t < 0.28:
            u = t / 0.28
            sb("pelvis", 6, 0, 0, (0, 0, 0)); sb("spine_01", 5); sb("spine_02", 5); sb("chest", 4, 0, 26 * u)
            sb("neck", -10); sb("head", -8); sb("jaw", 44)
            sb("R_upper_arm", -72, 62 * u + 12); sb("R_forearm", -22, 18 * u); sb("R_fingers", -20)
            sb("L_upper_arm", -12, -8); sb("L_forearm", -18); sb("L_fingers", -20)
        elif t < 0.54:
            u = (t - 0.28) / 0.26; sw = u * u * (3 - 2 * u)
            sb("pelvis", 8, 0, 0, (0, 0, 0)); sb("spine_01", 6); sb("spine_02", 6); sb("chest", 6, 0, 26 - 68 * sw)
            sb("neck", -10); sb("head", -8); sb("jaw", 46)
            sb("R_upper_arm", -82, 74 - 115 * sw); sb("R_forearm", -28, 18 - 38 * sw); sb("R_fingers", -35)
            sb("L_upper_arm", -16, -12); sb("L_forearm", -20)
        else:
            u = (t - 0.54) / 0.46
            sb("pelvis", 6, 0, 0, (0, 0, 0)); sb("spine_01", 5); sb("spine_02", 5); sb("chest", 4, 0, -42 * (1 - u * 0.7))
            sb("neck", 4 * u - 10 * (1 - u)); sb("head", 10 * u - 8 * (1 - u), -14 * u); sb("jaw", 28)
            sb("R_upper_arm", -30, -24 * (1 - u) + 8 * u); sb("R_forearm", -16)
            sb("L_upper_arm", -10, -6); sb("L_forearm", -12)
        sb("L_thigh", -14); sb("L_shin", 26); sb("L_foot", -12)
        sb("R_thigh", -14); sb("R_shin", 26); sb("R_foot", -12)
    add("decapitate_kill", 1.1, 10, False, p_decap)

    # ============================================================
    # 8 BRAND-NEW TERRIFYING GROUNDED ANIMATIONS (27..34)!
    # ============================================================

    # 27. head_twitch_crack — DEAD-STILL STATUE body, arms limp at sides, violent neck cracks!
    def p_head_twitch(t, sb):
        snap1 = 1.0 if 0.18 < t < 0.36 else (-1.0 if 0.50 < t < 0.66 else (0.7 if t > 0.80 else 0.0))
        jit = math.sin(t * 28.0 * math.pi) * (4.0 if snap1 != 0 else 0.8)
        sb("pelvis", 0, 0, 0, (0, 0, 0))
        sb("spine_01", 2, snap1 * 3)
        sb("spine_02", 2, snap1 * 4)
        sb("chest", 2, snap1 * 4, jit * 0.3)
        sb("neck", -2, snap1 * 18 + jit * 0.6)
        sb("head", -2, snap1 * 38 + jit * 1.2, -snap1 * 10)
        sb("jaw", 22 + abs(snap1) * 24 + abs(jit))
        # Hanging straight down completely dead like a mannequin!
        sb("L_upper_arm", -1, -3 + jit * 0.3); sb("L_forearm", -2); sb("L_fingers", -4)
        sb("R_upper_arm", -1,  3 - jit * 0.3); sb("R_forearm", -2); sb("R_fingers", -4)
        sb("L_thigh", -1); sb("L_shin", 2); sb("L_foot", -1)
        sb("R_thigh", -1); sb("R_shin", 2); sb("R_foot", -1)
    add("head_twitch_crack", 2.2, 18, True, p_head_twitch)

    # 28. ground_drag_crawl — flat horror belly drag pulling forward with outward splayed elbows on Y=0!
    def p_drag_crawl(t, sb):
        a = t * 2 * math.pi
        pull_L = math.sin(a)
        torso_rx = 89.5
        pel_y = 6.0
        sb("pelvis", torso_rx, pull_L * 2.0, pull_L * 3.0, (pull_L * 0.03, (pel_y - PEL_Y0) / 16.0, 0.0))
        sb("spine_01", 0); sb("spine_02", -1); sb("chest", -2, -pull_L * 2.5, pull_L * 3.5)
        sb("neck", -48); sb("head", -42, pull_L * 5); sb("jaw", 34 + abs(pull_L) * 10)
        Rc, shL, shR = _chest_world_frame(pel_y, torso_rx, pull_L*2.0, pull_L*3.0, 0, -1, -2, -pull_L*2.5, pull_L*3.5)
        for pref, side, ph_a, sh_w in (("L", -1, a, shL), ("R", 1, a + math.pi * 0.85, shR)):
            reach = math.sin(ph_a)
            lift = max(0.0, math.cos(ph_a))
            wr_x = side * (9.0 + 4.0 * (1.0 - max(0.0, reach)))
            wr_y = 1.4 + 1.6 * lift
            wr_z = sh_w[2] - 26.5 - 9.5 * reach
            pole = (side * 1.0, 0.24, 0.14)
            solve_crawl_arm(sb, pref, side, Rc, sh_w, (wr_x, wr_y, wr_z), pole, (-side * 0.06, 0.0, -1.0))
            sb(f"{pref}_fingers", 4.0 if lift < 0.25 else -10.0)
            sb(f"{pref}_thigh", 3.5 + 1.5 * (-reach), side * 12.0)
            sb(f"{pref}_shin", 2.0)
            sb(f"{pref}_foot", -torso_rx + 18.0)
    add("ground_drag_crawl", 1.45, 16, True, p_drag_crawl)

    # 29. spider_crouch_stalk — ultra-low predatory 4-point spider crouch (EXACT IK on Y=0, clean rz!)
    def p_spider_crouch(t, sb):
        a = t * 2 * math.pi; s = math.sin(a)
        torso_rx = 66.0
        pel_y = 26.5
        sb("pelvis", torso_rx, s * 3.5, s * 4.5, (s * 0.04, (pel_y - PEL_Y0) / 16.0, 0.0))
        sb("spine_01", -2); sb("spine_02", -4); sb("chest", -4, 0, -s * 5)
        sb("neck", -30); sb("head", -28, -s * 8); sb("jaw", 26 + abs(s) * 8)
        wrx_chest = torso_rx - 10.0
        sh_z, sh_y = torso_joint_world(pel_y, wrx_chest, SH_DIST)
        hp_z, hp_y = torso_joint_world(pel_y, torso_rx, HP_DIST)
        for pref, side, ph in (("L", -1, s), ("R", 1, -s)):
            swing_a = max(0.0, math.cos(a + (0.0 if side < 0 else math.pi)))
            az = sh_z - 12.0 - 7.5 * ph
            ay = 2.6 + 2.2 * swing_a
            ru, rl, wl = ik_2bone(az - sh_z, ay - sh_y, ARM_L1, ARM_L2, wrx_chest, +1)
            sb(f"{pref}_upper_arm", ru, 0.0, -side * 16.0)
            sb(f"{pref}_forearm", min(-4.0, rl), 0.0, 0.0)
            sb(f"{pref}_hand", -88.0 - wl)
            sb(f"{pref}_fingers", 8.0)

            swing_l = max(0.0, math.cos(a + (math.pi if side < 0 else 0.0)))
            lz = hp_z + 8.5 + 6.5 * ph
            ly = 1.6 + 2.0 * swing_l
            lru, lrl, lwl = ik_2bone(lz - hp_z, ly - hp_y, LEG_L1, LEG_L2, torso_rx, -1)
            sb(f"{pref}_thigh", lru, -side * 18.0)
            sb(f"{pref}_shin", max(0.0, lrl))
            sb(f"{pref}_foot", -lwl)
    add("spider_crouch_stalk", 1.4, 14, True, p_spider_crouch)

    # 30. sky_reach_beckon — tall statue stance, left arm dead limp, right arm gently beckons!
    def p_beckon(t, sb):
        beck = math.sin(t * 4 * math.pi)
        sw = math.sin(t * 2 * math.pi)
        sb("pelvis", 0, sw * 2, 0, (0, 0, 0))
        sb("spine_01", 0); sb("spine_02", 1); sb("chest", 1, sw * 3)
        sb("neck", 0); sb("head", 0, -8 + sw * 4); sb("jaw", 20 + abs(beck) * 8)
        sb("R_upper_arm", -72, 10); sb("R_forearm", -24 + beck * 18); sb("R_hand", 10 + beck * 20); sb("R_fingers", -35 - beck * 28)
        sb("L_upper_arm", -1, -3); sb("L_forearm", -3); sb("L_fingers", -4)
        sb("L_thigh", -1); sb("L_shin", 2); sb("L_foot", -1)
        sb("R_thigh", -1); sb("R_shin", 2); sb("R_foot", -1)
    add("sky_reach_beckon", 2.6, 12, True, p_beckon)

    # 31. door_frame_slump — broken-neck sideways lean, BOTH arms hanging dead limp downward!
    def p_slump(t, sb):
        s = math.sin(t * 2 * math.pi)
        sb("pelvis", 1, 14, 0, (0.08, 0, 0))
        sb("spine_01", 2, 14); sb("spine_02", 2, 16 + s * 2); sb("chest", 2, 12)
        sb("neck", -4, 18); sb("head", -4, 28 + s * 4, -10); sb("jaw", 24 + abs(s) * 10)
        sb("L_upper_arm", -1, -3); sb("L_forearm", -3); sb("L_fingers", -4)
        sb("R_upper_arm", -2,  3); sb("R_forearm", -4); sb("R_fingers", -6)
        sb("L_thigh", -4); sb("L_shin", 8); sb("L_foot", -4)
        sb("R_thigh", -3); sb("R_shin", 6); sb("R_foot", -3)
    add("door_frame_slump", 2.8, 10, True, p_slump)

    # 32. frenzy_lunge — rapid grounded claw-flailing ambush sprint (fixed outward ry!)
    def p_frenzy(t, sb):
        a = t * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        sb("pelvis", 18, s * 6, s * 14, (0, 0, 0))
        sb("spine_01", 14); sb("spine_02", 14); sb("chest", 12, s * 8, -s * 18)
        sb("neck", -24); sb("head", -24, s * 12); sb("jaw", 46)
        sb("L_thigh", -44 * s - 12); sb("L_shin", max(0, 58 * c) + 16); sb("L_foot", -8)
        sb("R_thigh",  44 * s - 12); sb("R_shin", max(0, -58 * c) + 16); sb("R_foot", -8)
        sb("L_upper_arm", -86 + 34 * s, 0,  18 + 8 * c); sb("L_forearm", -26 - 18 * max(0.0, -c)); sb("L_fingers", -48)
        sb("R_upper_arm", -86 - 34 * s, 0, -18 - 8 * c); sb("R_forearm", -26 - 18 * max(0.0,  c)); sb("R_fingers", -48)
    add("frenzy_lunge", 0.65, 10, True, p_frenzy)

    # 33. chest_rip_scream — spreads arms WIDE OUT howling silently at the sky!
    def p_chest_scream(t, sb):
        u = math.sin(t * math.pi)
        vib = math.sin(t * 24.0 * math.pi) * 3.5 * u
        sb("pelvis", -6 * u, 0, 0, (0, 0, 0))
        sb("spine_01", -10 * u); sb("spine_02", -12 * u); sb("chest", -14 * u, vib * 0.4)
        sb("neck", -8 * u); sb("head", -10 * u, vib * 1.1); sb("jaw", 46 * u + abs(vib))
        sb("L_upper_arm", -28 * u - 10, -(54 * u + 12)); sb("L_forearm", -30 - 18 * u); sb("L_fingers", -45)
        sb("R_upper_arm", -28 * u - 10,  (54 * u + 12)); sb("R_forearm", -30 - 18 * u); sb("R_fingers", -45)
        sb("L_thigh", -14 * u); sb("L_shin", 26 * u); sb("L_foot", -12 * u)
        sb("R_thigh", -14 * u); sb("R_shin", 26 * u); sb("R_foot", -12 * u)
    add("chest_rip_scream", 2.0, 12, True, p_chest_scream)

    # 34. jerky_stutter_walk — stop-motion mannequin stalk (arms limp down twitching!)
    def p_jerky(t, sb):
        q = math.floor(t * 6.0) / 6.0
        a = q * 2 * math.pi; s = math.sin(a); c = math.cos(a)
        snap = 1.0 if ((int(t * 12) % 2) == 0) else -1.0
        sb("pelvis", 4, s * 6, s * 8, (s * 0.06, 0, 0))
        sb("spine_01", 4, -s * 5); sb("spine_02", 5, s * 6); sb("chest", 4, -s * 7, snap * 4)
        sb("neck", -6, snap * 12); sb("head", -6, snap * 22, -s * 8); sb("jaw", 18 + (18 if snap > 0 else 0))
        sb("L_thigh", -28 * s - 4); sb("L_shin", max(0, 42 * c) + 8); sb("L_foot", -4)
        sb("R_thigh",  28 * s - 4); sb("R_shin", max(0, -42 * c) + 8); sb("R_foot", -4)
        sb("L_upper_arm",  16 * s - 2, -4); sb("L_forearm", -6 - 4 * snap); sb("L_fingers", -6)
        sb("R_upper_arm", -16 * s - 2,  4); sb("R_forearm", -6 + 4 * snap); sb("R_fingers", -6)
    add("jerky_stutter_walk", 1.6, 12, True, p_jerky)

    print("GROUND_CHECK_SAMPLE:", {k: ground_report[k] for k in ("idle", "stalk_walk", "chase_run", "quadruped_sprint", "crawl_tunnel", "ground_drag_crawl", "spider_crouch_stalk", "frenzy_lunge")})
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
                    "hand": {"rotation": {"0.0": [0, 0, 0], "0.4": [-15, 0, 0], "0.95": [-45, 0, 0], "1.4": [-25, 0, 0], "1.8": [0, 0, 0]}},
                    "fingers": {"rotation": {"0.0": [15, 0, 0], "0.4": [22, 0, 0], "0.95": [-68, 0, 0], "1.4": [-75, 0, 0], "1.8": [-45, 0, 0]}},
                },
            }
        },
    }

# ============================================================
# 6. BUILD PACKS (ONLY USER'S OWN AUDIO FROM FOLDERS 9, 10, 11, 12!)
# ============================================================
def build_packs():
    for d in (BP, RP):
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    icon_src = os.path.join(PC_ASSETS, "icon.png")
    shutil.copy2(icon_src, os.path.join(BP, "pack_icon.png"))
    shutil.copy2(icon_src, os.path.join(RP, "pack_icon.png"))

    write_json(os.path.join(BP, "manifest.json"), {
        "format_version": 2,
        "header": {
            "name": "Crimson Stalker v2.3.5 [Behavior]",
            "description": "[v2.3.5] Чуть активнее (неожиданные спавны чаще без спама), фикс ползания через 1 блок, анатомия без палок, ровное плаванье кролем, 1024px, 34 анимации.",
            "uuid": BP_HEADER_UUID,
            "version": [2, 3, 5],
            "min_engine_version": [1, 21, 40],
        },
        "modules": [
            {"type": "data", "uuid": BP_DATA_UUID, "version": [2, 3, 5]},
            {"type": "script", "language": "javascript", "uuid": BP_SCRIPT_UUID, "version": [2, 3, 5], "entry": "scripts/main.js"},
        ],
        "dependencies": [
            {"uuid": RP_HEADER_UUID, "version": [2, 3, 5]},
            {"module_name": "@minecraft/server", "version": "1.15.0"},
        ],
    })

    write_json(os.path.join(RP, "manifest.json"), {
        "format_version": 2,
        "header": {
            "name": "Crimson Stalker v2.3.5 [Resources]",
            "description": "[v2.3.5] Чуть активнее + фикс ползания через 1 блок (руки вперёд, ладони на полу), анатомическая 3D-скульптура, 1024px атлас, ровное плаванье, гуще туман.",
            "uuid": RP_HEADER_UUID,
            "version": [2, 3, 5],
            "min_engine_version": [1, 21, 40],
        },
        "modules": [{"type": "resources", "uuid": RP_RES_UUID, "version": [2, 3, 5]}],
    })

    generate_entity_atlas(os.path.join(RP, "textures", "entity", "hollow_stalker.png"))
    stalker_geo = build_stalker_geo()
    write_json(os.path.join(RP, "models", "entity", "hollow_stalker.geo.json"), stalker_geo)
    write_json(os.path.join(RP, "models", "entity", "chest_hand.geo.json"), build_chest_hand_geo())
    write_json(os.path.join(RP, "models", "blocks", "blood_decal.geo.json"), build_blood_decal_geo())
    stalker_anims = build_all_34_bedrock_animations(stalker_geo)
    write_json(os.path.join(RP, "animations", "hollow_stalker.animation.json"), stalker_anims)
    write_json(os.path.join(RP, "animations", "chest_hand.animation.json"), build_chest_hand_animation())

    # 36 states (0..35) -> 34 unique clips!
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
        ("s_head_twitch",      28, "head_twitch_crack"),
        ("s_drag_crawl",       29, "ground_drag_crawl"),
        ("s_spider_crouch",    30, "spider_crouch_stalk"),
        ("s_beckon",           31, "sky_reach_beckon"),
        ("s_slump",            32, "door_frame_slump"),
        ("s_frenzy",           33, "frenzy_lunge"),
        ("s_chest_scream",     34, "chest_rip_scream"),
        ("s_jerky_walk",       35, "jerky_stutter_walk"),
    ]
    ac_states = {}
    for st_name, st_id, clip in state_map:
        transitions = [{o_name: f"q.property('hollowstalker:state') == {o_id}"} for o_name, o_id, _ in state_map if o_id != st_id]
        anims_list = [clip] if st_id != 1 else [{"stalk_walk": "q.ground_speed > 0.05"}, {"idle": "q.ground_speed <= 0.05"}]
        ac_states[st_name] = {"animations": anims_list, "blend_transition": 0.12, "transitions": transitions}

    write_json(os.path.join(RP, "animation_controllers", "hollow_stalker.animation_controllers.json"), {
        "format_version": "1.10.0",
        "animation_controllers": {"controller.animation.hollow_stalker.main": {"initial_state": "s_stalk_move", "states": ac_states}},
    })
    write_json(os.path.join(RP, "render_controllers", "hollow_stalker.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {"controller.render.hollow_stalker": {
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
            "part_visibility": [{"*": "q.property('hollowstalker:vanish') < 0.94"}],
        }},
    })
    write_json(os.path.join(RP, "render_controllers", "chest_hand.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {"controller.render.chest_hand": {
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        }},
    })

    clip_names = [k.split(".")[-1] for k in stalker_anims["animations"].keys()]
    anim_refs = {name: f"animation.hollow_stalker.{name}" for name in clip_names}
    anim_refs["ctrl"] = "controller.animation.hollow_stalker.main"

    write_json(os.path.join(RP, "entity", "hollow_stalker.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {"description": {
            "identifier": "hollowstalker:hollow_stalker",
            "materials": {"default": "entity_alphatest"},
            "textures": {"default": "textures/entity/hollow_stalker"},
            "geometry": {"default": "geometry.hollow_stalker"},
            "animations": anim_refs,
            "scripts": {"animate": ["ctrl"]},
            "render_controllers": ["controller.render.hollow_stalker"],
            "spawn_egg": {"base_color": "#1A0505", "overlay_color": "#8A0A0A"},
        }},
    })
    write_json(os.path.join(RP, "entity", "chest_hand.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {"description": {
            "identifier": "hollowstalker:chest_hand",
            "materials": {"default": "entity_alphatest"},
            "textures": {"default": "textures/entity/hollow_stalker"},
            "geometry": {"default": "geometry.chest_hand"},
            "animations": {"emerge": "animation.chest_hand.emerge"},
            "scripts": {"animate": ["emerge"]},
            "render_controllers": ["controller.render.chest_hand"],
        }},
    })

    write_json(os.path.join(RP, "fogs", "hollow_horror_fog.json"), {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": "hollowstalker:horror_fog"},
            "distance": {
                "air": {"fog_start": 6.5, "fog_end": 34.0, "fog_color": "#50585C", "render_distance_type": "fixed"},
                "weather": {"fog_start": 4.5, "fog_end": 24.0, "fog_color": "#3C4246", "render_distance_type": "fixed"},
                "water": {"fog_start": 1.5, "fog_end": 11.5, "fog_color": "#101E22", "render_distance_type": "fixed"},
            },
        },
    })

    # ---- AUDIO: STRICTLY ONLY USER-PROVIDED SOUNDS FROM FOLDERS 9, 10, 11, 12! ----
    # ZERO self-synthesized AI-slop sounds!
    sounds_dst = os.path.join(RP, "sounds", "hollowstalker")
    os.makedirs(sounds_dst, exist_ok=True)
    pc_sounds = os.path.join(PC_ASSETS, "sounds")
    sound_defs = {}

    def reg_sound(event_id, src_path, file_stem, category="music", stream=True, vol=1.0):
        if os.path.exists(src_path):
            shutil.copy2(src_path, os.path.join(sounds_dst, f"{file_stem}.ogg"))
        entry = {"name": f"sounds/hollowstalker/{file_stem}", "volume": vol}
        if stream:
            entry["stream"] = True
        sound_defs[event_id] = {"category": category, "sounds": [entry]}

    # Folder 9: approach_1..5
    for i in range(1, 6):
        reg_sound(f"hollowstalker.approach_{i}", os.path.join(pc_sounds, f"approach_{i}.ogg"), f"approach_{i}", "music", True, 0.95)
    # Folder 10: ambient loop
    reg_sound("hollowstalker.gameplay_ambient", os.path.join(pc_sounds, "gameplay_ambient_1.ogg"), "gameplay_ambient_1", "music", True, 0.55)
    # Folder 11: door break bang
    reg_sound("hollowstalker.door_bang", os.path.join(pc_sounds, "door_bang.ogg"), "door_bang", "hostile", False, 1.4)
    # Folder 12: book "I SEE YOU" (plays ONCE when title appears, stops when title vanishes!)
    reg_sound("hollowstalker.book_i_see_you", os.path.join(CUSTOM_AUDIO, "book_i_see_you.ogg"), "book_i_see_you", "music", True, 1.0)
    # Folder 13: screamer jumpscare (half-life-skrimer.mp3) — instant full-loudness playback!
    reg_sound("hollowstalker.screamer_jump", os.path.join(CUSTOM_AUDIO, "screamer_jump.ogg"), "screamer_jump", "ui", False, 1.4)

    write_json(os.path.join(RP, "sounds", "sound_definitions.json"), {
        "format_version": "1.14.0",
        "sound_definitions": sound_defs,
    })

    # Classic old textures + custom blood decals + book icon
    blocks_dst = os.path.join(RP, "textures", "blocks")
    items_dst = os.path.join(RP, "textures", "items")
    cmap_dst = os.path.join(RP, "textures", "colormap")
    os.makedirs(blocks_dst, exist_ok=True); os.makedirs(items_dst, exist_ok=True); os.makedirs(cmap_dst, exist_ok=True)
    for bname in ("blood_splatter", "blood_trail", "blood_pool"):
        shutil.copy2(os.path.join(PC_ASSETS, "textures", "block", f"{bname}.png"), os.path.join(blocks_dst, f"{bname}.png"))
    generate_iseeyou_book_icon(os.path.join(items_dst, "iseeyou_book.png"))
    for cm in ("grass.png", "foliage.png"):
        src = os.path.join(PC_CLASSIC, "colormap", cm)
        if os.path.exists(src): shutil.copy2(src, os.path.join(cmap_dst, cm))

    java_to_bedrock_blocks = {
        "grass_block_top.png": "grass_top.png", "grass_block_side.png": "grass_side_carried.png",
        "dirt.png": "dirt.png", "coarse_dirt.png": "coarse_dirt.png",
        "podzol_top.png": "dirt_podzol_top.png", "podzol_side.png": "dirt_podzol_side.png",
        "stone.png": "stone.png", "cobblestone.png": "cobblestone.png", "mossy_cobblestone.png": "cobblestone_mossy.png",
        "stone_bricks.png": "stonebrick.png", "cracked_stone_bricks.png": "stonebrick_cracked.png", "mossy_stone_bricks.png": "stonebrick_mossy.png",
        "bedrock.png": "bedrock.png", "sand.png": "sand.png", "gravel.png": "gravel.png",
        "oak_planks.png": "planks_oak.png", "spruce_planks.png": "planks_spruce.png", "birch_planks.png": "planks_birch.png", "dark_oak_planks.png": "planks_big_oak.png",
        "oak_log.png": "log_oak.png", "oak_log_top.png": "log_oak_top.png", "spruce_log.png": "log_spruce.png", "spruce_log_top.png": "log_spruce_top.png",
        "birch_log.png": "log_birch.png", "birch_log_top.png": "log_birch_top.png", "dark_oak_log.png": "log_big_oak.png", "dark_oak_log_top.png": "log_big_oak_top.png",
        "oak_leaves.png": "leaves_oak.png", "spruce_leaves.png": "leaves_spruce.png", "birch_leaves.png": "leaves_birch.png",
        "glass.png": "glass.png", "bricks.png": "brick.png", "bookshelf.png": "bookshelf.png",
        "obsidian.png": "obsidian.png", "netherrack.png": "netherrack.png", "glowstone.png": "glowstone.png",
        "coal_ore.png": "coal_ore.png", "iron_ore.png": "iron_ore.png", "gold_ore.png": "gold_ore.png",
        "diamond_ore.png": "diamond_ore.png", "redstone_ore.png": "redstone_ore.png", "lapis_ore.png": "lapis_ore.png",
        "crafting_table_top.png": "crafting_table_top.png", "crafting_table_front.png": "crafting_table_front.png", "crafting_table_side.png": "crafting_table_side.png",
        "furnace_front.png": "furnace_front_off.png", "furnace_front_on.png": "furnace_front_on.png", "furnace_side.png": "furnace_side.png", "furnace_top.png": "furnace_top.png",
        "oak_door_bottom.png": "door_wood_lower.png", "oak_door_top.png": "door_wood_upper.png",
        "spruce_door_bottom.png": "door_spruce_lower.png", "spruce_door_top.png": "door_spruce_upper.png",
        "dark_oak_door_bottom.png": "door_dark_oak_lower.png", "dark_oak_door_top.png": "door_dark_oak_upper.png",
        "oak_trapdoor.png": "trapdoor.png", "spruce_trapdoor.png": "spruce_trapdoor.png",
        "cobweb.png": "web.png", "ladder.png": "ladder.png", "torch.png": "torch_on.png",
        "tnt_side.png": "tnt_side.png", "tnt_top.png": "tnt_top.png", "cactus_side.png": "cactus_side.png", "cactus_top.png": "cactus_top.png",
        "clay.png": "clay.png", "snow.png": "snow.png", "ice.png": "ice.png", "soul_sand.png": "soul_sand.png",
    }
    copied_blocks = 0
    for jname, bname in java_to_bedrock_blocks.items():
        src = os.path.join(PC_CLASSIC, "block", jname)
        if os.path.exists(src): shutil.copy2(src, os.path.join(blocks_dst, bname)); copied_blocks += 1

    java_to_bedrock_items = {
        "wooden_sword.png": "wood_sword.png", "stone_sword.png": "stone_sword.png", "iron_sword.png": "iron_sword.png", "diamond_sword.png": "diamond_sword.png",
        "wooden_pickaxe.png": "wood_pickaxe.png", "stone_pickaxe.png": "stone_pickaxe.png", "iron_pickaxe.png": "iron_pickaxe.png", "diamond_pickaxe.png": "diamond_pickaxe.png",
        "wooden_axe.png": "wood_axe.png", "stone_axe.png": "stone_axe.png", "iron_axe.png": "iron_axe.png", "diamond_axe.png": "diamond_axe.png",
        "apple.png": "apple.png", "bread.png": "bread.png", "coal.png": "coal.png", "iron_ingot.png": "iron_ingot.png", "gold_ingot.png": "gold_ingot.png",
        "diamond.png": "diamond.png", "bone.png": "bone.png", "rotten_flesh.png": "rotten_flesh.png", "stick.png": "stick.png", "string.png": "string.png",
        "flint_and_steel.png": "flint_and_steel.png", "bucket.png": "bucket_empty.png", "water_bucket.png": "bucket_water.png",
        "book.png": "book_normal.png", "written_book.png": "book_written.png",
    }
    copied_items = 0
    for jname, bname in java_to_bedrock_items.items():
        src = os.path.join(PC_CLASSIC, "item", jname)
        if os.path.exists(src): shutil.copy2(src, os.path.join(items_dst, bname)); copied_items += 1

    write_json(os.path.join(RP, "textures", "terrain_texture.json"), {
        "resource_pack_name": "hollowstalker", "texture_name": "atlas.terrain",
        "texture_data": {
            "hollowstalker_blood_splatter": {"textures": "textures/blocks/blood_splatter"},
            "hollowstalker_blood_trail": {"textures": "textures/blocks/blood_trail"},
            "hollowstalker_blood_pool": {"textures": "textures/blocks/blood_pool"},
        },
    })
    write_json(os.path.join(RP, "textures", "item_texture.json"), {
        "resource_pack_name": "hollowstalker", "texture_name": "atlas.items",
        "texture_data": {"hollowstalker_iseeyou_book": {"textures": "textures/items/iseeyou_book"}},
    })

    ui_tex_dir = os.path.join(RP, "textures", "ui")
    os.makedirs(ui_tex_dir, exist_ok=True)
    generate_vhs_overlay_png(os.path.join(ui_tex_dir, "vhs_overlay.png"))
    shutil.copy2(os.path.join(PC_ASSETS, "textures", "gui", "screamer_face.png"), os.path.join(ui_tex_dir, "screamer_face.png"))
    write_json(os.path.join(RP, "ui", "hud_screen.json"), {
        "namespace": "hud",
        "hollow_vhs_overlay": {"type": "image", "texture": "textures/ui/vhs_overlay", "layer": -2, "size": ["100%", "100%"], "fill": True, "alpha": 0.84, "ignored": False},
        "hollow_screamer_overlay": {
            "type": "panel", "layer": 160, "size": ["100%", "100%"], "visible": False,
            "controls": [{"screamer_bg": {"type": "image", "texture": "textures/ui/screamer_face", "size": ["100%", "100%"], "fill": True, "layer": 161}}],
            "bindings": [{"binding_name": "#hud_title_text_string"}, {"binding_type": "view", "source_property_name": "(#hud_title_text_string = '§h§s§c§r')", "target_property_name": "#visible"}],
        },
        "root_panel": {"modifications": [{"array_name": "controls", "operation": "insert_front", "value": [
            {"hollow_vhs_overlay@hud.hollow_vhs_overlay": {}},
            {"hollow_screamer_overlay@hud.hollow_screamer_overlay": {}},
        ]}]},
    })

    write_text(os.path.join(RP, "texts", "en_US.lang"), "\n".join([
        "entity.hollowstalker:hollow_stalker.name=Crimson Stalker",
        "item.spawn_egg.entity.hollowstalker:hollow_stalker.name=Spawn Crimson Stalker",
        "entity.hollowstalker:chest_hand.name=Chest Hand",
        "tile.hollowstalker:blood_splatter.name=Blood Splatter",
        "tile.hollowstalker:blood_trail.name=Blood Trail",
        "tile.hollowstalker:blood_pool.name=Blood Pool",
        "item.hollowstalker:iseeyou_book.name=...",
    ]) + "\n")
    write_text(os.path.join(RP, "texts", "ru_RU.lang"), "\n".join([
        "entity.hollowstalker:hollow_stalker.name=Багровый Преследователь",
        "item.spawn_egg.entity.hollowstalker:hollow_stalker.name=Яйцо призыва Багрового Преследователя",
        "entity.hollowstalker:chest_hand.name=Рука из сундука",
        "tile.hollowstalker:blood_splatter.name=Брызги крови",
        "tile.hollowstalker:blood_trail.name=Кровавый след",
        "tile.hollowstalker:blood_pool.name=Лужа крови",
        "item.hollowstalker:iseeyou_book.name=...",
    ]) + "\n")
    write_json(os.path.join(RP, "texts", "languages.json"), ["en_US", "ru_RU"])

    # ---- BP ENTITY (NO jumping in quadruped mode! range [0, 35] for 34 clips!) ----
    write_json(os.path.join(BP, "entities", "hollow_stalker.json"), {
        "format_version": "1.20.80",
        "minecraft:entity": {
            "description": {
                "identifier": "hollowstalker:hollow_stalker",
                "is_spawnable": True,
                "is_summonable": True,
                "is_experimental": False,
                "properties": {
                    "hollowstalker:state": {"type": "int", "range": [0, 35], "default": 1, "client_sync": True},
                    "hollowstalker:vanish": {"type": "float", "range": [0.0, 1.0], "default": 0.0, "client_sync": True},
                },
            },
            "component_groups": {
                "hollowstalker:dims_standing": {"minecraft:collision_box": {"width": 0.50, "height": 1.72}},
                "hollowstalker:dims_squeeze":  {"minecraft:collision_box": {"width": 0.38, "height": 1.60}},
                "hollowstalker:dims_quad":     {"minecraft:collision_box": {"width": 0.50, "height": 1.05}},
                "hollowstalker:dims_crawl":    {"minecraft:collision_box": {"width": 0.48, "height": 0.72}},
                "hs:ai_frozen": {"minecraft:movement": {"value": 0.0}},
                "hs:ai_stalk": {
                    "minecraft:movement": {"value": 0.22},
                    "minecraft:jump.static": {},
                    "minecraft:behavior.nearest_attackable_target": {
                        "priority": 1, "must_see": False, "within_radius": 96.0,
                        "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 96.0}],
                    },
                    "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.0, "track_target": True},
                },
                "hs:ai_chase": {
                    "minecraft:movement": {"value": 0.42},
                    "minecraft:jump.static": {},
                    "minecraft:behavior.nearest_attackable_target": {
                        "priority": 1, "must_see": False, "within_radius": 96.0,
                        "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 96.0}],
                    },
                    "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.0, "track_target": True},
                },
                # Quadruped driven smoothly via grounded script movement (NO random jumping!)
                "hs:ai_quad": {"minecraft:movement": {"value": 0.0}},
            },
            "components": {
                "minecraft:type_family": {"family": ["hollow_stalker", "mob"]},
                "minecraft:collision_box": {"width": 0.50, "height": 1.72},
                "minecraft:health": {"value": 9999, "max": 9999},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_air": True, "breathes_water": True},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": False}]},
                "minecraft:follow_range": {"value": 96, "max": 96},
                "minecraft:movement.basic": {},
                "minecraft:can_climb": {},
                "minecraft:navigation.walk": {
                    "can_path_over_water": True, "avoid_water": False, "avoid_damage_blocks": True,
                    "can_pass_doors": False, "can_open_doors": False, "can_break_doors": False,
                    "avoid_portals": True, "can_walk": True,
                },
                "minecraft:attack": {"damage": 0},
                "minecraft:physics": {"has_gravity": True, "has_collision": True},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:persistent": {},
            },
            "events": {
                "minecraft:entity_spawned": {"add": {"component_groups": ["hs:ai_frozen"]}},
                "hs:to_stalk": {"remove": {"component_groups": ["hs:ai_chase", "hs:ai_quad", "hs:ai_frozen"]}, "add": {"component_groups": ["hs:ai_stalk"]}},
                "hs:to_chase": {"remove": {"component_groups": ["hs:ai_stalk", "hs:ai_quad", "hs:ai_frozen"]}, "add": {"component_groups": ["hs:ai_chase"]}},
                "hs:to_quad": {"remove": {"component_groups": ["hs:ai_stalk", "hs:ai_chase", "hs:ai_frozen"]}, "add": {"component_groups": ["hs:ai_quad"]}},
                "hs:to_frozen": {"remove": {"component_groups": ["hs:ai_stalk", "hs:ai_chase", "hs:ai_quad"]}, "add": {"component_groups": ["hs:ai_frozen"]}},
                "hollowstalker:set_standing": {"remove": {"component_groups": ["hollowstalker:dims_squeeze", "hollowstalker:dims_quad", "hollowstalker:dims_crawl"]}, "add": {"component_groups": ["hollowstalker:dims_standing"]}},
                "hollowstalker:set_squeeze": {"remove": {"component_groups": ["hollowstalker:dims_standing", "hollowstalker:dims_quad", "hollowstalker:dims_crawl"]}, "add": {"component_groups": ["hollowstalker:dims_squeeze"]}},
                "hollowstalker:set_quad": {"remove": {"component_groups": ["hollowstalker:dims_standing", "hollowstalker:dims_squeeze", "hollowstalker:dims_crawl"]}, "add": {"component_groups": ["hollowstalker:dims_quad"]}},
                "hollowstalker:set_crawl": {"remove": {"component_groups": ["hollowstalker:dims_standing", "hollowstalker:dims_squeeze", "hollowstalker:dims_quad"]}, "add": {"component_groups": ["hollowstalker:dims_crawl"]}},
            },
        },
    })

    write_json(os.path.join(BP, "entities", "chest_hand.json"), {
        "format_version": "1.20.80",
        "minecraft:entity": {
            "description": {"identifier": "hollowstalker:chest_hand", "is_spawnable": False, "is_summonable": True, "is_experimental": False},
            "components": {
                "minecraft:collision_box": {"width": 0.4, "height": 0.8},
                "minecraft:health": {"value": 999, "max": 999},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": False}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            },
        },
    })

    for bname in ("blood_splatter", "blood_trail", "blood_pool"):
        write_json(os.path.join(BP, "blocks", f"{bname}.json"), {
            "format_version": "1.20.80",
            "minecraft:block": {
                "description": {"identifier": f"hollowstalker:{bname}", "menu_category": {"category": "construction"}},
                "components": {
                    "minecraft:collision_box": False,
                    "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 1, 16]},
                    "minecraft:geometry": "geometry.blood_decal",
                    "minecraft:material_instances": {"*": {"texture": f"hollowstalker_{bname}", "render_method": "alpha_test", "ambient_occlusion": False}},
                    "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.05},
                    "minecraft:light_dampening": 0,
                },
            },
        })

    write_json(os.path.join(BP, "items", "iseeyou_book.json"), {
        "format_version": "1.20.80",
        "minecraft:item": {
            "description": {"identifier": "hollowstalker:iseeyou_book", "menu_category": {"category": "items"}},
            "components": {
                "minecraft:icon": {"textures": {"default": "hollowstalker_iseeyou_book"}},
                "minecraft:max_stack_size": 1,
                "minecraft:display_name": {"value": "item.hollowstalker:iseeyou_book.name"},
            },
        },
    })

    scripts_src = os.path.join(OUT_ROOT, "scripts_src")
    scripts_dst = os.path.join(BP, "scripts")
    if os.path.isdir(scripts_src):
        shutil.copytree(scripts_src, scripts_dst, dirs_exist_ok=True)
    else:
        os.makedirs(scripts_dst, exist_ok=True)

    return {
        "bp": BP, "rp": RP, "sounds": len(sound_defs),
        "classic_blocks": copied_blocks, "classic_items": copied_items,
        "animations": len(clip_names),
    }

if __name__ == "__main__":
    print(build_packs())
