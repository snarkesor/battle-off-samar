#!/usr/bin/env python
"""
Translate scanned Japanese naval documents to English using GPT-4o vision.

Each page image is sent to GPT-4o with a prompt asking for:
  1. Full transcription of the Japanese text
  2. English translation
  3. Notes on any navigational data, times, positions, or vessel names

Output: one markdown file per PDF, saved alongside the source.

Usage:
  python scripts/translate_docs.py /Users/hsr/Projects/samar/sources/tone1.pdf
  python scripts/translate_docs.py /Users/hsr/Projects/samar/sources/tone1.pdf tone2.pdf tone3.pdf
"""

import base64
import os
import sys
import time
from pathlib import Path

import pdf2image
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

SYSTEM_PROMPT = """You are a specialist translator of Imperial Japanese Navy documents from World War II.

For each page image you receive:

1. TRANSCRIPTION: Transcribe the Japanese text exactly as written, preserving the original characters. Mark illegible sections as [illegible].

2. TRANSLATION: Provide a complete English translation. Preserve:
   - All times (convert to 24h format, note if ship's time or zone time is ambiguous)
   - All compass bearings, courses and headings (note if magnetic or true)
   - All ranges and distances with original units
   - All ship names (romanize Japanese names, note original)
   - All position coordinates exactly as written
   - All speed values with original units

3. NAVIGATIONAL NOTES: List any discrete navigational facts on this page:
   - Positions (lat/lon or relative)
   - Courses and headings
   - Speeds
   - Bearings to other vessels
   - Times of maneuvers or events

Format each page as:

## Page N

### Japanese Transcription
[text]

### English Translation
[text]

### Navigational Notes
[bullet list of facts, or "None on this page"]

---
"""

def encode_image(image) -> str:
    """Encode a PIL image as base64 JPEG."""
    import io
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def translate_pdf(pdf_path: Path, client: OpenAI, dpi: int = 200) -> str:
    """Convert PDF to images and translate each page. Returns full markdown."""
    print(f"\nConverting {pdf_path.name} to images...")
    pages = pdf2image.convert_from_path(str(pdf_path), dpi=dpi)
    print(f"  {len(pages)} pages")

    output_parts = [
        f"# Translation: {pdf_path.name}\n",
        f"**Source file:** {pdf_path}\n",
        f"**Pages:** {len(pages)}\n",
        f"**Translated by:** GPT-4o (vision)\n",
        f"**Translation date:** {time.strftime('%Y-%m-%d')}\n\n",
        "---\n\n",
        "> **Research note:** This is an AI translation of a primary source document. ",
        "All navigational values, times and positions must be verified against the original ",
        "before use as historical evidence. Extracted observations require human review ",
        "before entry into the reconstruction database.\n\n",
        "---\n\n",
    ]

    for i, page_img in enumerate(pages, 1):
        print(f"  Translating page {i}/{len(pages)}...", end=" ", flush=True)
        b64 = encode_image(page_img)

        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": f"This is page {i} of {len(pages)} from a Japanese naval document "
                                        f"({pdf_path.name}). Please transcribe and translate it.",
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{b64}",
                                    "detail": "high",
                                },
                            },
                        ],
                    },
                ],
                max_tokens=4096,
                temperature=0.1,
            )
            page_text = response.choices[0].message.content or "[No response]"
            print("ok")
        except Exception as e:
            page_text = f"## Page {i}\n\n**ERROR:** {e}\n"
            print(f"ERROR: {e}")

        output_parts.append(page_text)
        output_parts.append("\n\n---\n\n")

        # Brief pause to avoid rate limiting
        if i < len(pages):
            time.sleep(0.5)

    return "".join(output_parts)


def main():
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    client = OpenAI(api_key=api_key)

    if len(sys.argv) < 2:
        print("Usage: python scripts/translate_docs.py <file.pdf> [file2.pdf ...]")
        sys.exit(1)

    for arg in sys.argv[1:]:
        pdf_path = Path(arg)
        if not pdf_path.exists():
            print(f"File not found: {pdf_path}", file=sys.stderr)
            continue

        out_path = pdf_path.parent / (pdf_path.stem + "-translation.md")
        print(f"\n{'='*60}")
        print(f"Translating: {pdf_path.name}")
        print(f"Output:      {out_path}")
        print(f"{'='*60}")

        markdown = translate_pdf(pdf_path, client)

        out_path.write_text(markdown, encoding="utf-8")
        print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
