# Specs

What DTM's edition of Better Contracts adds to the original mod, as numbered requirements. This repository is a fork
of [Mmtrx/FS25_BetterContracts](https://github.com/Mmtrx/FS25_BetterContracts): everything else the mod does is
upstream's and isn't specified here. The offline tests in `tests/` name the IDs they check (`python tests/run_all.py`);
`spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github, `ci/README.md`, section "Specs"), and the
CI build runs it with `spec-check: report`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**PFY-012**~~ Retired in 1.3.3.0, replaced by PFY-020.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [forage.md](forage.md) | Forage harvest contracts: grass-like crops, their vehicles, generation, windrow deliveries, loaded savegames | `FORAGE-` |
| [pfyield.md](pfyield.md) | The Precision Farming yield: the expected amount of a harvest contract and where it is used | `PFY-` |
| [settings.md](settings.md) | The two settings DTM added (Precision Farming yield, Forage harvest): values, defaults, savegame, multiplayer, texts | `SET-` |
| [compat.md](compat.md) | FS25_Contracts_Plus, the map crops log line, the debug log | `COMPAT-` |
| [package.md](package.md) | modDesc, the l10n files and the ModHub upload sheet | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything DTM writes for the player (color, center, plow; cover crop, not
`catch crop`): the spec check reports British spellings and terms. Upstream's own texts keep their wording, so that
merging upstream releases rarely conflicts; only a British spelling or term in an English text the player reads is
changed (PKG-004), never a key.
