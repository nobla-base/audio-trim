# Audelle promo video

**Watch:** [`Audelle_Promo_1080p.mp4`](Audelle_Promo_1080p.mp4) — 1:34, 1920×1080, 30 fps, H.264 + AAC, burned-in captions, −14 LUFS.

| File | What it is |
| --- | --- |
| `Audelle_Promo_1080p.mp4` | Final promo video for X/Twitter and LinkedIn (17.9 MB) |
| `demo-preview.gif` | 13-second autoplay teaser used in the repo README (links to the full MP4) |
| `demo-thumbnail.png` | Static clickable poster / social thumbnail |
| `post_copy.md` | Ready-to-post captions for X and LinkedIn |

## What's in the video
1. **Hook** — "Editing audio shouldn't feel like piloting a spaceship."
2. **Problem** — REAPER & desktop DAWs: powerful, painful to learn.
3. **Reveal** — Audelle, the AI audio editor that lives in the browser; no download, no sign up, no setup.
4. **Smart editing** — typing "Trim the intro, then set the tempo to 128 BPM" on the real `/features/editing` screen.
5. **Stems & instruments** — full song → Vocals / Drums / Bass / Other, plus "add trap drums" with an animated beat grid.
6. **Fix My Recording** — real `/features/clean` diagnosis → one-click repair → "what changed" (before/after capture).
7. **Manual editor** — real `/features/manual` waveform, trim/cut/fade/gain/normalize/speed.
8. **Speed difference** — 20 minutes by hand vs. seconds with Audelle.
9. **Zero friction** — no install, no account, just open.
10. **Audience** — podcasters, content creators, indie artists, film editors.
11. **CTA** — "upgrade your sound. bit by bit." + `audelle.vercel.app`.

Real product screenshots from [audelle.vercel.app](https://audelle.vercel.app), site fonts (Playfair Display + Geist), and brand palette (cream / ink / maroon / gold).

## Rebuild

Requires Python 3.11+, `pillow`, `numpy`, `edge-tts`, `imageio-ffmpeg` (`pip install pillow numpy edge-tts imageio-ffmpeg`).

```powershell
cd marketing
python fetch_fonts.py          # downloads Playfair Display + Geist (OFL) into fonts/
python make_vo.py              # neural voice-over + word timings -> vo/vo_meta.json
python build_video.py --render # renders video_silent.mp4 (writes timeline.json)
python make_audio.py           # VO + original synth score, ducked, -14 LUFS -> audio_final.wav
python finalize.py             # mux -> Audelle_Promo_1080p.mp4 + posters
python make_preview_gif.py     # README teaser GIF
python make_thumbnail.py       # README / social thumbnail
```

Useful extras: `python build_video.py --preview` (QA stills + contact sheet), `python build_video.py --frame <1-11> <seconds>`.

## How it works
- Captures come from the live product (`01_home.png`, `shots/*.png`): Playwright at 1920×1080, then the renderer frames them inside browser chrome with animated callouts.
- `vidlib.py` holds the shared design system, typography, captions, browser frame, icons and scene loop; `scenes_a/b/c.py` hold scenes 1–11.
- `timeline.json` is derived from `vo/vo_meta.json`: each scene = `0.65s` lead + VO duration + tail, with `0.5s` crossfades. Captions are suppressed during crossfades and word-timed from edge-tts `WordBoundary` events.
- `make_audio.py` synthesises the soundtrack from scratch (pads, pluck arpeggio, sub bass, drums, sidechain ducking under the voice) and loudness-normalises to −14 LUFS / −1 dBFS true peak.
- GitHub's Markdown sanitizer strips raw `<video>` tags in READMEs, so the repo README uses the autoplaying GIF teaser wrapped in a link to the MP4; clicking it opens GitHub's built-in video player.
