# Package (PKG)
What DTM changed in modDesc and the l10n files, and the ModHub upload sheet in `modhub/`, whose facts must match
the mod.

## modDesc and texts
- **PKG-001** modDesc's author is "DTM Mods, Fennell (based on Better Contracts by Mmtrx)" and its version 1.3.2.2.
  Its English description starts with the entry "Changelog v1.3.2.2".
- **PKG-002** Every l10n file of the mod (br, cs, cz, da, de, en, es, fr, it, jp, pl, pt, ru, tr, uk) has the
  texts DTM added, none of them empty: `bc_pfYield`, `bc_pfYield_tooltip`, `bc_genForage`, `bc_genForage_tooltip`
  and `bc_conflictContractsPlus`.
- **PKG-003** Every description language of modDesc (en, de, fr) has the entry "Changelog v" plus modDesc's
  version, and that entry names what this edition adds: forage harvest contracts, the setting Precision Farming
  yield and the warning about `FS25_Contracts_Plus`.
- **PKG-004** The English texts the player reads are in American English, upstream's included (the keys stay):
  `bc_hardMode_tooltip` says "canceling", `bc_hardPenalty_tooltip` "canceled contract" and `bc_genGrain_tooltip`
  "corn", and `l10n_en.xml` has no British spelling or term.

## The ModHub upload sheet
- **PKG-010** `modhub/README.md` gives modDesc's version (one box per digit) and modDesc's author.
- **PKG-011** The keys the sheet names in its descriptions, D for the details and M for the active contracts
  display, are modDesc's bindings of `MENU_EXTRA_3` (`KEY_d`) and `BC_MTOGGLE` (`KEY_m`).
- **PKG-012** `modhub/icon_512.png` is 512 by 512 pixels.
- **PKG-013** Each of the sheet's three descriptions ends with the changelog of modDesc's version ("Changelog" plus
  the version), which names this edition's additions (forage harvest contracts, Precision Farming yield, the
  `FS25_Contracts_Plus` warning); the notes under "Before uploading" give modDesc's version too.
