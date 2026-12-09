# QA checklist: RescueGrid by InitialCommitSiri

Run on **one laptop (Chrome)** and **one Android phone (Chrome)**, ideally also an iPhone (Safari). Tick each box. For every failure, open a GitHub issue with: steps, expected, actual, device/browser, screenshot.

## Setup
- [ ] `/health` on the API URL returns `"ok": true` (note which items say `mock`)
- [ ] `/command` → **Reset demo** → plan shows **v1**, 3 incidents, all assigned

## Command dashboard (`/command`, laptop)
- [ ] Map shows the blue flood area along the river, orange building cells, 3 coloured pins, 3 team markers
- [ ] Routes: road legs solid, boat legs dashed
- [ ] "Buildings at risk" checkbox hides/shows the orange grid
- [ ] Incident list is ordered 1, 2, 3; #1 is the rooftop family
- [ ] Clicking an incident expands it: photo, water level / roof / road access, rationale, coordinates, location source
- [ ] Satellite badge: blue "Satellite confirmed" for the two flood incidents, grey for the roadside one
- [ ] **Dispatch teams** works and the plan number goes up and flashes
- [ ] **Generate sitrep** shows numbers + a short report; switch to Urdu and the report is in Urdu
- [ ] **Show Google tech** shows "Powered by …" labels; unticking hides them
- [ ] اردو button switches labels and summaries to Urdu (right-to-left text renders properly)

## Report (`/report`, phone)
- [ ] Browser asks for location; after allowing, "GPS location found" and a pin appear
- [ ] With location denied: tapping the map drops a pin; demo pins work
- [ ] Photo: camera opens on phone; preview shows; **Send report** → confirmation screen with reference, priority and team
- [ ] Photo with GPS in it, location denied, no pin → still accepted (location from photo)
- [ ] Text only (no photo) + pin → accepted
- [ ] Nothing at all → friendly error, no crash
- [ ] Mic (Live mode): the agent greets you, asks short questions in Urdu/English, transcript appears, and the report is created at the end
- [ ] Mic (voice-note mode): record 5 s → stop → confirmation screen
- [ ] New report appears on `/command` within ~3 s, with the plan number increased

## Team (`/team/?id=boat-1`, phone)
- [ ] Shows Boat-1 stops in order with ETA and "boat leg"
- [ ] **Navigate** opens Google Maps directions to the right place
- [ ] **En route** → status changes; `/command` plan number increases
- [ ] **On scene** then **Done — available** → that incident becomes resolved on `/command`
- [ ] **Offline** → its incidents are reassigned or shown as unassigned on `/command`
- [ ] When the plan changes, a "Plan updated" banner appears (and a push notification if enabled)
- [ ] `/team/?id=med-1` and `/team/?id=rescue-1` also load

## Hazards (`/hazards`)
- [ ] Four cards; River flood marked **Live**, others **Config preview**
- [ ] Triage fields, teams, access rules and weights are readable

## General
- [ ] No horizontal scrolling on the phone on any page
- [ ] Header and footer show "RescueGrid by InitialCommitSiri"
- [ ] Reloading any page keeps working (`/team/?id=boat-1` direct link too)
- [ ] With the API stopped, pages show a clear "cannot reach the API" message instead of a blank screen
