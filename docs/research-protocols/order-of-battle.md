# Order of Battle: Samar, 25 October 1944

Status: **candidate list, all rows unverified.**

Data lives in `data/seed/order_of_battle.json`. Load it with `scripts/seed_order_of_battle.py`. The loader skips rows that already exist, so it cannot overwrite verified work.

## Where the list came from

One secondary source: the Wikipedia article "Battle off Samar", fetched 2026-12-21. It gives the ship names and assignments. Hull numbers and ship classes come from general reference knowledge and are not in that page. Spec section 3 requires a verified order of battle, so this list is a starting point for research.

## What is in it

| Side | Formation | Ships |
|---|---|---|
| US | Taffy 3 (TU 77.4.3) | 6 escort carriers, 3 destroyers, 4 destroyer escorts (13) |
| Japan | Center Force | 4 battleships, 6 heavy cruisers, 2 light cruisers, 11 destroyers (23) |

Aircraft are not included. They are a separate layer (spec section 3).

## Open questions

1. **Destroyer squadron numbering.** The source lists two Japanese destroyer groups, one behind Yahagi and one behind Noshiro. Elsewhere it calls the Yahagi group the "Second Destroyer Squadron", and a footnote says "destroyer squadron 10". The two statements disagree. Left unassigned.
2. **Shimakaze.** The source says she did not see action. Confirm whether she belongs in the Samar order of battle.
3. **Fujinami and other destroyers.** Confirm each destroyer was present on the morning of 25 October.
4. **Battleship and cruiser divisions.** The source mentions the Third Battleship Division, Fifth Cruiser Division and Tenth Destroyer Division but does not list members. No divisions are modelled yet.
5. **Taffy 3 parent commanders.** Seventh Fleet, Task Force 77 and Task Group 77.4 have no commanding officer recorded.
6. **Membership times.** No start or end times are recorded. Use the first primary sources to set them.

## How to verify a row

1. Find the ship's own action report or deck log, or the formation's report.
2. Register the source and document with `scripts/ingest.py`.
3. Check name, hull number, class and assignment against it.
4. Set `verification_status` to `verified` (or `disputed`) and put the citation in `source_note`.

## Verification log

Verification results live in the database. The seed file stays as the original candidate list. This log keeps a record in the repository.

| Date | Row | Result | Source |
|---|---|---|---|
| 2026-12-21 | USS John C. Butler | `partially_verified`. Hull number DE 339, presence off Samar with TU 77.4.3, and screening role confirmed. Ship class not stated in the report. | Butler action report, 9 Nov 1944 (source 2, document 7) |
| 2026-12-21 | Task Unit 77.4.3 | Still `unverified`. Report matches the counts (6 carriers, 3 destroyers, 4 destroyer escorts). Other ship names are not confirmed. | Same |
| 2026-12-21 | Task Unit 77.4.3 commander | Commander C. A. F. Sprague confirmed by his signature on the first endorsement, 21 Nov 1944. Row status unchanged. | Butler report, p.23 |
| 2026-12-21 | Task Group 77.4 commander | Title confirmed ("Commander Carrier Division TWENTY-TWO"). Name not given. | Butler report, p.24 |
| 2026-12-21 | All 13 Taffy 3 vessels | `partially_verified`. Hull numbers, ship types and membership in Task Unit 77.4.3 agree with the unit's own report. Ship class is not stated, so it stays unconfirmed. The report spells Heermann as "HEERMAN". | Taffy 3 report, 29 Oct 1944 (source 3, document 8) |
| 2026-12-21 | Task Unit 77.4.3 | `partially_verified`. Composition (6 carriers, 3 destroyers, 4 destroyer escorts), all 13 names and the commander's signature (C. A. F. Sprague) confirmed. The nickname "Taffy 3", the rank and the first name are not in the report. | Same |

Allowed `verification_status` values: `unverified`, `partially_verified`, `verified`, `disputed`.
