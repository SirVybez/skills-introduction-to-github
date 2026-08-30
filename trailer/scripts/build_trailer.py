#!/usr/bin/env python3
"""Build the 60-second HORIZON LOCK concept trailer.

The script creates an original synthetic score, assembles the narration cues,
adds slow cinematic camera motion to the generated stills, and renders the
final H.264/AAC trailer.
"""

from __future__ import annotations

import array
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import wave

ROOT = Path(__file__).resolve().parents[2]
TRAILER = ROOT / "trailer"
ASSETS = TRAILER / "assets"
AUDIO = TRAILER / "audio"
WORK = TRAILER / ".work"
OUTPUT = TRAILER / "Horizon-Lock-Trailer.mp4"
FPS = 24
SAMPLE_RATE = 48_000
DURATION = 60.0
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def find_ffmpeg() -> str:
    override = os.environ.get("FFMPEG")
    if override:
        return override
    system = shutil.which("ffmpeg")
    if system:
        return system
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise SystemExit(
            "ffmpeg is required. Install ffmpeg, or run "
            "`python -m pip install imageio-ffmpeg`."
        ) from exc


def run(command: list[str]) -> None:
    print("+", " ".join(command))
    subprocess.run(command, cwd=ROOT, check=True)


def make_score(path: Path) -> None:
    """Synthesize an original cinematic pulse-and-drone score as PCM."""
    path.parent.mkdir(parents=True, exist_ok=True)
    total_frames = int(DURATION * SAMPLE_RATE)
    chord_roots = [
        (0, 36.71),   # D
        (8, 29.14),   # B-flat
        (16, 43.65),  # F
        (24, 32.70),  # C
        (32, 36.71),
        (40, 29.14),
        (48, 32.70),
        (54, 36.71),
    ]
    impacts = [(0.15, 0.50), (10, 0.45), (15, 0.42), (20, 0.44),
               (25, 0.55), (30, 0.50), (35, 0.56), (40, 0.62),
               (45, 0.54), (50, 0.68), (54, 0.95)]
    braams = [(9.8, 0.32), (24.8, 0.38), (39.8, 0.42), (53.95, 0.72)]
    beat = 60.0 / 96.0
    sequence = [146.83, 174.61, 220.00, 174.61, 146.83, 220.00, 261.63, 220.00]
    rng_state = 0x5EED1234

    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        chunk = array.array("h")

        root_index = 0
        for frame in range(total_frames):
            t = frame / SAMPLE_RATE
            while (root_index + 1 < len(chord_roots)
                   and t >= chord_roots[root_index + 1][0]):
                root_index += 1
            root = chord_roots[root_index][1]

            # Deterministic wide-band texture for rain, risers, and impacts.
            rng_state = (1664525 * rng_state + 1013904223) & 0xFFFFFFFF
            noise = ((rng_state >> 8) / 8_388_607.5) - 1.0

            # Dark orchestral drone with slowly moving stereo harmonics.
            drone_env = min(1.0, t / 2.2)
            drone = (
                0.080 * math.sin(math.tau * root * t)
                + 0.042 * math.sin(math.tau * root * 1.5 * t + 0.7)
                + 0.025 * math.sin(math.tau * root * 2.0 * t + 1.8)
                + 0.015 * math.sin(math.tau * root * 3.0 * t + 0.2)
            ) * drone_env
            air = 0.009 * noise * (0.35 + 0.65 * min(1.0, t / 18.0))

            # Heartbeat first, then a driving 96 BPM hybrid-percussion pulse.
            pulse_beat = 1.25 if t < 12 else beat
            pulse_phase = t % pulse_beat
            pulse_env = math.exp(-pulse_phase * (10.5 if t < 12 else 13.0))
            pulse_strength = 0.09 if t < 12 else 0.11 + 0.10 * min(1.0, (t - 12) / 34)
            kick_freq = 52.0 + 42.0 * math.exp(-pulse_phase * 18.0)
            pulse = pulse_strength * pulse_env * math.sin(math.tau * kick_freq * pulse_phase)

            # Urgent string/synth ostinato enters for the chase.
            ost = 0.0
            if 21.5 <= t < 53.25:
                step_length = beat / 2.0
                step = int((t - 21.5) / step_length)
                local = (t - 21.5) % step_length
                freq = sequence[step % len(sequence)]
                env = math.exp(-local * 9.5)
                build = min(1.0, (t - 21.5) / 8.0)
                ost = build * env * (
                    0.037 * math.sin(math.tau * freq * local)
                    + 0.019 * math.sin(math.tau * freq * 2.0 * local + 0.4)
                )

            # Transition impacts and sub drops.
            impact = 0.0
            for event, strength in impacts:
                dt = t - event
                if 0.0 <= dt < 1.35:
                    body_phase = 58.0 * dt - 13.0 * dt * dt
                    impact += strength * (
                        0.30 * math.sin(math.tau * body_phase) * math.exp(-2.8 * dt)
                        + 0.07 * noise * math.exp(-9.0 * dt)
                    )
                # Short pre-cut whoosh.
                lead = t - (event - 0.65)
                if 0.0 <= lead < 0.65:
                    rise = lead / 0.65
                    impact += strength * 0.026 * noise * rise * rise

            # Long brass-like trailer hits.
            braam = 0.0
            for event, strength in braams:
                dt = t - event
                if 0.0 <= dt < 3.2:
                    env = (1.0 - math.exp(-dt * 15.0)) * math.exp(-dt * 0.85)
                    braam += strength * env * (
                        0.21 * math.sin(math.tau * 43.65 * dt)
                        + 0.10 * math.sin(math.tau * 65.41 * dt + 0.3)
                        + 0.045 * math.sin(math.tau * 87.31 * dt + 1.1)
                    )

            # Noise-and-tone risers build into the leap and final title.
            riser = 0.0
            for start, end, strength in [(32.5, 40.0, 0.06), (46.0, 54.0, 0.10)]:
                if start <= t < end:
                    p = (t - start) / (end - start)
                    chirp_phase = 180.0 * (t - start) + 420.0 * p * p
                    riser += strength * p * p * (
                        0.65 * noise + 0.35 * math.sin(math.tau * chirp_phase)
                    )

            # Clock ticks reinforce the countdown without dominating dialogue.
            tick = 0.0
            if 14.0 <= t < 53.2:
                tick_phase = (t - 14.0) % beat
                if tick_phase < 0.025:
                    tick = 0.032 * math.exp(-tick_phase * 150.0) * (
                        math.sin(math.tau * 1800.0 * tick_phase)
                        + 0.5 * noise
                    )

            base = drone + pulse + ost + impact + braam + riser + tick
            # A near-silence before the title hit creates the trailer drop.
            if 53.15 <= t < 53.92:
                base *= 0.12
                air *= 0.20
            end_fade = min(1.0, max(0.0, (60.0 - t) / 1.0))
            start_fade = min(1.0, t / 0.35)
            master = end_fade * start_fade
            left = (base + air + 0.006 * math.sin(math.tau * (root * 2.01) * t)) * master
            right = (base - air + 0.006 * math.sin(math.tau * (root * 1.99) * t + 0.7)) * master
            left = max(-0.96, min(0.96, left))
            right = max(-0.96, min(0.96, right))
            chunk.append(int(left * 32767))
            chunk.append(int(right * 32767))

            if len(chunk) >= 96_000:
                output.writeframes(chunk.tobytes())
                chunk = array.array("h")
        if chunk:
            output.writeframes(chunk.tobytes())


