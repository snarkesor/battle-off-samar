# ADR-005: Time and coordinate conventions for historical sources

**Date:** 2026-12-22
**Status:** Proposed
**Refines:** ADR-002 (coordinate and time normalization). ADR-002 stays in force. This record turns its principles into rules, using what the first primary sources actually say.

## Context

ADR-002 says to keep originals and normalize to UTC and decimal degrees. It does not say how. Three primary-source documents now in the archive show what the rules must handle.

| Where | What it says |
|---|---|
| USS John C. Butler report, Part I (source 2) | "All times used are (-) 9 zone times. All courses and bearings true." |
| Taffy 3 report, Enclosure D, page 1 (source 3) | "All times above are item and all coordinates are north and east." Times are written `hhmm/dd` (for example `0913/25`). Positions are written `11-43 126-17`. |
| Taffy 3 report, Enclosure F, section VI (source 3) | "sunk about 0900/ITEM 25 October 1944 in Latitude 12° 30' N - 126° 30' E" |

Things these documents show:

1. **The zone is stated in the source, in different words.** "(-) 9 zone times", "item" and "/ITEM" all name the same zone. A table can state it once for every row.
2. **Dates are partial.** `0913/25` gives the day only. The month and year come from the document.
3. **One row carries three times.** Enclosure D gives the time of sighting, the time the message was sent, and the time it was received. They are different events. Some rows contradict themselves (the message is sent before the sighting, or received before it was sent). See `78656773-enclosure-D-sightings.csv`.
4. **Positions are not all the same kind.** Some are where a ship says it is. Some are where another ship was seen. Some are where something sank. Some are only a bearing and distance from a place ("310° true 10 miles from Camiguin Island").
5. **Coordinates are written in degrees and minutes** with hyphens or symbols. No datum is stated anywhere.
6. **A table can contradict itself.** Rows 8 and 24 of Enclosure D give the same force, course, speed and longitude, but latitude 11-47 in one and 21-47 in the other.
7. **Japanese documents use era dates** ("Showa 19"). The Tone translations contain no time zone statement that we have found.

## Decision

### Time

1. **Store UTC, keep the original.** `original_timestamp_text` always holds exactly what the source printed. `timestamp_utc` is filled only when the zone is known (rule 3).
2. **The zone comes from the source.** A zone letter or number written in the document is a declaration. So is a statement that covers a table or section. A zone declared in one document is never applied to another. Butler's "-9" does not set the zone for the Taffy 3 report.
3. **No zone, no UTC.** If a source does not declare a zone, `timestamp_utc` stays empty. Any assumption lives in a reconstruction run (ADR-004 and spec section 6.7), labeled as an assumption, and never in the observation row.
4. **Navy zone letters.** Zone description is the number of hours to add to zone time to get UTC. Item (letter I) is -9, so UTC = zone time − 9 hours. The dates move with it. This mapping is standard Navy practice and must be checked against a period reference before the converter is trusted. Worked examples, to be used as test cases:

   | Source text | Zone time | UTC |
   |---|---|---|
   | `0900/ITEM 25 October 1944` | 25 Oct 0900 | 25 Oct 0000 |
   | `0913/25` (Enclosure D, Oct 1944) | 25 Oct 0913 | 25 Oct 0013 |
   | `0200/22` (Enclosure D) | 22 Oct 0200 | **21 Oct** 1700 |

5. **Partial dates inherit month and year from the same document.** `0913/25` in a report about October 1944 means 25 October 1944. The inherited part is recorded in `timestamp_notes`.
6. **Keep the time's role.** Each time is one of: event, sighting, message origin, message receipt, log entry. The reconstruction uses the sighting or event time. The origin and receipt times are kept as bounds. A row whose times contradict each other is stored as printed and flagged, never repaired.
7. **No daylight saving** unless the source states it.
8. **Japanese dates:** Gregorian year = Showa year + 1925 (Showa 19 = 1944). The zone must be declared. Tokyo time is the natural guess, and it is only a guess.

### Position

9. **Store the original and the decimal degrees.** Parse `DD-MM`, `DD° MM' H` and `DD-MM-SS`. Decimal degrees = degrees + minutes/60 + seconds/3600. South and west are negative.
10. **Hemisphere comes from the source.** A letter on the position, or a statement covering the table ("all coordinates are north and east"). With neither, the position is not converted.
11. **Record implied precision.** A position written to the minute is good to half a minute, about 0.5 nautical mile. No stored uncertainty is smaller than that.
12. **Record what kind of position it is.** The values are: own position, position of an observed object, position of an event, and bearing and distance from a named place. Only the first three have coordinates. The last is stored as a bearing and range and not turned into coordinates until the place is located.
13. **Datum.** None of the sources states one. Decimal degrees are used as given and plotted as if WGS84. Datum shifts for charts of that period are expected to be hundreds of meters. That is an assumption to quantify, and it is small next to a one-minute precision. `coordinate_notes` says so on every converted position.

### Courses, bearings, distances, speeds

14. **True unless stated.** A source that says "true" sets the reference. A source that says nothing leaves it unset, and the observation records "reference not stated". Magnetic values convert only when the same document gives the variation. Relative bearings stay relative and need the observer's heading.
15. **Units.** Distances normalize to nautical miles (1852 m), yards (0.9144 m) and meters. The US Navy's own nautical mile was 6,080.20 ft until 1954, a difference of about 0.07% that is ignored here. This detail is from general knowledge and should be confirmed. Speeds are knots. Originals are always kept. A speed is stored as reported, because the sources do not say whether it is through the water or over the ground.

### Versioning

16. Every reconstruction run records the version of these conventions it used ("ADR-005 v1"). A change to a rule is a new ADR or a new version, never a silent edit.

## Consequences

- Nothing is placed on a map unless its source supports a zone and a hemisphere. Some Tone observations will stay unplaced until their zone is found.
- Observation 333 (Gambier Bay sinking position) can get a UTC time of 25 Oct 0000 once the converter exists, because its text carries the zone ("ITEM").
- Contradictions in a source are kept and flagged, so the workbench can show them.
- The converter and its tests are separate work.

## Follow-up work (not done in this change)

1. Migration adding to `observations`: `time_zone_declared`, `time_zone_offset_hours`, `time_role`, `position_role`, `position_precision_nm`, `reference_stated`.
2. A conventions module with the parsers and the converter, and tests using the worked examples in rule 4.
3. Confirm the Navy zone mapping and the nautical-mile detail against period references.
4. Find out which zone the Tone reports use.

## Alternatives considered

- **Store local times only.** Simple, but different documents could not be put on one clock.
- **Assume one zone for everything.** Fast, but silently wrong for any source that used another. Rejected, as ADR-002 already requires.
- **Inherit zones across documents.** Convenient, but it would let one report's convention change another's data.
- **Repair contradictory rows.** It hides the very disagreements the project exists to expose.
