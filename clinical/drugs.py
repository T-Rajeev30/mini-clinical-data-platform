"""Turn a prescription label into its generic drug name.

"24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet" -> "metformin"
"sacubitril 97 MG / valsartan 103 MG Oral Tablet" -> "sacubitril / valsartan"
"""
import csv
import re
from pathlib import Path

BRANDS = {row["brand"]: row["generic"] for row in csv.DictReader(
    (Path(__file__).parent / "reference" / "brand_names.csv").open())}

STRENGTH = re.compile(
    r"\b\d[\d.,]*\s*(mg|mcg|ml|unt|actuat|hr)(\s*/\s*(ml|hr|actuat|mg))?(?![a-z])")
FORM_WORDS = re.compile(
    r"\b(extended release|delayed release|abuse-deterrent|metered dose inhaler|dry powder inhaler|"
    r"prefilled syringe|pen injector|auto-injector|transdermal system|transdermal patch|"
    r"intrauterine system|drug implant|vaginal ring|topical cream|mucosal spray|"
    r"(oral|chewable|injectable|inhalant|inhalation)|tablet|capsule|solution|suspension|"
    r"injection|modified|porcine|macrocrystals|nda\d+)\b")
SALTS = re.compile(
    r"\b(hydrochloride|hydrocholoride|hydrobromide|sulfate|sodium|potassium|acetate|maleate|"
    r"monohydrate|bitartrate|succinate|propionate)\b")
# Here the "salt" word is part of the drug itself.
SALT_IS_THE_DRUG = {"sodium chloride", "potassium chloride", "ferrous sulfate", "calcium carbonate"}


def generic_name(label):
    text = label.lower()
    for brand, generic in BRANDS.items():
        if re.search(rf"\b{re.escape(brand)}\b", text):
            return generic
    text = re.sub(r"\[.*?\]", " ", text)
    text = FORM_WORDS.sub(" ", STRENGTH.sub(" ", text))
    names = {_clean_ingredient(part) for part in text.split("/")}
    return " / ".join(sorted(names - {""})) or label.strip().lower()


def _clean_ingredient(text):
    name = " ".join(text.split())
    if name in SALT_IS_THE_DRUG:
        return name
    return " ".join(SALTS.sub(" ", name).split()) or name
