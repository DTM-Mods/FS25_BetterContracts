# Settings added by DTM (SET)
Two settings on the Better Contracts settings tab: "Precision Farming yield" and "Forage harvest". Like the
upstream settings, they are saved with the savegame and shared with every player in a multiplayer game.

## Precision Farming yield
- **SET-001** The settings tab has "Precision Farming yield" (`pfYield`) in its first section, right after
  "Delivery on harvest contracts", with seven choices: 70 % to 100 % in steps of 5 %.
- **SET-002** Its default is 100 %: in a new savegame, and when the savegame's settings file has no `pfYield`.
- **SET-003** It is saved as `BetterContracts#pfYield` in the savegame's `FS25_BetterContracts.xml` and read back
  when the savegame loads.
- **SET-004** Without `FS25_precisionFarming` the setting does nothing (PFY-002), so each time the settings tab
  opens its control and title are disabled (grayed out); with Precision Farming loaded they are enabled. Its value
  is still saved and synced (SET-003, SET-020).

## Forage harvest
- **SET-010** The settings tab has the switch "Forage harvest" (`genForage`) in the section "Contract generation",
  right after "Green crop harvest".
- **SET-011** Its default is on: in a new savegame, and when the savegame's settings file has no `genForage`.
- **SET-012** It is saved as `BetterContracts.generation#genForage` and read back when the savegame loads.
- **SET-013** Switching it on the settings tab changes contract generation right away (FORAGE-020).

## Multiplayer
- **SET-020** A player who joins gets both values from the server along with the other settings, in the order of
  the settings tab, and the game applies them there.
- **SET-021** A change on the settings tab is sent to the other side as a settings event that names the setting
  (`pfYield`, `genForage`) and carries its new choice.

## Texts
- **SET-030** The English title of the first is "Precision Farming yield", its tooltip "Share of the expected harvest
  amount used for harvest contracts, if Precision Farming is active. Lower values make contracts easier to fulfill
  with realistic yields".
- **SET-031** The English title of the second is "Forage harvest", its tooltip "Generate harvest contracts for
  clover, alfalfa and grass (map crops). Uses mowers / forage harvesters".
