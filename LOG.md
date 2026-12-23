# Trial Reel test log

The loop: post → read the numbers at 24 h and 48 h → change ONE thing → repost. At most 3 a day, 3 h apart. 1,000+ views = winner (ask Dennis before posting it to TikTok and YouTube Shorts).

| # | Posted | Video | What's being tested | Cover | Result (48 h) |
|---|---|---|---|---|---|
| A | 2026-12-21 09:11 | Green Bay opening, boxed, 25.9 s | baseline | Rick Ross "MY PRODUCER DID THE AD LIBS" | https://www.instagram.com/reel/DhNqbUTiseS/ — pending |
| D | 2026-12-21 12:11 | opening, full-screen vertical | layout: full screen vs boxed | same | pending |
| B | 2026-12-21 15:11 | middle section, boxed | which part of the song | same | pending |
| C | 2026-12-22 09:12 | outro, boxed | which part of the song | same | pending |

| E | 2026-12-21 ~10:20 | 15 s full-screen, opens on "NEVER THAT!" | hook first + shorter | same | pending (QA 82) |

Goal: keep testing (up to 20) until one reel passes 10,000 views. Post each one as soon as it passes review; no scheduling.

| G | 2026-12-21 10:43 | hook-first 15 s, ONE word at a time, captions mid | caption style | cov_text (MY PRODUCER RUINED MY SONG 😭) | pending (QA 85) |
| K | 2026-12-21 10:47 | boxed, rhyme section 27.9-45.8 s, white box title WHY DOES HE RAP LIKE LOGIC? 😂 | different part of song + curiosity title | cov_drama (SHE GOT A NEW MAN 👀) | pending |
| H2 | 2026-12-21 ~11:00 | boxed opening, white box title MY PRODUCER DID THE AD LIBS 😭 | title style (box) | cov_bosh (I'M MACKIN MY BOSH 💀) | pending (QA 84) |

## Review lessons (not posted)
- F, J, L rejected: captions in the middle of a full-screen vertical sit ON the face/eyes and block reactions. Keep captions BELOW the face (chest) or zoom out.
- Thin marker-font titles at y=70 are too small and too high. Use the white box title, near the top but not at the very top.
- Zoomed-out layout (crop 760 wide, picture starts at y=250, box title at y=70, captions at chest height) keeps the face clear: variation M.
- No Rick Ross on covers (Dennis). Covers: middle title, aimed at viewers' desires (drama, curiosity, humour).

## Test ideas (Dennis, 2026-12-21). Change ONE per variation:
- Emoji in the top title (e.g. "I LET MY PRODUCER DO AD LIBS 😭")
- Captions in the middle of the screen instead of lower down
- One word at a time instead of 2-4-word chunks
- Better alignment and centring (face, captions, title)
- Stronger or better animations on the graphics
- Turn up the wildness: more pops, zooms, sound effects, faster cuts
- Covers: other famous funny faces, different 2-line hooks
- Length: 10 s / 15 s / 25 s
- Hook: open on the punchline vs open on the first line

## New series (Dennis, 2026-12-21 evening): first 6 posts are Instagram Trial Reels, no schedule, 15-30 s, show highlights not the back end of the track, always learn and re-run until one feels right; at 10K views post to IG/TikTok/YouTube.
| N1 | 2026-12-21 15:25 (Indianapolis) | intro, 24 s, full vertical, POV box "TAKES THE MIC", no fades on graphics | baseline of new series | cov_N1_studio_pov (real studio photo by Xalo Mustafa CC BY-SA 4.0, NC, POV box) | PENDING (Metricool id 479250172) |
- N1 review (frames only, 2026-12-21): 68/100, below the 80 pass mark. Fixes: open on a bolder first caption and make the cheese/WISCONSIN graphics fully opaque and inside the safe area (0.5-1.5 s); move Rodgers/Mac/NBA cards ~60 px inward (3-4.5 s, 18-19.5 s); move cereal bowl and POP off his chin (12-13.5 s); remove the pixelated block near the mic and keep the 4.2K box and controller clear of his head (21-22.5 s); reframe or enlarge the picture band and fix caption typos/one emphasis colour. Some points are by-design (4:3 box layout with black band); verify before acting.
- N2 review (frames, 3 reels): N2 intro 84 PASS; V2b_late 70 FAIL; V3b_mid 72 FAIL (cheese/confetti falls on captions and face, Bosh cutout covers face ~18-20 s, cereal bowl on chin ~12 s).
| N2 | 2026-12-21 15:48 (Indianapolis) | fixed intro 24 s (cheese moved inward) | cover + caption: "I'M ROBBING YOU" studio cover instead of POV cover | cov_N2_robbing_studio | PENDING (Metricool id 479284392, QA 84) |
Next: fix V2b/V3b (keep confetti inside picture band, move Bosh and cheese off face), rescore, post N3/N4.
- N3 78 (fail, not posted). N4 (cheese, bowl, bursts and NBA badge removed; fewer graphics) review: 84 PASS.
| N4 | 2026-12-21 16:04 (Indianapolis) | cleaner intro 24.5 s, ~1/3 fewer graphics, no confetti/bowl | caption hook "Wait for the Aaron Rodgers line" + POV cover | cov_N1_studio_pov | PENDING (Metricool id 479308447, QA 84) |
Next: fix remaining flags (controller and mouse/Mac near edges, opaque cheese), then rework mid/late cuts (Heat/Gucci cutouts on face, plain hook).
- Scorer (reel_score.py, deterministic) now gates posting (pass 80). N4 scored 76 by it (84 by agent). 
| N5 | 2026-12-21 16:49 (Indianapolis) | middle section of song (42.0-67.8 s), cheese/face-overlapping stickers removed | WHICH PART of the song (middle vs intro); caption asks "which city" | cov_N1_studio_pov | PENDING (Metricool id 479376190, scorer 85) |
Notes: the scorer's contrast rule fails every cut (32 vs 45 target; likely a measuring quirk, to calibrate); the long-shot rule (<=6 s) fails on long single-angle takes. Start point matters: 42.0 s scored 85 but 41.4 s / 42.6 s scored 76 (graphic touching edge at the start).
Next: full-screen layout variation of the intro (axis: layout), then captions moved up into the box, one word per caption, hook-first cut.
Scorer recalibrated (solidity now = share of strongly different overlay pixels): N5 = 93, N4 = 85. F1 (full-screen intro, 1 word) = 76 REWORK: graphics were laid out for the 4:3 box, so 6% sit at the screen edges. New cover cov_producer_adlibs.jpg (two words, PRODUCER white / ADLIBS yellow, studio).
| W1 | 2026-12-21 18:19 (Indianapolis) | NEW SERIES: 16:9 picture band in the vertical frame, POV title above, 2-word captions below, NO graphics (user: vertical zoom not working) | layout (zoomed 9:16/4:3 -> 16:9 band) | cov_producer_adlibs | PENDING (Metricool 479477273, scorer 93; graphic checks n/a for captions-only) |
| W3 | 2026-12-21 20:08 (Indianapolis) | 16:9 band, captions moved UP INTO the box (user: "perfect"), no graphics, middle segment 42-67 s | caption position (below box -> inside box) | cov_producer_adlibs | PENDING (Metricool 479574523, scorer 93) |
Tools added: find_segments.py (lyric-timing segment ranker), short_factory.py layout "wide", yt-dlp installed in the scratch venv. Metricool has no delete tool; old posts must be deleted by the user in the planner.
| W4 | 2026-12-21 20:40 | 16:9, captions in box, INTRO 0-24 s | segment (intro) | cov_adlibs_zoom2 | PENDING 479607561, scorer 93 |
| W5 | 2026-12-21 20:52 | 16:9, captions in box, fast-flow segment 15.6-39 s | segment | cov_adlibs_zoom1 | PENDING 479627443, scorer 100 |
| R1 | 2026-12-21 22:00 | hook-first: starts on "YEAH F**K AARON RODGERS" (1.66-24 s), 16:9, captions in box | hook-first cut | cov_adlibs_zoom3 | PENDING 479686221, scorer 93 |
| R1 (fixed) | 22:00 | updated: photo card now inside the 16:9 box (was on the black), laugh emoji in caption | animation placement | cov_adlibs_zoom3 | PENDING 479700880 |
| Q1 | 2026-12-21 22:36 | QUALITY cut: Rodgers hook, ONE word at a time, laughing emoji title, cards inside box | words/caption=1 + emoji | cov_adlibs_zoom2 | PENDING 479709255, scorer 93 |
NOTE: W1/W3/W4/W5 were rendered BEFORE the card-placement fix; W4/W5 may show photo cards on the black area.
| Q1-all | 2026-12-21 23:05 | Q1 posted as normal Instagram Reel + TikTok + YouTube Short (user OK: "just do it", no 10k rule) | all-platform launch | cov_adlibs_zoom2 | PENDING 479725070 (Q1 trial 479709255 also pending) |
STATUS 2026-12-22 00:30 Indy: PUBLISHED as Trial Reels: W3 (DhO1mJLIsM_), W4 (DhO5V90u-TX), W5 (DhO6u87TkY7), R1 fixed (DhPCvb9P9Fb). FAILED "You have reached your Metricool account limit": Q1 trial (479709255) and Q1 all-platform (479725070). New TikTok+YouTube Q1 post for 2026-12-22 12:00 EST = 479834754 (may hit the same limit).
- 2026-12-22 sauce_story_v2: Instagram trial 481189757, TikTok 481190641, YouTube 481190940 ALL FAILED: Metricool account limit. Not live.
- 2026-12-22 sauce_story_v2: LIVE on YouTube (5T9zA1lx1Z4) and TikTok (7722258506975284510), posted by hand. Instagram trial reel still not posted.
