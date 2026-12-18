---
name: ig-caption
description: Write Instagram captions for a photo or photo series (carousel) from a folder like E:\Fotos\a6500\YYYY-MM-DD. Use when the user asks for an Instagram description, caption, post text or hashtags for their photos.
---

# Instagram caption writer

Write a short, engaging Instagram caption for the user's photos, based on both the
**metadata** and the **content** of the images.

## 1. Gather facts

1. Run the metadata helper on the folder (Windows paths work under WSL):
   ```
   python3 .claude/skills/ig-caption/photo_info.py "E:\Fotos\a6500\2026-09-11"
   ```
   It lists the capture time, time zone offset, camera, lens, orientation and GPS of each photo, plus the date range and weekday.
2. Look at the photos. **Read the downscaled versions in `<folder>/IG_bg/`** if that folder
   exists, never the full-resolution originals (6000 px, too big). If there is no `IG_bg`, suggest running
   `ig_prep.py` first or look at only a handful of originals. For a large series, view a representative
   sample (first, last and some in between) rather than every photo.
3. Work out **what, where and when**:
   - Date → weekday, and whether it is a holiday, festival or known event in that place
     (e.g. 11 September in Barcelona = La Diada). Use visible clues: flags, signs, posters, landmarks,
     clothing, weather, light.
   - Time: the a6500 clock may not switch to summer time. If the offset looks wrong for the
     place and season (e.g. +01:00 in Barcelona in summer), mention that the real local time is probably one hour later.
   - GPS is usually absent, so take the location from what the photos show. Say when something is an inference.
4. Briefly tell the user what you found (date and weekday, event, place, main subjects) before the caption,
   so they can correct you.

## 2. Write the caption

The audience is **international**: many followers do not live in Catalonia or Spain.

- **One sentence** by default (the user can ask for more).
- **Tone: light and engaging.** Open with a hook that makes people curious about what is in the photos,
  e.g. *"Catalonia's National Day is no joke: …"*. No dry reporting, no clichés like "What a day!".
- **Explain local context in a few words.** Never assume people know local events, places or terms:
  "La Diada, Catalonia's National Day", not just "La Diada".
- Name concrete things you can see (flags, yellow shirts, late-afternoon light), not generic adjectives.
- For a carousel, an ending like "Swipe to see …" works well.
- English by default. Offer Catalan/Spanish/German versions only if asked.

## 3. Output format

1. **Main caption:** one sentence.
2. **2 alternatives:** different hook or tone (e.g. one more neutral/documentary).
3. **Hashtags:** 5–8, mixing event/place (`#Barcelona`, `#Diada2026`), genre (`#StreetPhotography`)
   and gear (`#a6500`). Put them on a separate line.
4. **Sensitivity note, only when relevant:** if the subject is political, religious or otherwise sensitive
   (e.g. independence flags, protests), point out wording or emojis that take a side (🎗️, 🇪🇸➡️) and offer
   a neutral variant. Don't pick a side for the user.

Keep the response short: the captions are the deliverable, not a long analysis.
