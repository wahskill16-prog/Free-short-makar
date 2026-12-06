"""Agent 4: Auto-editor with Ken Burns motion, smooth xfade transitions, & warm royalty-free cinematic music."""
import math
import os
import struct
import subprocess
import textwrap
import wave
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920

FONT_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]

def _load_font(size):
    for p in FONT_BOLD:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def _hex_rgb(h: str, alpha: int | None = None):
    h = h.lstrip("#")
    rgb = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    return rgb if alpha is None else (*rgb, alpha)

def generate_cinematic_music_wav(out_wav: str, duration_s: float):
    """Synthesizes a warm, emotional 100% royalty-free cinematic piano-pad chord progression (Am -> F -> C -> G)."""
    sr = 22050
    n_samples = int(duration_s * sr)
    chords = [
        (110.00, 220.00, 261.63, 329.63),  # Am
        (87.31,  174.61, 220.00, 261.63),  # F
        (130.81, 261.63, 329.63, 392.00),  # C
        (98.00,  196.00, 246.94, 293.66),  # G
    ]
    bar_s = 3.2
    buf = bytearray()
    for i in range(n_samples):
        t = i / sr
        bar_idx = int(t // bar_s) % len(chords)
        bar_t = t % bar_s
        chord = chords[bar_idx]
        # Warm mellow pad envelope
        pad_env = min(1.0, bar_t / 0.35) * min(1.0, (bar_s - bar_t) / 0.35)
        pad = sum(math.sin(2.0 * math.pi * f * t) for f in chord) * 0.14 * pad_env
        # Gentle soft Rhodes/piano arpeggio plucks every 0.8s
        note_i = int(bar_t // 0.8) % len(chord)
        note_t = bar_t % 0.8
        nf = chord[note_i] * 2.0
        pluck_env = math.exp(-note_t * 4.5) * min(1.0, note_t / 0.015)
        pluck = (math.sin(2.0 * math.pi * nf * t) + 0.3 * math.sin(4.0 * math.pi * nf * t)) * 0.18 * pluck_env
        # Global fade in/out
        g_env = min(1.0, t / 0.8) * min(1.0, max(0.0, (duration_s - t) / 1.2))
        val = max(-0.95, min(0.95, (pad + pluck) * g_env * 0.55))
        buf += struct.pack("<h", int(val * 32767))
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(buf))

def prepare_clean_art(src_path: str, out_path: str):
    im = Image.open(src_path).convert("RGB")
    iw, ih = im.size
    im = im.crop((0, 0, iw, int(ih * 0.92)))
    tw, th = 1200, 2134
    scale = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.Resampling.LANCZOS)
    left = (im.width - tw) // 2
    top = (im.height - th) // 2
    im.crop((left, top, left + tw, top + th)).save(out_path, quality=92)

