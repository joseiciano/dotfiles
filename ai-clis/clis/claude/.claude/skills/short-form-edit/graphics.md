# Graphics version

The graphics version is the plain short plus a few diagram cards. These rules are what the first video's cards ended up as after the person's notes. Apply them from the first draft.

## What gets a card

- Only structure the speech describes: a flow (page, endpoint, data), a fan-out, a before/after or one-versus-many comparison, pros and cons. A card must show something the viewer cannot get from the captions.
- No title cards, no closing summary cards, no cards that only restate the speech, no charts. Draft 4 to 5 cards for a 100 s short. The first video started at 7 and 3 were removed.
- One card per 15 to 20 s at most. Show it when the speech names the thing, remove it when that sentence ends. Time cards from the `.srt`.
- Order follows the argument: the example once, the bad approach, the good approach, what the good approach returns or changes, then pros and cons.

## Text on a card

- Labels only: names of the things in the diagram. No title, no heading, no caption line, no annotation like "all tables, every time", no footnote.
- The exception is a header that is itself the content: "PROS" and "CONS". Use the plain words, not "you gain" and "it costs".
- Take every label from the spoken example. Reuse the same names on every card (the same endpoint and table names). Do not add words the speaker did not say, and do not add scary suffixes to a name ("/everything").
- No invented numbers. A card with no data is a diagram, not a chart.

## One look across the set

- Cards that compare (bad versus good, all versus a subset) share one skeleton: same node shapes, same positions, same sizes. They differ only in color and in the quantity shown. To show a subset, draw the full set and dim what is not returned, so the eye compares the two cards.
- Cards that show the same flow share one pattern. The first card and the good-approach card both read source, endpoint, data (page, `GET /x`, tables).
- Fixed colors by role across every card: red is the problem, green is the better approach, blue is the client or page, grey is data and background, white outline is a neutral focus item.
- Same panel on every card: dark rounded rectangle, no outline. Same text sizes: boxes 24 to 28 px, code 21 to 26 px.
- Size a card to its content. A single row is a short card, not a tall one with empty space. Top-left at (40, 40), at most 1000 x 560.

## Motion

- Appear and disappear instantly. No fade, no slide.

## Check

- Tile all cards in one image (`ffmpeg ... hstack/vstack`) and look at them together: do related cards read as a pair?
- Then one frame per card inside the video: the card clears the face and the captions, and every label is readable at phone size.
