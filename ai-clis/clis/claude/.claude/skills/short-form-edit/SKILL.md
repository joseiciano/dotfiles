---
name: short-form-edit
description: Short-form edit of a long talking-head video into two vertical TikTok / YouTube Shorts with burned-in captions, one plain and one with graphics. Optional: a second recording whose sound replaces the video's, a reaction clip to open with. Use when given a long video to cut down for TikTok, Shorts or Reels.
---

# Short-form edit

Inputs: MAIN video (required). OTHER video or audio (optional): the same take from another angle or mic. When given, only its sound is used. It replaces MAIN's sound. REACTION clip (optional): opens the short, see [reaction-intro.md](reaction-intro.md).
Outputs, always both, beside MAIN: `<name>-short.mp4` + `<name>-short.srt` (no graphics) and `<name>-short-graphics.mp4`. The plain version is never replaced by the graphics one.
Work files: `$WORK`, a fresh `mktemp -d` or the scratchpad. Scripts are in `scripts/` and each has its usage in its docstring.
Run Python as `uv run --with mlx-whisper --with numpy --with pillow python -I scripts/X.py`.

## Steps

1. **Probe MAIN.** Duration, size, orientation. ffprobe can report landscape for a portrait recording, so judge by one extracted frame. Done when you know the speaker's horizontal position (`--face-x`, 0 to 1) from a frame.
2. **Sync OTHER** (only if given): `sync_audio.py MAIN OTHER $WORK/aligned.wav`. Done when the three offsets agree and the spread is under 50 ms. A larger spread means the two recordings drift: tell the person, do not ship.
3. **Transcribe in chunks:** `transcribe_chunks.py <aligned.wav or MAIN> $WORK/tr`. It splits at silences and transcribes each chunk alone.
   - Do not trust a whole-file Whisper pass for timing or content. It stretches a word across a pause, hides a repeated phrase, and invents text in noise. On the first video this left a duplicated false start and a 4 s dead pause in the cut.
   - Chunks whose text is a stray fragment ("Mm-hmm", "Thank you", one orphan word) are noise or crew talk. Never pick them.
   - Done when you have read every chunk line.
4. **Paper edit into `pieces.json`** (format in the `build_short.py` docstring), chunks in playback order.
   - Target 60 to 110 s. Say the target in the report.
   - Order: hook (the strongest framing line), concrete example, the problem or con, the better approach, trade-offs (pros and cons), the closing line.
   - Latest clean take of a repeated phrase wins. Never include a take that restarts mid-sentence.
   - Keep the closing line (the "so what"). Use `from`/`to` to drop leading filler words ("As a senior engineer, once you…" becomes "Once you…").
   - Drop side material the person did not frame as part of the topic (talk to the crew, other subjects).
   - Drop the speaker's live reactions to a REACTION clip, and pre-speech chatter.
   - Done when the chunk list reads as one continuous argument.
5. **Build:** `build_short.py --video MAIN [--audio aligned.wav] --chunks … --pieces … --out <name>-short.mp4 --face-x X`.
   - `--frame wide` (default): 0.8x zoom with blurred strips above and below. `--frame fill`: tight 9:16 crop, no strips. The person chose wide after seeing both: tight felt too close, strips were acceptable at 0.8.
   - With a REACTION clip, add `--reaction R` and follow [reaction-intro.md](reaction-intro.md).
   - Captions: one line at a fixed position (bottom margin 155 px), 2 to 3 words and at most 16 characters, on screen at least 0.55 s, commas and periods kept, no per-word highlight. These fixes came from jumping lines, flashing words and unreadable speed in the first version.
6. **Verify.** Done when all hold:
   - the build printed `done`, size is 1080x1920, duration probed;
   - the output transcribed again reads in the planned order, with no repeated phrase and no clipped word;
   - frames viewed: first, middle, last 2 s. At the end the person must not be turning away or reaching for the camera: end 0.5 s after the last word (`--tail`);
   - caption words line up with the audio (spot-check 3 captions against the transcript).
7. **Graphics version.** Always make it, from the finished plain short, and follow [graphics.md](graphics.md) for what to draw and how it should look. `add_graphics.py SHORT specs.json <name>-short-graphics.mp4`. Done when the card contact sheet and a frame from every card are viewed and both files exist.

## Report

The cut list (chunk to line), duration, audio offset if any, output paths. Say plainly if a check was skipped.

## Notes

- Notes after the first render (change an ending, drop a phrase): edit `pieces.json` and rebuild. Captions are burned in, so cutting the built video leaves wrong captions. Keep `chunks.json` and `pieces.json` until the person is done.
- `build_short.py` sets loudness to -14 LUFS once, at the end. Do not normalize again.
