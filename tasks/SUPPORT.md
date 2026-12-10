# Team tasks: RescueGrid by InitialCommitSiri

Hi team! Mohid is writing all the code. This page lists what each of you can do to help, in plain steps. You don't need to install anything except where it says so.

**Deadline:** send everything to Mohid by **Friday afternoon** so it's in before we submit on Friday night.
**Need help?** Message Mohid in the team chat. If something looks broken, open a GitHub issue (see the end of this page).

The live app: https://rescuegrid-32c58.web.app/command/ (report page: https://rescuegrid-32c58.web.app/report/). Code:
https://github.com/M0hid-ai/rescuegrid

---

## Support 1: Geo helper (flood map)

**Goal:** make the satellite flood map that the app uses for the Punjab floods (late August to September 2025).

1. **Pick the area and dates.** We start with **Kasur district along the Sutlej river**, from early August (before the flood) to the end of August / early September (the peak). Check that this matches news reports. A different stretch is fine if it was hit harder, for example along the Ravi near Lahore/Narowal or the Chenab near Jhang/Multan. Tell Mohid:
   - the area (a rough box, or the names of 2–3 towns at its corners),
   - the "before" dates (for example 1–15 August 2025),
   - the "peak" date (the day the water was highest).
2. **Get Earth Engine access** (one time). Go to https://code.earthengine.google.com/register, sign in with your Google account and choose **noncommercial / academic**. Ask Mohid for the project name to use.
3. **Open the notebook in Google Colab:**
   https://colab.research.google.com/github/M0hid-ai/rescuegrid/blob/main/geo/notebooks/flood_punjab_2025.ipynb
4. In the first box, change the area and dates if needed. Then click **Runtime → Run all**. When it asks you to sign in to Earth Engine, allow it.
5. **Check the map** that appears. The blue areas should follow the rivers and the flooded fields from the news, not mountains or towns far away. If it looks wrong, try a peak date one week earlier or later and run again. Take a screenshot.
6. The last box creates two files: `flood_extent.geojson` and `buildings_grid.geojson`. Download them (the folder icon on the left in Colab → right-click → Download) and send both to Mohid with your screenshot.

## Support 2: Demo and QA

**Goal:** real demo material, and making sure everything works.

1. **Three flood photos.** Find 3 photos that we are allowed to reuse (Creative Commons or public domain). Good places: Wikimedia Commons (search "Pakistan floods 2025" or "Punjab flood"), Flickr with the license filter set to "Commercial use & mods allowed", or UN / Red Crescent media libraries that allow reuse.
   - Photo 1: people on a rooftop surrounded by water.
   - Photo 2: a street or village with waist-deep water.
   - Photo 3: people gathered by a road on dry ground, ideally with someone who looks hurt or is being helped.
   - For each photo, send the file, the link to where you found it, the author's name and the license (for example "CC BY 4.0").
   - Avoid photos where you can clearly see the faces of children or people in distress, unless the source says this is fine.
2. **Urdu test phrases for the voice agent.** Write 10 short things a real caller might say, in Urdu, roman Urdu, or mixed Urdu/English. Include: where they are (a village name), how many people, whether anyone is hurt, whether there are children, elderly or pregnant women, and how high the water is. Include 2 confusing ones (a very noisy or panicked caller, or a wrong number). Put them in a simple list and send them to Mohid.
3. **QA checklist.** Once the live link is ready, go through `docs/QA_CHECKLIST.md` on your phone and on a laptop. Tick each item.
4. **Report bugs as GitHub issues:** go to https://github.com/M0hid-ai/rescuegrid/issues → **New issue**. Write: what you did, what you expected, what happened, which phone/browser, and attach a screenshot. One bug per issue.

## Support 3: Pitch

**Goal:** a 3-minute pitch that wins on "scale of the problem" and "deep use of Google tech".

1. **Slides (8–10).** Problem → why it's hard (thousands of messages, no shared map, teams sent blind) → RescueGrid in one sentence → live demo → how it works (one diagram, take it from `docs/ARCHITECTURE.md`) → Google technologies (one slide, take it from `docs/GOOGLE_TECH.md`) → impact and who benefits → what's next (earthquake, heatwave, road crash are already config files) → team InitialCommitSiri.
2. **Statistics, with sources.** For every number, keep the link to where it came from. Prefer NDMA, PDMA Punjab, UN OCHA / ReliefWeb, and major newspapers. Find:
   - people affected and displaced by the 2025 Punjab floods,
   - villages affected and people rescued,
   - deaths, if reported,
   - the 2022 Pakistan floods for scale (33 million affected),
   - how many rescue boats or teams were deployed, if reported.
   Put them in a table: number, what it means, source link, date.
3. **Demo rehearsal.** Read `docs/DEMO_SCRIPT.md` and time it with Mohid. It must fit in 3 minutes. Practise the hand-offs.
4. **Backup video.** Record the full demo once it works (screen recording plus voice-over, 2–3 minutes). Upload it as an unlisted YouTube video and send Mohid the link. We use it if the Wi-Fi fails on Saturday.
5. **README screenshots.** Take clean screenshots of: the command dashboard (map + list), the report page on a phone, the team page on a phone, and the hazards page. Name them `command.png`, `report.png`, `team.png`, `hazards.png` and send them to Mohid (they go in `docs/screenshots/`).

---

Thank you! RescueGrid by InitialCommitSiri.
