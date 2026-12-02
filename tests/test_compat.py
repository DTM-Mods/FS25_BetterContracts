"""Other mods and the log (docs/specs/compat.md, COMPAT-)."""
from harness import Game, check, test

CP = "FS25_Contracts_Plus"
WARNING = ("[FS25_BetterContracts] FS25_Contracts_Plus is active. It overrides contract generation and mission "
           "vehicles of BetterContracts. Please disable one of the two mods.")
BASE_FRUITS = ["WHEAT", "BARLEY", "OAT", "CANOLA", "SORGHUM", "SUNFLOWER", "SOYBEAN", "MAIZE", "POTATO", "SUGARBEET",
               "COTTON", "SUGARCANE", "POPLAR", "GRASS", "MEADOW", "OILSEEDRADISH", "RICE", "RICELONGGRAIN",
               "SPINACH", "PEA", "GREENBEAN", "CARROT", "PARSNIP", "BEETROOT", "GRAPE", "OLIVE", "ONION"]
HEADER = "[FS25_BetterContracts] map/mod crops and their harvest contract vehicles:"


@test
def contracts_plus_warning():
    g = Game(mods=[CP]).start()
    check(WARNING in g.log("warning"), f"COMPAT-001 the warning in the log: {g.log('warning')}")
    notes = [(n.kind, n.text) for n in g.g.NOTIFICATIONS.values()]
    check(notes == [("CRITICAL", WARNING[len("[FS25_BetterContracts] "):])],
          f"COMPAT-001 the same text as a critical in-game notification: {notes}")
    g = Game(mods=[CP])
    g.g.g_currentMission.addIngameNotification = None
    g.start()
    check(WARNING in g.log("warning") and len(g.g.NOTIFICATIONS) == 0,
          "COMPAT-001 without in-game notifications only the log line")


@test
def contracts_plus_limits():
    g = Game(mods=[CP]).start()
    mm = g.g.MissionManager
    check(mm.MAX_MISSIONS_PER_GENERATION == 4 and mm.MAX_TRIES_PER_GENERATION == 5,
          f"COMPAT-002 the base game limits 4 and 5: {mm.MAX_MISSIONS_PER_GENERATION} {mm.MAX_TRIES_PER_GENERATION}")


def start_with_reset(g):
    """Like Game.start(), but another mod empties the mission vehicle list before the mission starts."""
    g.setup_crops([("WHEAT", "STRAW"), ("CLOVER", "CLOVER_WINDROW")])
    g.bc.initialize(g.bc)
    g.load_groups()
    g.bc.onPostLoadMap(g.bc, None, None)
    g.run("g_missionManager.missionVehicles = {}")
    g.bc.onStartMission(g.bc)
    return g


@test
def contracts_plus_vehicles():
    g = start_with_reset(Game(mods=[CP]))
    check(len(g.groups("GREEN_FORAGE")) == 9, "COMPAT-003 with Contracts Plus the groups are added again at start")
    g = start_with_reset(Game())
    check(len(g.groups("GREEN_FORAGE")) == 0, "COMPAT-003 (without Contracts Plus nothing is added at start)")


@test
def without_contracts_plus():
    g = Game().start()
    mm = g.g.MissionManager
    check(WARNING not in g.log("warning") and len(g.g.NOTIFICATIONS) == 0,
          "COMPAT-004 without Contracts Plus no warning, no notification")
    check(mm.MAX_MISSIONS_PER_GENERATION == 10 and mm.MAX_TRIES_PER_GENERATION == 20,
          "COMPAT-004 without Contracts Plus the limits stay as they are")


def crops_line(g):
    lines = [x for x in g.log("info") if x.startswith(HEADER)]
    check(len(lines) <= 1, "COMPAT-010 one line")
    return lines[0] if lines else None


@test
def map_crops_line():
    g = Game()
    g.g.BASE_VARIANTS.SWEETPOTATO = "POTATO"
    g.g.BASE_VARIANTS.NOHARVEST = False
    g.start(crops=[("WHEAT", "STRAW"), ("CLOVER", "CLOVER_WINDROW"), ("TRITICALE", "STRAW"), ("SWEETPOTATO", None),
                   ("NOHARVEST", None), ("LUZERNE", "ALFALFA_WINDROW")])
    expected = "\n".join([
        HEADER,
        "  CLOVER           -> GREEN_FORAGE (mow / forage harvester)",
        "  TRITICALE        -> GRAIN (combine) - check if correct",
        "  SWEETPOTATO      -> POTATO",
        "  NOHARVEST        -> none",
        "  LUZERNE          -> GREEN_FORAGE (mow / forage harvester)",
    ])
    line = crops_line(g)
    check(line == expected, f"COMPAT-010 the map crops line:\n{line}")
    g = Game().start(groups=False, crops=[("CLOVER", "CLOVER_WINDROW")])
    check(crops_line(g) == HEADER + "\n  CLOVER           -> GREEN_FORAGE (mow / forage harvester)",
          "COMPAT-010 grass-like crops are listed as GREEN_FORAGE even without such groups")


@test
def base_fruits_left_out():
    g = Game().start(crops=[(n, None) for n in BASE_FRUITS])
    check(crops_line(g) is None, "COMPAT-011 a map with only base game fruits gets no line")
    g = Game().start(crops=[(n, None) for n in BASE_FRUITS] + [("TRITICALE", None)])
    check(crops_line(g) == HEADER + "\n  TRITICALE        -> GRAIN (combine) - check if correct",
          f"COMPAT-011 only the map's own fruit is listed: {crops_line(g)}")
    check(sorted(BASE_FRUITS) == sorted(g.bc.BASE_FRUITS.keys()), "COMPAT-011 the base game list has 27 names")


@test
def debug_groups_line():
    for missing, value in ((False, "true"), (True, "false")):
        g = Game()
        g.setup_crops([("WHEAT", "STRAW"), ("CLOVER", "CLOVER_WINDROW")])
        g.bc.initialize(g.bc)
        g.bc.config.debug = True
        if missing:  # no GREEN_FORAGE group can load: their harvesters and loader wagons aren't in the store
            for name in ("claas/jaguar990TT/jaguar990TT", "krone/bigX1180/bigX1180", "newHolland/fr780/fr780",
                         "fendt/tigo75VR/tigo75VR", "poettinger/jumbo8450DB/jumbo8450DB",
                         "poettinger/bossAlpin251/bossAlpin251", "schuitemaker/rapide580V/rapide580V"):
                g.g.g_storeManager.missing[f"data/vehicles/{name}.xml"] = True
        g.load_groups()
        line = f"[BC] GREEN_FORAGE harvest vehicle groups loaded: {value}"
        check(line in g.log("info"), f"COMPAT-020 the debug line says {value}")
    g = Game()
    g.setup_crops([("WHEAT", "STRAW")])
    g.bc.initialize(g.bc)
    g.load_groups()
    check(not [x for x in g.log() if "GREEN_FORAGE harvest vehicle groups" in x], "COMPAT-020 no line with debug off")