def make_title_cards() -> tuple[Path, Path]:
    convert = shutil.which("convert")
    if not convert:
        raise SystemExit("ImageMagick `convert` is required to create title cards.")
    tagline = WORK / "tagline-card.png"
    title = WORK / "title-card.png"

    run([
        convert,
        str(ASSETS / "shot-02-storm-city.png"),
        "-resize", "1280x720^", "-gravity", "center", "-extent", "1280x720",
        "-fill", "#02050baa", "-colorize", "58%",
        "-font", FONT_BOLD, "-pointsize", "38", "-kerning", "6",
        "-fill", "#f4f6f8", "-gravity", "center", "-annotate", "+0-12",
        "WHEN THE SKY BECOMES A WEAPON",
        "-font", FONT, "-pointsize", "18", "-kerning", "5", "-fill", "#d34d49",
        "-annotate", "+0+52", "COURAGE IS THE ONLY OVERRIDE",
        str(tagline),
    ])

    run([
        convert,
        "-size", "1280x720", "radial-gradient:#35101c-#030609",
        "-fill", "#05080dbb", "-colorize", "38%",
        "-stroke", "#d83c38", "-strokewidth", "2", "-draw", "line 292,319 988,319",
        "-font", FONT_BOLD, "-pointsize", "82", "-kerning", "8",
        "-stroke", "#d23a35", "-strokewidth", "1", "-fill", "#f5f7f8",
        "-gravity", "center", "-annotate", "+0-14", "HORIZON LOCK",
        "-font", FONT, "-pointsize", "21", "-kerning", "7", "-stroke", "none",
        "-fill", "#d9dde1", "-annotate", "+0+82", "THE COUNTDOWN BEGINS",
        "-font", FONT, "-pointsize", "13", "-kerning", "4", "-fill", "#9ca3aa",
        "-gravity", "south", "-annotate", "+0+48", "AN ORIGINAL ACTION THRILLER",
        str(title),
    ])
    return tagline, title


