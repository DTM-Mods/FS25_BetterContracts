# Precision Farming yield (PFY)
Precision Farming's realistic yields often don't reach the amount the base game expects from a harvest contract.
With Precision Farming loaded, the setting "Precision Farming yield" scales down the amount a harvest contract
expects, and Better Contracts' numbers for that contract follow it. The base game's own contract logic is untouched.

## The expected amount
- **PFY-001** With `FS25_precisionFarming` loaded, the amount a harvest contract expects is the game's expected
  liters times the setting "Precision Farming yield" (SET-001); an unset yield counts as 100 %.
- **PFY-002** Without Precision Farming, and for every contract type other than harvest (chaff, mow and bale, fruit
  collect, ...), the amount expected is the game's expected liters unchanged. A contract without expected liters
  expects 0.

## Where it is used
- **PFY-010** When a harvest contract is added to the list, the amount the player may keep is
  `floor(expected * (1 - share to deliver))`, the extra profit is that amount times the selling station's price, and
  the amount to deliver is `ceil(expected - keep)`.
- **PFY-011** The details of a new harvest contract show "Must deliver:" as `expected - keep` and "Can keep:" as
  `keep`, both rounded to 100 l. The details of a running one show "Delivered:" (rounded to 100 l) and "To go:" as
  `expected - keep - delivered` rounded to 100 l, never below 0. Both show "Profit from harvest:" as `keep` times
  the selling station's price.
- **PFY-012** The completion of a harvest contract is
  `min(1, 0.8 * min(1, field share) + 0.2 * min(1, delivered / expected / share to deliver))`, with the
  expected amount of PFY-001. The field share is the field's completion divided by upstream's setting for the share
  of the field to work (95 % by default).
- **PFY-013** The second progress bar of an active contract shows `delivered / (expected - keep)` as a percentage,
  with the expected amount of PFY-001.
- **PFY-014** A harvest contract whose expected amount (PFY-001) is 0 counts its delivery share as 1 (nothing left to
  deliver), so its completion is `min(1, 0.8 * min(1, field share) + 0.2)`: a number, never NaN or infinite.
- **PFY-015** When the amount to deliver (`expected - keep`) is 0, the second progress bar shows 100 % and is full,
  never `inf%` or `nan%`.
