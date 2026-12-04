"""modDesc, the l10n files and the ModHub upload sheet (docs/specs/package.md, PKG-)."""
import re

from PIL import Image

from harness import ROOT, check, l10n, mod_desc, test

AUTHOR = "DTM Mods, Fennell (based on Better Contracts by Mmtrx)"
LANGUAGES = ["br", "cs", "cz", "da", "de", "en", "es", "fr", "it", "jp", "pl", "pt", "ru", "tr", "uk"]
DTM_TEXTS = ["bc_pfYield", "bc_pfYield_tooltip", "bc_genForage", "bc_genForage_tooltip", "bc_conflictContractsPlus"]


@test
def mod_desc_author_version():
    md = mod_desc()
    check(md.findtext("author") == AUTHOR, f"PKG-001 the author: {md.findtext('author')}")
    check(md.findtext("version") == "1.3.2.2", f"PKG-001 the version: {md.findtext('version')}")
    en = md.find("description/en").text.strip()
    check(en.startswith("Changelog v1.3.2.2\n"), "PKG-001 the English description starts with Changelog v1.3.2.2")


@test
def dtm_texts_everywhere():
    files = sorted(p.stem.split("_", 1)[1] for p in (ROOT / "l10n").glob("l10n_*.xml"))
    check(files == sorted(LANGUAGES), f"PKG-002 the mod's l10n files: {files}")
    for lang in LANGUAGES:
        texts = l10n(lang)
        missing = [k for k in DTM_TEXTS if not (texts.get(k) or "").strip()]
        check(not missing, f"PKG-002 l10n_{lang}.xml has every DTM text: missing {missing}")


def sheet():
    return (ROOT / "modhub" / "README.md").read_text(encoding="utf-8")


@test
def sheet_version_author():
    md = mod_desc()
    boxes = " ".join(f"`{d}`" for d in md.findtext("version").split("."))
    check(f"| Version | {boxes} |" in sheet(), f"PKG-010 the sheet's version boxes are modDesc's: {boxes}")
    check(f"| Author | {md.findtext('author')} |" in sheet(), "PKG-010 the sheet's author is modDesc's")


@test
def sheet_keys():
    check("D switches the details on and off, M shows the active contracts display" in sheet(),
          "PKG-011 the English description names D and M")
    check(re.search(r"\bD\b[^\n]*\bM\b", sheet().split("## Description German")[1]) is not None
          and re.search(r"\bD\b[^\n]*\bM\b", sheet().split("## Description French")[1]) is not None,
          "PKG-011 the German and French descriptions name D and M too")
    bindings = {b.get("action"): b.find("binding").get("input") for b in mod_desc().iter("actionBinding")}
    check(bindings.get("MENU_EXTRA_3") == "KEY_d" and bindings.get("BC_MTOGGLE") == "KEY_m",
          f"PKG-011 modDesc binds the details to D and the active contracts display to M: {bindings}")


@test
def sheet_icon():
    with Image.open(ROOT / "modhub" / "icon_512.png") as img:
        check(img.size == (512, 512), f"PKG-012 the ModHub icon is 512 x 512: {img.size}")
