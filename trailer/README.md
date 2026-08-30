# HORIZON LOCK — concept trailer

A 60-second original action-thriller trailer set in storm-lashed Cape Town.

> A disgraced rescue pilot has one hour to stop a stolen orbital-defense satellite from turning the city she once protected into its first target.

## Deliverables

- [`Horizon-Lock-Trailer.mp4`](./Horizon-Lock-Trailer.mp4) — final trailer
- [`Horizon-Lock-Trailer.srt`](./Horizon-Lock-Trailer.srt) — optional English captions
- [`assets/`](./assets/) — the ten original cinematic source frames
- [`audio/`](./audio/) — timed narration cues
- [`scripts/build_trailer.py`](./scripts/build_trailer.py) — reproducible edit, title design, and original score generator

## Technical specification

| Property | Value |
| --- | --- |
| Runtime | 60 seconds |
| Frame | 1280 × 720, 16:9 |
| Frame rate | 24 fps |
| Video | H.264 High Profile, YUV 4:2:0 |
| Audio | Stereo AAC, 48 kHz, 192 kb/s |
| Mix target | approximately −14 LUFS, dialogue-ducked score |

## Story beats

1. A supercell and orbital target form above Cape Town.
2. Former rescue pilot Mara Voss is called back into action.
3. A hijacked satellite starts its final countdown.
4. Mara pursues the guidance core through the city.
5. The chase escalates from motorbike to helicopter.
6. She fights through the harbor and reaches the mountain uplink.
7. With seconds left, Mara holds the only manual override.
8. Title reveal: **HORIZON LOCK**.

## Rebuild

The edit is generated from the included source assets. It requires Python 3, FFmpeg, and ImageMagick:

```bash
python3 trailer/scripts/build_trailer.py
```

If FFmpeg is not on `PATH`, provide its executable explicitly:

```bash
FFMPEG=/path/to/ffmpeg python3 trailer/scripts/build_trailer.py
```

The script synthesizes an original cinematic score, lays out the narration cues, applies subtle 24 fps push-ins and cut fades, renders the title cards, ducks the score beneath the voiceover, and exports a web-optimized MP4 with fast-start metadata.
