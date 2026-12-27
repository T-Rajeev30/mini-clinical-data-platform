"""The public demo on Vercel: the real pipeline, auditor and website, on invented patients only.

Vercel starts fresh copies when it likes, so each copy invents the same patients, cleans them, and begins a new
question history. The hackathon data is never uploaded.
"""
import os
import secrets
import tempfile
from pathlib import Path

os.environ["CLINICAL_SECRET"] = secrets.token_hex(32)   # a throwaway key: these patients do not exist

from clinical.api import create_app
from clinical.pipeline import run
from deploy.people import invent

folder = Path(tempfile.mkdtemp())
run(invent(folder / "data"), folder / "out")
app = create_app(folder / "out", hosts=["*"])
