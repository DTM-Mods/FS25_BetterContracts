# Other mods and the log (COMPAT)
FS25_Contracts_Plus replaces contract generation and the mission vehicle list, which clashes with Better Contracts:
the player is told, and Better Contracts undoes what it can. The log also says which harvest vehicles the map's own
crops get, so missing vehicle groups can be added.

## FS25_Contracts_Plus
- **COMPAT-001** When `FS25_Contracts_Plus` is loaded, at mission start the log gets the warning
  `[FS25_BetterContracts] FS25_Contracts_Plus is active. It overrides contract generation and mission vehicles of
  BetterContracts. Please disable one of the two mods.` and the player gets the same text as a critical in-game
  notification, when the game offers in-game notifications.
- **COMPAT-002** It then sets `MissionManager.MAX_MISSIONS_PER_GENERATION` to 4 and
  `MissionManager.MAX_TRIES_PER_GENERATION` to 5, the base game values.
- **COMPAT-003** It also adds Better Contracts' vehicle groups again when they are gone (FORAGE-016).
- **COMPAT-004** Without `FS25_Contracts_Plus` there is no warning and no notification, and both limits stay as
  they are.

## Map crops in the log
- **COMPAT-010** At mission start, one info line `[FS25_BetterContracts] map/mod crops and their harvest contract
  vehicles:` lists, one per line, each fruit type that isn't a base game fruit (COMPAT-011), as two spaces, the name
  padded to 16 characters, ` -> ` and its vehicles: `GREEN_FORAGE (mow / forage harvester)` for a grass-like
  fruit, `GRAIN (combine) - check if correct` for the variant `GRAIN`, otherwise its variant, or `none` when it has
  no variant.
- **COMPAT-011** The base game fruits, which the line leaves out: `WHEAT`, `BARLEY`, `OAT`, `CANOLA`, `SORGHUM`,
  `SUNFLOWER`, `SOYBEAN`, `MAIZE`, `POTATO`, `SUGARBEET`, `COTTON`, `SUGARCANE`, `POPLAR`, `GRASS`, `MEADOW`,
  `OILSEEDRADISH`, `RICE`, `RICELONGGRAIN`, `SPINACH`, `PEA`, `GREENBEAN`, `CARROT`, `PARSNIP`, `BEETROOT`, `GRAPE`,
  `OLIVE`, `ONION`. A map with only these gets no line.

## Debug log
- **COMPAT-020** With debug on, loading the vehicle groups logs `[BC] GREEN_FORAGE harvest vehicle groups loaded:
  true`, or `false` when none were loaded.
