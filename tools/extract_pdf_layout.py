#!/usr/bin/env python3
"""Regenerate evidence/docs/geo-data-dictionary-layout.txt from the captured
data-dictionary PDF (requires pypdf). The committed layout text is the build
input; this tool only re-derives it from the pinned PDF."""
import sys
from pypdf import PdfReader

r = PdfReader(sys.argv[1] if len(sys.argv) > 1 else "evidence/docs/geo-data-dictionary.pdf")
for p in r.pages:
    print(p.extract_text(extraction_mode="layout"))
    print("\f")