def render_caption_overlay(asset: dict, total: int, mode_cfg: dict, style_cfg: dict, out_png: str, has_art: bool):
    accent = _hex_rgb(style_cfg.get("accent_hex", "#D6A85C"))
    bg = _hex_rgb(style_cfg.get("bg_hex", "#101114"))

    if has_art:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        for y in range(0, 420, 8):
            a = int(145 * (1.0 - y / 420.0))
            draw.rectangle([0, y, W, y + 8], fill=(0, 0, 0, a))
        for y in range(960, H, 8):
            t = (y - 960) / (H - 960)
            a = int(min(215, 215 * t))
            draw.rectangle([0, y, W, y + 8], fill=(0, 0, 0, a))
    else:
        img = Image.new("RGBA", (W, H), (*bg, 255))
        draw = ImageDraw.Draw(img)

    sc = asset["scene"]
    idx = asset["index"]
    cx = 490

    seg_w, gap = 135, 14
    sx = cx - (total * seg_w + (total - 1) * gap) // 2
    for i in range(1, total + 1):
        x1 = sx + (i - 1) * (seg_w + gap)
        col = (*accent, 255) if i <= idx else (255, 255, 255, 85)
        draw.rounded_rectangle([x1, 258, x1 + seg_w, 268], radius=5, fill=col)

    f_head = _load_font(54)
    headline = (sc.get("headline") or "").upper()
    head_lines = textwrap.wrap(headline, width=18)[:2]
    y_h = 335
    for line in head_lines:
        bbox = draw.textbbox((0, 0), line, font=f_head)
        tw = bbox[2] - bbox[0]
        draw.rounded_rectangle([cx - tw // 2 - 26, y_h - 36, cx + tw // 2 + 26, y_h + 36], radius=16, fill=(10, 12, 16, 200), outline=(*accent, 230), width=3)
        draw.text((cx, y_h), line, font=f_head, fill=(255, 255, 255, 255), anchor="mm")
        y_h += 86

    f_cap = _load_font(46)
    cap_lines = textwrap.wrap(sc.get("spoken") or "", width=26)[:4]
    if cap_lines:
        box_h = len(cap_lines) * 58 + 40
        box_y = 1110
        draw.rounded_rectangle([76, box_y, 904, box_y + box_h], radius=24, fill=(10, 12, 16, 185))
        cy = box_y + 46
        for line in cap_lines:
            draw.text((490, cy), line, font=f_cap, fill=(255, 255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, 240))
            cy += 58
        sig_y = box_y + box_h + 44
    else:
        sig_y = 1365

    draw.text((cx, sig_y), mode_cfg.get("brand_name", "WAHSKILL."), font=_load_font(32), fill=(*accent, 235), anchor="mm")
    img.save(out_png)

def build_video(assets: list[dict], script_data: dict, mode_cfg: dict, style_cfg: dict, work_dir: str, out_mp4: str):
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    seg_paths = []
    durs = []
    total = len(assets)

    for a in assets:
        idx = a["index"]
        dur = a["duration"]
        durs.append(dur)
        frames = max(30, int(dur * 30))
        seg_mp4 = os.path.join(work_dir, f"seg_{idx:02d}.mp4")
        ov_png = os.path.join(work_dir, f"ov_{idx:02d}.png")
        has_art = bool(a.get("art_image") and os.path.exists(a["art_image"]))
        render_caption_overlay(a, total, mode_cfg, style_cfg, ov_png, has_art=has_art)

        if has_art:
            clean_art = os.path.join(work_dir, f"clean_art_{idx:02d}.jpg")
            prepare_clean_art(a["art_image"], clean_art)
            if idx % 2 == 1:
                zp = f"zoompan=z='min(zoom+0.0009,1.10)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps=30"
            else:
                zp = f"zoompan=z='if(lte(on,1),1.10,max(1.0,zoom-0.0009))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps=30"
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1", "-i", clean_art,
                "-loop", "1", "-i", ov_png,
                "-i", a["audio"],
                "-filter_complex",
                f"[0:v]{zp},format=rgba[bg];[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[v]",
                "-map", "[v]", "-map", "2:a",
                "-t", f"{dur:.2f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                seg_mp4,
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1", "-i", ov_png,
                "-i", a["audio"],
                "-filter_complex", f"[0:v]scale={W}:{H},fps=30,format=yuv420p[v]",
                "-map", "[v]", "-map", "1:a",
                "-t", f"{dur:.2f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                seg_mp4,
            ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        seg_paths.append(seg_mp4)

    # Smooth animated xfade transitions (0.35s dissolve / smoothleft) between scenes
    xf = 0.35
    raw_mp4 = os.path.join(work_dir, "raw_xfade.mp4")
    if len(seg_paths) == 1:
        raw_mp4 = seg_paths[0]
        total_dur = durs[0]
    else:
        inputs = []
        for p in seg_paths:
            inputs += ["-i", p]
        v_filters = []
        a_filters = []
        transitions = ["fade", "smoothleft", "dissolve", "smoothup"]
        offset = durs[0] - xf
        prev_v, prev_a = "[0:v]", "[0:a]"
        for i in range(1, len(seg_paths)):
            tr = transitions[(i - 1) % len(transitions)]
            out_v = f"[v{i}]" if i < len(seg_paths) - 1 else "[vout]"
            out_a = f"[a{i}]" if i < len(seg_paths) - 1 else "[aout]"
            v_filters.append(f"{prev_v}[{i}:v]xfade=transition={tr}:duration={xf}:offset={offset:.2f}{out_v}")
            a_filters.append(f"{prev_a}[{i}:a]acrossfade=d={xf}{out_a}")
            prev_v, prev_a = out_v, out_a
            if i < len(seg_paths) - 1:
                offset += durs[i] - xf
        total_dur = sum(durs) - xf * (len(seg_paths) - 1)
        subprocess.run(
            ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(v_filters + a_filters),
             "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
             "-c:a", "aac", "-b:a", "128k", raw_mp4],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    # Generate warm emotional royalty-free piano-pad music & mix cleanly under voiceover (-14 LUFS)
    music_wav = os.path.join(work_dir, "cinematic_bed.wav")
    generate_cinematic_music_wav(music_wav, total_dur + 0.5)
    subprocess.run([
        "ffmpeg", "-y",
        "-i", raw_mp4,
        "-i", music_wav,
        "-filter_complex",
        "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[vo];"
        "[1:a]aresample=44100,volume=0.22[bed];"
        "[vo][bed]amix=inputs=2:duration=first:dropout_transition=1[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        out_mp4,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[Agent 4] Rendered animated Short with xfade + cinematic music: {out_mp4} ({total_dur:.1f}s)")
