# AI Extraction Schema — Historical Observations

Use this schema when prompting an AI model to extract historical observations from a source document.

The model must return structured JSON only. It must not invent values for fields that are not present in the source text.

## Required fields (must be present even if null)

```json
{
  "observations": [
    {
      "observation_type": "position | course | speed | sighting | bearing | range | event | other",
      "observing_vessel_name": "string or null",
      "observed_vessel_name": "string or null",
      "original_timestamp_text": "exact text as it appears in the document, or null",
      "verbatim_passage": "exact quoted text from the document supporting this observation",
      "page_or_section": "page number, section heading, or timestamp from the document",
      "latitude_original": "coordinate as written, or null",
      "longitude_original": "coordinate as written, or null",
      "bearing_original": "bearing as written, or null",
      "range_original": "range as written, or null",
      "course_original": "course as written, or null",
      "heading_original": "heading as written, or null",
      "speed_original": "speed as written, or null",
      "units_notes": "any unit or convention notes, or null",
      "confidence": 0.0,
      "ambiguities": "unresolved ambiguities, or null"
    }
  ]
}
```

## Rules

1. `verbatim_passage` is required. If you cannot quote supporting text, do not create the observation.
2. Do not normalize coordinates, times, bearings, or speeds. Return original text only.
3. Do not infer vessel names. If a vessel is referred to by a pronoun or abbreviation, record the reference as written and note the ambiguity.
4. Set `confidence` to 0.0–1.0: 1.0 = unambiguous direct statement, 0.5 = reasonable inference, 0.2 = speculative.
5. If the same passage supports multiple observations (e.g., both a position and a course), create one observation per extracted value.
6. Do not combine observations from different passages.
7. Return only observations that are directly supported by the document. Do not include general knowledge.

## Extraction prompt template

```
You are extracting historical observations from a primary source document about the Battle off Samar, October 25, 1944.

Document: {document_title}
Source organization: {originating_organization}
Page/section: {page_or_section}

Text:
{document_text}

Extract all historical observations about vessel positions, courses, speeds, headings, bearings, ranges, sightings, and tactical events. Return JSON only, conforming to the schema in the extraction-schema.md file. Do not invent or infer values not present in the text.
```