def make_narration(ffmpeg: str, path: Path) -> None:
    cues = [
        ("vo-01.mp3", 2_500),
        ("vo-02.mp3", 10_000),
        ("vo-03.mp3", 18_000),
        ("vo-04.mp3", 24_500),
        ("vo-05.mp3", 35_500),
        ("vo-06.mp3", 43_000),
        ("vo-07.mp3", 54_800),
        ("vo-08.mp3", 57_500),
    ]
    command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "warning"]
    for name, _ in cues:
        command += ["-i", str(AUDIO / name)]
    filters = []
    labels = []
    for index, (_, delay) in enumerate(cues):
        label = f"v{index}"
        filters.append(f"[{index}:a]adelay={delay}:all=1[{label}]")
        labels.append(f"[{label}]")
    filters.append(
        "".join(labels)
        + f"amix=inputs={len(cues)}:duration=longest:normalize=0,"
          "apad=whole_dur=60,atrim=0:60,"
          "loudnorm=I=-16:TP=-2:LRA=7[narration]"
    )
    command += [
        "-filter_complex", ";".join(filters),
        "-map", "[narration]", "-c:a", "pcm_s16le", str(path),
    ]
    run(command)


def visual_filter() -> str:
    filters: list[str] = []
    # Alternating anchors create subtle push-ins that lead the eye through cuts.
    anchors = [
        (0.50, 0.42), (0.68, 0.50), (0.58, 0.56), (0.48, 0.52), (0.46, 0.50),
        (0.62, 0.48), (0.52, 0.52), (0.58, 0.45), (0.55, 0.50), (0.68, 0.48),
    ]
    for index, (anchor_x, anchor_y) in enumerate(anchors):
        fade_in = 0.65 if index == 0 else 0.16
        chain = (
            f"[{index}:v]scale=1536:864,"
            f"zoompan=z='min(zoom+0.00055,1.075)':"
            f"x='(iw-iw/zoom)*{anchor_x}':y='(ih-ih/zoom)*{anchor_y}':"
            "d=120:s=1280x720:fps=24,setsar=1,"
            f"fade=t=in:st=0:d={fade_in},fade=t=out:st=4.82:d=0.18,"
            f"trim=duration=5,setpts=PTS-STARTPTS[v{index}]"
        )
        filters.append(chain)

    filters.append(
        "[10:v]scale=1536:864,"
        "zoompan=z='min(zoom+0.00035,1.035)':x='(iw-iw/zoom)*0.5':"
        "y='(ih-ih/zoom)*0.46':d=96:s=1280x720:fps=24,setsar=1,"
        "fade=t=in:st=0:d=0.5,fade=t=out:st=3.72:d=0.28,"
        "trim=duration=4,setpts=PTS-STARTPTS[v10]"
    )
    filters.append(
        "[11:v]scale=1536:864,"
        "zoompan=z='min(zoom+0.00022,1.032)':x='(iw-iw/zoom)*0.5':"
        "y='(ih-ih/zoom)*0.5':d=144:s=1280x720:fps=24,setsar=1,"
        "fade=t=in:st=0:d=0.55,fade=t=out:st=5.18:d=0.82,"
        "trim=duration=6,setpts=PTS-STARTPTS[v11]"
    )
    filters.append(
        "".join(f"[v{i}]" for i in range(12))
        + "concat=n=12:v=1:a=0,format=yuv420p[vout]"
    )
    # Inputs 12 and 13 are score and narration.
    filters.append("[13:a]asplit=2[voicekey][voice]")
    filters.append(
        "[12:a]volume=0.72[score];"
        "[score][voicekey]sidechaincompress=threshold=0.018:ratio=8:"
        "attack=12:release=320:makeup=1[ducked]"
    )
    filters.append(
        "[ducked][voice]amix=inputs=2:duration=longest:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.94[aout]"
    )
    return ";".join(filters)


def build() -> None:
    ffmpeg = find_ffmpeg()
    WORK.mkdir(parents=True, exist_ok=True)
    score = WORK / "score.wav"
    narration = WORK / "narration.wav"
    print("Synthesizing original score...")
    make_score(score)
    tagline, title = make_title_cards()
    make_narration(ffmpeg, narration)

    shot_order = [
        "shot-02-storm-city.png",
        "shot-01-hero.png",
        "shot-03-control-room.png",
        "shot-04-convoy.png",
        "shot-05-motorbike.png",
        "shot-06-helicopter.png",
        "shot-07-fight.png",
        "shot-08-harbor-leap.png",
        "shot-09-mountain-station.png",
        "shot-10-final-key.png",
    ]
    command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "warning"]
    for name in shot_order:
        command += ["-i", str(ASSETS / name)]
    command += ["-i", str(tagline), "-i", str(title)]
    command += ["-i", str(score), "-i", str(narration)]
    command += [
        "-filter_complex", visual_filter(),
        "-map", "[vout]", "-map", "[aout]",
        "-t", "60", "-r", str(FPS),
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SAMPLE_RATE),
        "-movflags", "+faststart", str(OUTPUT),
    ]
    run(command)
    print(f"\nCreated {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
