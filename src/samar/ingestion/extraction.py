"""
AI extraction of historical observations from document text.

Calls the OpenAI chat completions API with the prompt template from
prompts/extraction-schema.md and returns a list of raw observation dicts.

Does NOT write to the database — callers use import_observations for that.

Usage::

    from samar.ingestion.extraction import extract_observations

    obs = extract_observations(text, document_id=42)
    # or for testing without an API key:
    obs = extract_observations(text, document_id=42, dry_run=True)
"""

import copy
import json
import os
from pathlib import Path

# src/samar/ingestion/extraction.py -> up 3 levels -> project root -> prompts/
_PROMPT_PATH = Path(__file__).parents[3] / "prompts" / "extraction-schema.md"

_DRY_RUN_RESPONSE = {
    "observations": [
        {
            "observation_type": "position",
            "observing_vessel_name": "USS Johnston",
            "observed_vessel_name": None,
            "original_timestamp_text": "0652 25 OCT 1944",
            "verbatim_passage": "At 0652 we were at approximately 11-15N, 126-30E.",
            "page_or_section": "Page 3",
            "latitude_original": "11-15N",
            "longitude_original": "126-30E",
            "bearing_original": None,
            "range_original": None,
            "course_original": None,
            "heading_original": None,
            "speed_original": None,
            "units_notes": None,
            "confidence": 0.9,
            "ambiguities": None,
        }
    ]
}


def _load_prompt_template() -> str:
    """Return the contents of prompts/extraction-schema.md."""
    if not _PROMPT_PATH.exists():
        raise FileNotFoundError(
            f"Extraction prompt template not found at {_PROMPT_PATH}. "
            "Run from the repo root or set the working directory correctly."
        )
    return _PROMPT_PATH.read_text(encoding="utf-8")


def extract_observations(
    text: str,
    document_id: int,
    model: str = "gpt-4o-mini",
    dry_run: bool = False,
) -> list[dict]:
    """
    Extract historical observations from document text using an AI model.

    Parameters
    ----------
    text:
        The document text to analyse (OCR output or plain text).
    document_id:
        The database ID of the Document this text came from.
        Included in the returned dicts as ``document_id`` for traceability.
    model:
        OpenAI model name. Defaults to gpt-4o-mini (cheapest capable model).
    dry_run:
        If True, return a fixed mock response without calling the API.
        Useful for testing without an OPENAI_API_KEY.

    Returns
    -------
    list[dict]
        Raw observation dicts matching the extraction-schema.md structure,
        each augmented with ``document_id`` and ``extraction_model``.

    Raises
    ------
    EnvironmentError
        If OPENAI_API_KEY is not set and dry_run is False.
    FileNotFoundError
        If the prompt template file is missing.
    ValueError
        If the API response does not contain valid JSON with an
        ``observations`` list.
    """
    prompt_template = None  # Only loaded when actually calling the API

    if dry_run:
        raw = copy.deepcopy(_DRY_RUN_RESPONSE)
    else:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "OPENAI_API_KEY environment variable is not set. "
                "Set it before calling extract_observations, or pass dry_run=True."
            )

        prompt_template = _load_prompt_template()

        from openai import OpenAI

        client = OpenAI(api_key=api_key)

        system_prompt = (
            "You are a historical document analyst specialising in World War II naval history. "
            "Extract observations strictly according to the schema provided. "
            "Return only valid JSON. Do not add commentary outside the JSON object."
        )
        user_prompt = (
            f"{prompt_template or ''}\n\n"
            f"Document ID: {document_id}\n\n"
            f"Text to extract from:\n{text}"
        )

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content or ""
        try:
            raw = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"API returned non-JSON content: {content[:200]}"
            ) from exc

    observations = raw.get("observations")
    if not isinstance(observations, list):
        raise ValueError(
            f"Expected 'observations' list in API response, got: {type(observations)}"
        )

    # Tag each observation with its source document and model for traceability.
    for obs in observations:
        obs.setdefault("document_id", document_id)
        obs.setdefault("extraction_model", model if not dry_run else "dry_run")

    return observations
