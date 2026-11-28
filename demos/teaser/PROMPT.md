# Teaser prompt (self-contained, for any model)

Build a teaser video of under 60 seconds (57–59 s) for a hackathon pitch. It doubles as the pitch backdrop.

## The idea it has to land
Public buildings announce what they will buy, years before the tender is published. A city council approves a building;
a contractor announces when it will be finished; about a year before completion the building's furniture, lab equipment
and AV are tendered. By the time a tender is published, the specification is already written. Our tool reads those early
public traces, predicts which tender is coming, for which kind of supplier and when, and turns a light green when it is
time to act.

## Look
- Real colour and materials in the scenes: concrete, glass with reflections, timber, steel, greenery, sky, warm interior
  light. Physically based rendering (PBR materials, an environment map, soft shadows, tone mapping).
- Information overlays (captions, labels, timelines) in a calm "architect's drawing" style on top of the scenes:
  white paper panels, ink-dark text (#17202C), one drafting-blue accent (#1F4FA3) for predictions and signals, green
  (#1F8A4C) only when the light turns green. Font: Archivo (Google Fonts; condensed widths for dates and numbers).
  No all-caps labels.
- The recurring device: a **dimension-line timeline**: two dated ticks, the span labelled in the middle ("593 days"),
  and the predicted window drawn as a blue hatched band on the same axis; a hit is the real call landing inside the band.
- Calm, deliberate camera moves (eased dollies and orbits). No human figures needed: rooms, boards, documents and
  machines carry the story.

## Story and timing (58 s; the build follows these times)
1. **0–6.3 s, the decision.** A municipal council chamber: wooden desks, empty seats, the electronic voting board on the
   wall lights up "Hyväksytty / Approved" (seat lamps, no vote counts: none are sourced); a decision document gets its
   stamp, "Decision made public, 7 May 2024". Caption: "Buildings tell you what they'll buy."
2. **6.3–12.1 s, out to the site.** Through the window to the plot: the contractor's site sign "Research Hub valmistuu
   kesällä 2026" (completion summer 2026), dated 7 May 2024. Excavation: an excavator dumps soil into a truck (physics).
   Caption: "A building rises. It leaves traces."
3. **12.1–21.6 s, construction with real physics.** Time-lapse: foundation, columns rising, floor slabs stacking, the core,
   the façade closing, roof and link bridge (12.1–16.6). Then the tower crane lifts the last curtain-wall unit in real
   time (shown at 2×): it tilts up off the stack, swings as a pendulum on its cable, is steadied and seated (16.6–21.6).
   Signals pulse off the building when they would be published (decision, contractor news, completion).
4. **21.6–33.6 s, the building opens up.** The finished research building (about 8,800 m², 5 storeys, curtain wall with
   timber fins, a link bridge to a neighbouring building), "Completion, handed over August 2026". A section cut reveals
   fitted-out rooms: lab benches with fume hoods, desks and chairs, AV screens. Three branches go to supplier types
   (furniture, lab equipment, AV/IT), each with a small clock. Caption: "Every trace points to a supplier. Clocks start."
5. **33.6–41 s, the light turns green.** A traffic light turns green; the dimension-line timeline shows the predicted
   furniture window as a blue hatched band and the real call landing inside it. Caption: "593 days of notice vs 43 days
   to bid" (Noodi, Tampere University). Poster frame at 39 s.
6. **41–48 s, proof.** Three small models on one time axis with ticks: Ikaalinen school extension 270 days, Noodi
   research building 593 days, Neumarkt fire station 1,148 days.
7. **48–53.3 s, next.** A different building (three-storey school and daycare, foundations on site, the finished
   building drawn as the prediction). Line 1 "Next: Halkokari school, Kokkola (€28M)", line 2 "Furniture window
   30 Nov 2026 – 30 Aug 2027", line 3 with a green lamp: "Green today: Kokkola has bought through Hansel's DPS. Join it
   now."
8. **53.3–58 s, end card.** "Clauded Vision" · "Foresee → Collect → Match → Qualify" · "Roope S. and Matias A."

## Facts (use exactly these; they are checked against sources)
- Noodi: completion "summer 2026" stated by the contractor SRV on 7 May 2024; lab-furniture call published 21 Dec 2025
  (593 days later); bids due 2 Feb 2026 (43 days to bid).
- Ikaalinen: completion stated 16 Jun 2025 → furniture call 13 Mar 2026 (270 days).
- Neumarkt (Germany): completion "autumn 2026" stated 22 Sep 2023 → furniture calls 13 Nov 2026 (1,148 days).
- Halkokari (Kokkola): €28M school and daycare, ready April 2028; furniture window 30 Nov 2026 – 30 Aug 2027; buying
  route DPS (route v2: Kokkola's last furniture purchase went through Hansel's DPS); the light stays green because a DPS
  can be joined at any time, so "act now" means "join the DPS".

## Technical requirements
- One HTML file with three.js (pinned version via an import map from cdn.jsdelivr.net, e.g. three@0.160.0, using
  `examples/jsm` addons as needed) that plays in real time in a browser.
- Deterministic: a single `render(t)` draws the frame for time `t`; `?t=12.5` shows one still. Run physics (e.g. cannon-es
  or rapier) once at load with a fixed timestep and fixed seed, bake it into per-frame arrays, and have `render(t)` read
  the baked state, so frame-by-frame rendering matches real-time playback.
- Render 1920×1080 at 30 fps by stepping `render(t)` in headless Chromium (Playwright), screenshot each frame, and encode
  with ffmpeg to H.264 yuv420p MP4 (about 20 MB or less); also a poster PNG at the green-light moment.
- Check stills at about ten key moments and fix ugly geometry, z-fighting, unreadable text and empty frames.

## In this repo
- `demos/teaser/teaser.html` and `render.js`: the current build and its frame renderer (`NODE_PATH=$(npm root -g) node render.js`).
- `demos/DESIGN.md`: the design system the overlays follow.
