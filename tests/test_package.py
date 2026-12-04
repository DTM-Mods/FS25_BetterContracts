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


# what this edition adds, in the words each language uses for it
ADDITIONS = {
    "en": ["forage harvest contracts", "Precision Farming yield", "FS25_Contracts_Plus"],
    "de": ["Grünfutter", "Precision Farming Ertrag", "FS25_Contracts_Plus"],
    "fr": ["fourrage", "Rendement Precision Farming", "FS25_Contracts_Plus"],
}


def changelog_entry(text, header):
    """The lines of one changelog entry: from its header up to the next blank line."""
    start = text.index(header)
    return text[start:].split("\n\n", 1)[0]


@test
def mod_desc_changelog_every_language():
    md = mod_desc()
    version = md.findtext("version")
    langs = sorted(e.tag for e in md.find("description"))
    check(langs == ["de", "en", "fr"], f"PKG-003 modDesc's description languages: {langs}")
    for lang, words in ADDITIONS.items():
        text = md.find(f"description/{lang}").text.replace("\r\n", "\n").strip()
        check(text.startswith(f"Changelog v{version}\n"),
              f"PKG-003 the {lang} description starts with Changelog v{version}")
        entry = changelog_entry(text, f"Changelog v{version}")
        missing = [w for w in words if w not in entry]
        check(not missing, f"PKG-003 the {lang} entry for {version} names this edition's additions: missing {missing}")


BRITISH = re.compile(r"\b(cancell\w*|maize|colour\w*|centre\w*|metres?|fertilis\w*|"
                     r"tyres?|plough\w*|grey|licence|programme|dialogue|organis\w*|catch crops?|lorry|lorries|"
                     r"oilseed rape|travell\w*)\b", re.IGNORECASE)


@test
def english_texts_american():
    texts = l10n("en")
    check("canceling a contract" in texts["bc_hardMode_tooltip"],
          f"PKG-004 bc_hardMode_tooltip says canceling: {texts['bc_hardMode_tooltip']}")
    check("canceled contract" in texts["bc_hardPenalty_tooltip"],
          f"PKG-004 bc_hardPenalty_tooltip says canceled: {texts['bc_hardPenalty_tooltip']}")
    check("including corn," in texts["bc_genGrain_tooltip"],
          f"PKG-004 bc_genGrain_tooltip says corn: {texts['bc_genGrain_tooltip']}")
    british = sorted({f"{k}: {m.group(0)}" for k, v in texts.items() for m in BRITISH.finditer(v or "")})
    check(not british, f"PKG-004 l10n_en.xml has no British spelling or term: {british}")


@test
def sheet_changelog():
    version = mod_desc().findtext("version")
    text = sheet().replace("\r\n", "\n")
    for lang, section, header in (("en", "## Description English", f"Changelog {version}:"),
                                  ("de", "## Description German", f"Changelog {version}:"),
                                  ("fr", "## Description French", f"Changelog {version} :")):
        block = text.split(section, 1)[1].split("```", 2)[1]
        check(header in block, f"PKG-013 the sheet's {lang} description has {header!r}")
        entry = changelog_entry(block, header)
        check(entry.strip() == block[block.index(header):].strip(),
              f"PKG-013 the {lang} changelog of {version} ends the description")
        missing = [w for w in ADDITIONS[lang] if w.lower() not in entry.lower()]
        check(not missing, f"PKG-013 the sheet's {lang} changelog names this edition's additions: missing {missing}")
    notes = text.split("## Before uploading", 1)[1]
    found = set(re.findall(r"\b1\.\d+\.\d+\.\d+\b", notes)) - {"1.3.2.0", "1.3.0.7"}
    check(found == {version}, f"PKG-013 the notes under Before uploading give modDesc's version: {sorted(found)}")
