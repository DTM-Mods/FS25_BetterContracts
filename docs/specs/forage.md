# Forage harvest contracts (FORAGE)
Harvest contracts for grass-like crops (clover, alfalfa, grass, and map crops that are mowed into a grass-type
windrow) lease mowers, loader wagons and forage harvesters instead of a combine, can be switched off on their own,
and the windrow a player sells counts toward the contract. The rest of harvest contracts is upstream's.

## Grass-like crops
- **FORAGE-001** A fruit type is grass-like when its name is `GRASS`, `MEADOW`, `CLOVER`, `ALFALFA` or `FIELDGRASS`.
- **FORAGE-002** Any other fruit type is grass-like when its windrow is `GRASS_WINDROW`, `CLOVER_WINDROW` or
  `ALFALFA_WINDROW`, in any letter case. A fruit with another windrow (straw, `HEMP_WINDROW`), with no windrow, or a
  fruit index the game doesn't know is not grass-like.
- **FORAGE-003** A fruit's windrow fill type comes from the game's fruit type manager: its method
  `getWindrowFillTypeIndexByFruitTypeIndex` when it has one, otherwise its table
  `fruitTypeIndexToWindrowFillTypeIndex`, otherwise the fill type named by the fruit's `windrowName`. When no
  windrow fill type is found, the fruit's `windrowName` itself is checked for FORAGE-002. No fruit index, no windrow.

## Vehicles
- **FORAGE-010** A harvest contract on a grass-like fruit asks for the vehicle variant `GREEN_FORAGE` when at least
  one harvest vehicle group of that variant is loaded, of any field size. Otherwise, and for every other fruit, it
  asks for the base game's variant (`GRAIN` for clover: a combine).
- **FORAGE-011** The vehicle groups offered for a harvest contract on a grass-like fruit (when it is created, when a
  savegame loads, in the vehicle selection dialog) are the `GREEN_FORAGE` groups of its field size whenever any
  `GREEN_FORAGE` group is loaded, whatever variant the contract itself reports. Other contracts get the groups of
  their own type, size and variant (all groups of their size when they report no variant), also when their fruit
  is grass-like: a sow contract on grass gets sowing groups.
- **FORAGE-012** `missionVehicles/baseGame.xml` adds nine `GREEN_FORAGE` harvest groups, three per field size, all
  of them base game vehicles (`$data/vehicles/...`). Each has a mower, a direct cutter or a self-propelled mower,
  and a loader wagon or a forage harvester.
- **FORAGE-013** The three small groups, in this order: `johnDeere/series6R/series6RLarge` (motor 3),
  `samasz/kdf341S`, `samasz/xt390`, `same/virtus135RVShift`, `fendt/tigo75VR`; then `same/virtus135RVShift`,
  `vermeer/tm1410`, `valtra/sSeries`, `poettinger/bossAlpin251`; then `claas/jaguar990TT`, `claas/directDisc500`,
  `johnDeere/series6R/series6RLarge` (motor 3), `poettinger/faro4010D`.
- **FORAGE-014** The three medium groups: `fendt/vario700` (motor 2), `kuhn/gmd3123F`, `kuhn/gmd8730`,
  `valtra/sSeries`, `poettinger/jumbo8450DB`; then `samasz/kdf341S`, `samasz/kdd941STH`,
  `masseyFerguson/series9S` (motor 4), `fendt/vario700` (motor 2), `schuitemaker/rapide580V`; then
  `claas/jaguar990TT`, `claas/directDisc500`, `valtra/sSeries`, `bergmann/shuttle490S`.
- **FORAGE-015** The three large groups: `krone/bigX1180`, `krone/xDisc620`, `fendt/vario700` (motor 2),
  `rudolphSohn/tdk301RP` twice; then `krone/bigM450`, `claas/jaguar990TT`, `claas/pickUp300`,
  `johnDeere/series8R` (motor 2), `rudolphSohn/tdk301RP`; then `newHolland/fr780`, `newHolland/fb130`,
  `johnDeere/series8R` (motor 2), `rudolphSohn/tdk301RP` twice.
- **FORAGE-016** When no `GREEN_FORAGE` harvest group is loaded at the first lookup of vehicle groups for a contract
  (another mod emptied the mission vehicle list after Better Contracts loaded its groups), that lookup adds the
  groups of `missionVehicles/baseGame.xml` again and logs
  `[BC] mission vehicle groups were reset by another mod, re-adding BetterContracts groups`. This check runs once
  per game; it adds nothing while `GREEN_FORAGE` groups are loaded, and nothing when a `userDefined.xml` with
  `overwrite="true"` replaced the vehicle list.
- **FORAGE-017** In the base game, all nine `GREEN_FORAGE` groups load: every vehicle file they name exists in the
  game's store, and the mowers, cutters, loader wagons and forage harvesters can harvest and carry clover and
  grass. [manual]
- **FORAGE-018** The groups added again (FORAGE-016) load the same way as the first time: the file's vehicle file
  names are relative to the base folder the game gave the first load, and its required mods (`requiredMods`) are
  checked again from that file, not taken over from a `userDefined.xml` checked in between.

## Contract generation
- **FORAGE-020** A harvest contract for a field whose fruit is grass-like is a forage harvest: it is generated only
  while the setting "Forage harvest" is on (SET-010), whatever the settings for grain, root crops, vegetables and
  green crops say, and whether or not `GREEN_FORAGE` groups are loaded.
- **FORAGE-021** Harvest contracts for other crops don't depend on "Forage harvest": wheat follows "Grain harvest",
  peas follow "Green crop harvest".

## Deliveries
- **FORAGE-030** When a farm sells a fill type at a selling station, and that farm has a running harvest contract
  on a grass-like fruit that sells to this station, whose windrow fill type is the one sold, the sale is booked as
  the contract's fill type, so it counts toward the contract. This needs the station to accept the contract's fill
  type, or to have no list of accepted fill types.
- **FORAGE-031** Every other sale goes through as it is: another farm, another station, a contract that isn't
  running, a contract that isn't a harvest, a fruit that isn't grass-like, a fill type that isn't the fruit's
  windrow, or a station that doesn't accept the contract's fill type. The amount and the other arguments always
  pass through unchanged, and the game's own result is returned.
- **FORAGE-032** Sales are only hooked when the game's selling station has `addFillLevelFromTool`.

## Loaded savegames
- **FORAGE-040** When a savegame loads, each harvest contract on a grass-like fruit gets its list of vehicle groups
  again (FORAGE-011). A contract not yet accepted whose saved vehicle group isn't in that list gets one of the listed
  groups instead (its vehicles and its group identifier). Accepted contracts keep their group, and contracts on
  other crops aren't touched at this point.
- **FORAGE-042** With `FS25_AdditionalContracts` loaded, its chaff, fruit collect and bale collect contracts on a
  grass-like fruit are treated the same way when a savegame loads (FORAGE-040), with the groups of their own type,
  size and variant (FORAGE-011).
- **FORAGE-041** With debug on, each such contract logs one line: `[BC] grass harvest <fruit> on field <field>:
  status <status>, basegame variant <variant>, used variant <variant of the first group>, groups <count>, vehicle
  group <before> -> <after>`.
