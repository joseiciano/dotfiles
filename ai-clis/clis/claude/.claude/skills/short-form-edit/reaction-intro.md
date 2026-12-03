# Reaction intro

Use when given a REACTION clip to open the short with. `build_short.py --reaction R.mp4 [--reaction-start S] [--reaction-len 15] [--bg-start S] [--pip-w 470 --pip-x 574 --pip-y 80]`.

- The intro is about 15 s: the reaction clip in the top-right corner with its own sound, over a quiet, muted stretch of MAIN. The intro has no captions. Captions and the SRT start after it.
- Start and end come from Whisper on the reaction: it starts 0.2 s before the first speech and ends at the speech boundary nearest `--reaction-len`. Override with `--reaction-start` when the clip opens with chatter.
- The background is the quietest stretch of MAIN before the first kept word. Override with `--bg-start`. If the first kept word is under the intro length from the start, check the background by eye.
- Verify, on top of the main checks: a frame from inside the intro (the corner clip is not cut off, not over the speaker's face) and the hand-off from reaction sound to the speaker's voice. Tell the person to listen to the hand-off.
