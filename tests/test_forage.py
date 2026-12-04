"""Forage harvest contracts (docs/specs/forage.md, FORAGE-)."""
import xml.etree.ElementTree as ET

from harness import MOD_DIR, ROOT, Game, check, test


def fruit(g, name):
    return g.g.FruitType[name]


def fill(g, name):
    return g.g.g_fillTypeManager.nameToIndex[name]


def grass_like(g, name_or_index):
    index = fruit(g, name_or_index) if isinstance(name_or_index, str) else name_or_index
    return g.bc.isGrassLike(g.bc, index)


# --- grass-like crops -------------------------------------------------------------------------------------------

@test
def grass_like_by_name():
    names = ["GRASS", "MEADOW", "CLOVER", "ALFALFA", "FIELDGRASS"]
    g = Game().start(crops=[(n, None) for n in names] + [("WHEAT", "STRAW"), ("GRASSLAND", None)])
    for name in names:
        check(grass_like(g, name) is True, f"FORAGE-001 {name} is grass-like by its name, even without a windrow")
    check(grass_like(g, "WHEAT") is False, "FORAGE-001 wheat is not grass-like")
    check(grass_like(g, "GRASSLAND") is False, "FORAGE-001 only the listed names count, not every name with GRASS")


@test
def grass_like_by_windrow():
    crops = [("TRIFOLIUM", "CLOVER_WINDROW"), ("LUZERNE", "ALFALFA_WINDROW"), ("RYEGRASS", "GRASS_WINDROW"),
             ("KLEE", "clover_windrow"), ("HEMP", "HEMP_WINDROW"), ("LINSEED", "LINSEED_WINDROW"),
             ("OAT", "STRAW"), ("BEAN", None)]
    g = Game().start(crops=crops)
    for name in ("TRIFOLIUM", "LUZERNE", "RYEGRASS"):
        check(grass_like(g, name) is True, f"FORAGE-002 {name} is grass-like by its grass-type windrow")
    check(grass_like(g, "KLEE") is True, "FORAGE-002 the windrow name counts in any letter case")
    for name in ("HEMP", "LINSEED", "OAT", "BEAN"):
        check(grass_like(g, name) is False, f"FORAGE-002 {name} (another windrow or none) is not grass-like")
    check(grass_like(g, 99) is False, "FORAGE-002 a fruit index the game doesn't know is not grass-like")


@test
def windrow_lookup():
    crops = [("TRIFOLIUM", "CLOVER_WINDROW"), ("WHEAT", "STRAW"), ("BEAN", None)]
    for api in ("method", "map", "name"):
        g = Game().start(crops=crops, api=api)
        wr = g.bc.getWindrowFillType(g.bc, fruit(g, "TRIFOLIUM"))
        check(wr == fill(g, "CLOVER_WINDROW"), f"FORAGE-003 ({api}) the windrow fill type of a clover-like fruit")
        check(g.bc.getWindrowFillType(g.bc, fruit(g, "WHEAT")) == fill(g, "STRAW"),
              f"FORAGE-003 ({api}) the windrow fill type of wheat is straw")
        check(not g.bc.getWindrowFillType(g.bc, fruit(g, "BEAN")), f"FORAGE-003 ({api}) a fruit without windrow")
        check(g.bc.getWindrowFillType(g.bc, None) is None, f"FORAGE-003 ({api}) no fruit index, no windrow")
        check(grass_like(g, "TRIFOLIUM") is True, f"FORAGE-003 ({api}) is used by FORAGE-002")

    # the method comes before the table, the table before the fruit's windrowName
    g = Game().start(crops=crops, api="method")
    straw, clover = fill(g, "STRAW"), fill(g, "CLOVER_WINDROW")
    tri = fruit(g, "TRIFOLIUM")
    g.g.g_fruitTypeManager.fruitTypeIndexToWindrowFillTypeIndex = g.lua.table_from({tri: straw})
    g.g.g_fruitTypeManager.fruitTypes[tri].windrowName = "STRAW"
    check(g.bc.getWindrowFillType(g.bc, tri) == clover, "FORAGE-003 the manager's method comes first")
    g.g.g_fruitTypeManager.getWindrowFillTypeIndexByFruitTypeIndex = None
    check(g.bc.getWindrowFillType(g.bc, tri) == straw, "FORAGE-003 then the manager's table")
    g.g.g_fruitTypeManager.fruitTypeIndexToWindrowFillTypeIndex = None
    check(g.bc.getWindrowFillType(g.bc, tri) == straw, "FORAGE-003 then the fruit's windrowName")

    # a windrowName without a fill type of that name: the name itself is checked
    g = Game().start(crops=[("TRIFOLIUM", ("CLOVER_WINDROW",)), ("HEMP", ("HEMP_WINDROW",))], api="name")
    check(not g.bc.getWindrowFillType(g.bc, fruit(g, "TRIFOLIUM")), "FORAGE-003 the windrow has no fill type")
    check(grass_like(g, "TRIFOLIUM") is True, "FORAGE-003 a windrowName without fill type is checked by name")
    check(grass_like(g, "HEMP") is False, "FORAGE-003 the name check is FORAGE-002's (hemp is not grass-like)")


# --- vehicles ---------------------------------------------------------------------------------------------------

@test
def vehicle_variant():
    g = Game().start()
    check(g.mission(fruit="CLOVER").getVehicleVariant(g.mission(fruit="CLOVER")) == "GREEN_FORAGE",
          "FORAGE-010 a clover harvest asks for GREEN_FORAGE vehicles")
    for name in ("GRASS", "ALFALFA", "MEADOW"):
        m = g.mission(fruit=name)
        check(m.getVehicleVariant(m) == "GREEN_FORAGE", f"FORAGE-010 {name} asks for GREEN_FORAGE vehicles")
    for name, variant in (("WHEAT", "GRAIN"), ("MAIZE", "MAIZE"), ("POTATO", "POTATO"), ("HEMP", "GRAIN")):
        m = g.mission(fruit=name)
        check(m.getVehicleVariant(m) == variant, f"FORAGE-010 {name} keeps the base game variant {variant}")
    # only large GREEN_FORAGE groups loaded: still GREEN_FORAGE
    g.run('''
        local hv = g_missionManager.missionVehicles.harvestMission
        for _, size in ipairs({"small", "medium"}) do
            hv[size] = table.ifilter(hv[size], function(e) return e.variant ~= "GREEN_FORAGE" end)
        end''')
    m = g.mission(fruit="CLOVER", size="small")
    check(m.getVehicleVariant(m) == "GREEN_FORAGE", "FORAGE-010 GREEN_FORAGE groups of any field size are enough")

    g = Game().start(groups=False)
    m = g.mission(fruit="CLOVER")
    check(m.getVehicleVariant(m) == "GRAIN", "FORAGE-010 without GREEN_FORAGE groups clover keeps the base variant")


@test
def vehicle_groups():
    g = Game().start()
    for size in ("small", "medium", "large"):
        m = g.mission(fruit="CLOVER", size=size)
        m.getVehicleVariant = g.run("return function() return 'GRAIN' end")
        groups = list(g.env.getGroups(m).values())
        check(len(groups) == 3 and all(x.variant == "GREEN_FORAGE" for x in groups),
              f"FORAGE-011 a {size} clover harvest gets the three {size} GREEN_FORAGE groups, "
              f"even when it reports GRAIN: {[x.variant for x in groups]}")
        expected = [grp for _, grp in g.groups("GREEN_FORAGE", size)]
        check([x.identifier for x in groups] == [x.identifier for x in expected],
              f"FORAGE-011 the {size} groups are the loaded ones")
    m = g.mission(fruit="WHEAT", size="medium")
    groups = list(g.env.getGroups(m).values())
    check(groups and all(x.variant == "GRAIN" for x in groups), "FORAGE-011 a wheat harvest gets GRAIN groups")
    # another contract type on a grass-like fruit keeps its own type's groups
    sow = g.mission(fruit="GRASS", size="medium", typeName="sowMission")
    sow.getVehicleVariant = g.run("return function() return 'GRAIN' end")
    groups = list(g.env.getGroups(sow).values())
    expected = [grp.identifier for grp in g.g.g_missionManager.missionVehicles.sowMission.medium.values()
                if grp.variant == "GRAIN"]
    check(expected and [x.identifier for x in groups] == expected,
          f"FORAGE-011 a sow contract on grass gets the medium GRAIN sowing groups: {[x.variant for x in groups]}")
    sow.getVehicleVariant = g.run("return function() return nil end")
    groups = list(g.env.getGroups(sow).values())
    check(len(groups) == len(list(g.g.g_missionManager.missionVehicles.sowMission.medium.values())) > len(expected),
          "FORAGE-011 a contract that reports no variant gets every group of its size")

    # without GREEN_FORAGE groups (and the re-add check done), a clover harvest gets its own variant's groups
    g = Game().start()
    g.bc.ownVecsChecked = True
    g.run('''
        local hv = g_missionManager.missionVehicles.harvestMission
        for size, list in pairs(hv) do
            hv[size] = table.ifilter(list, function(e) return e.variant ~= "GREEN_FORAGE" end)
        end''')
    m = g.mission(fruit="CLOVER", size="medium")
    groups = list(g.env.getGroups(m).values())
    check(groups and all(x.variant == "GRAIN" for x in groups),
          "FORAGE-011 without GREEN_FORAGE groups, clover gets the groups of the variant it reports")


def only_green_forage(g, groups, what):
    groups = list(groups.values())
    check(len(groups) == 3 and all(x.variant == "GREEN_FORAGE" for x in groups),
          f"FORAGE-011 {what}: the three medium GREEN_FORAGE groups, {[x.variant for x in groups]}")
    return groups


@test
def vehicle_groups_where_used():
    g = Game().start()
    grain = g.run("return function() return 'GRAIN' end")
    # a new contract (the mod's AbstractMission:init)
    m = g.mission(fruit="CLOVER", size="medium")
    m.getVehicleVariant = grain
    m.getVehicleGroup = g.run("return function() return {1} end")
    g.g.AbstractMission.init(m)
    groups = only_green_forage(g, m.groups, "a new clover contract")
    check(m.vehicleGroupIdentifier == groups[0].identifier, "FORAGE-011 a new clover contract leases one of them")
    # loading the savegame's contracts (the mod's addition to MissionManager:loadFromXMLFile)
    m = g.mission(fruit="CLOVER", size="medium", group=99)
    m.getVehicleVariant = grain
    g.g.g_missionManager.missions = g.lua.table(m)
    g.g.MissionManager.loadFromXMLFile(g.g.g_missionManager, "missions.xml")
    only_green_forage(g, m.groups, "a clover contract from the savegame")
    # the vehicle selection dialog
    m = g.mission(fruit="CLOVER", size="medium", group=99)
    m.getVehicleVariant = grain
    dialog = g.run('''return setmetatable({
        vehiclesList = {reloadData = function() end, setSelectedItem = function() end},
        vehicleTemplate = {unlinkElement = function() end}}, {__index = VehicleSelect})''')
    dialog.init(dialog, m)
    only_green_forage(g, dialog.groups, "the vehicle selection dialog for a clover contract")


CUTTERS = {"samasz/xt390", "kuhn/gmd8730", "vermeer/tm1410", "claas/directDisc500", "samasz/kdd941STH",
           "krone/xDisc620", "krone/bigM450", "newHolland/fb130"}
COLLECTORS = {"fendt/tigo75VR", "poettinger/jumbo8450DB", "poettinger/bossAlpin251", "poettinger/faro4010D",
              "schuitemaker/rapide580V", "bergmann/shuttle490S", "claas/jaguar990TT", "krone/bigX1180",
              "newHolland/fr780"}
JD6R, VARIO, SERIES8R = ("johnDeere/series6R/series6RLarge", 3), ("fendt/vario700", 2), ("johnDeere/series8R", 2)
TDK = "rudolphSohn/tdk301RP"
EXPECTED = {
    "small": [
        [JD6R, "samasz/kdf341S", "samasz/xt390", "same/virtus135RVShift", "fendt/tigo75VR"],
        ["same/virtus135RVShift", "vermeer/tm1410", "valtra/sSeries", "poettinger/bossAlpin251"],
        ["claas/jaguar990TT", "claas/directDisc500", JD6R, "poettinger/faro4010D"],
    ],
    "medium": [
        [VARIO, "kuhn/gmd3123F", "kuhn/gmd8730", "valtra/sSeries", "poettinger/jumbo8450DB"],
        ["samasz/kdf341S", "samasz/kdd941STH", ("masseyFerguson/series9S", 4), VARIO, "schuitemaker/rapide580V"],
        ["claas/jaguar990TT", "claas/directDisc500", "valtra/sSeries", "bergmann/shuttle490S"],
    ],
    "large": [
        ["krone/bigX1180", "krone/xDisc620", VARIO, TDK, TDK],
        ["krone/bigM450", "claas/jaguar990TT", "claas/pickUp300", SERIES8R, TDK],
        ["newHolland/fr780", "newHolland/fb130", SERIES8R, TDK, TDK],
    ],
}
IDS = {"small": "FORAGE-013", "medium": "FORAGE-014", "large": "FORAGE-015"}


def short(filename):
    """$data/vehicles/fendt/vario700/vario700.xml -> fendt/vario700 (the folder; series6RLarge keeps its file)."""
    parts = filename.split("vehicles/", 1)[1][:-4].split("/")
    return "/".join(parts[:2]) if parts[1] == parts[2] else "/".join(parts)


def xml_groups():
    root = ET.parse(ROOT / "missionVehicles" / "baseGame.xml").getroot()
    out = []
    for mission in root.findall("mission"):
        for grp in mission.findall("group"):
            if grp.get("variant") == "GREEN_FORAGE":
                out.append((mission.get("type"), grp))
    return out


@test
def green_forage_groups_in_xml():
    groups = xml_groups()
    check(len(groups) == 9 and all(t == "harvestMission" for t, _ in groups),
          "FORAGE-012 baseGame.xml has nine GREEN_FORAGE groups, all for harvest contracts")
    for size in ("small", "medium", "large"):
        of_size = [grp for _, grp in groups if grp.get("size") == size]
        check(len(of_size) == 3, f"FORAGE-012 three {size} GREEN_FORAGE groups")
        actual = []
        for grp in of_size:
            vehicles = grp.findall("vehicle")
            names = [short(v.get("filename")) for v in vehicles]
            check(all(v.get("filename").startswith("$data/vehicles/") for v in vehicles)
                  and all(v.get("requiredMod") is None for v in vehicles),
                  f"FORAGE-012 every vehicle of a {size} group is a base game vehicle: {names}")
            check(any(n in CUTTERS for n in names) and any(n in COLLECTORS for n in names),
                  f"FORAGE-012 a {size} group has a mower or cutter and a loader wagon or forage harvester: {names}")
            row = []
            for v, n in zip(vehicles, names):
                confs = {c.get("name"): int(c.get("id")) for c in v.findall("configuration")}
                row.append((n, confs["motor"]) if confs else n)
                check(set(confs) <= {"motor"}, f"{IDS[size]} only motor configurations: {n} {confs}")
            actual.append(row)
        check(actual == EXPECTED[size], f"{IDS[size]} the {size} GREEN_FORAGE groups: {actual}")


@test
def green_forage_groups_loaded():
    g = Game().start()
    for size in ("small", "medium", "large"):
        loaded = g.groups("GREEN_FORAGE", size)
        actual = []
        for _, grp in loaded:
            row = []
            for v in grp.vehicles.values():
                n = short("$" + v.filename)
                motor = v.configurations and v.configurations.motor
                row.append((n, motor) if motor else n)
            actual.append(row)
        check(actual == EXPECTED[size], f"{IDS[size]} the game loads the {size} GREEN_FORAGE groups: {actual}")


@test
def own_groups_added_again():
    reset = "g_missionManager.missionVehicles = {}"
    msg = "[BC] mission vehicle groups were reset by another mod, re-adding BetterContracts groups"
    g = Game().start()
    g.run(reset)
    m = g.mission(fruit="WHEAT", size="medium")
    groups = g.env.getGroups(m)
    check(len(g.groups("GREEN_FORAGE")) == 9, "FORAGE-016 the first group lookup after a reset adds the groups again")
    check(len(list(groups.values())) > 0, "FORAGE-016 and that lookup already finds them")
    check(g.log("info").count(msg) == 1, "FORAGE-016 with the log line")
    g.run(reset)
    g.env.getGroups(m)
    check(len(g.groups("GREEN_FORAGE")) == 0 and g.log("info").count(msg) == 1,
          "FORAGE-016 the check runs once per game")

    g = Game().start()
    g.env.getGroups(g.mission(fruit="WHEAT"))
    check(len(g.groups("GREEN_FORAGE")) == 9 and msg not in g.log("info"),
          "FORAGE-016 nothing is added while GREEN_FORAGE groups are loaded")

    g = Game().start()
    g.bc.overwrittenVehicles = True
    g.run(reset)
    g.env.getGroups(g.mission(fruit="WHEAT"))
    check(len(g.groups("GREEN_FORAGE")) == 0 and msg not in g.log("info"),
          "FORAGE-016 nothing is added when a userDefined.xml replaced the vehicle list")


@test
def own_groups_added_again_like_the_first_time():
    g = Game().start()
    # a userDefined.xml checked after baseGame.xml left its own required mods behind
    g.run("BetterContracts.modVehicles = {[1] = 'FS25_someUserMod', [2] = 'FS25_otherUserMod'}")
    g.run("""
        BC_LOADS = {}
        local load = BetterContracts.loadExtraMissionVehicles
        BetterContracts.loadExtraMissionVehicles = function(self, xmlFilename, baseDir, ...)
            table.insert(BC_LOADS, {file = xmlFilename, baseDir = baseDir,
                mod1 = self.modVehicles[1], mod2 = self.modVehicles[2]})
            return load(self, xmlFilename, baseDir, ...)
        end
        g_missionManager.missionVehicles = {}
    """)
    g.env.getGroups(g.mission(fruit="WHEAT", size="medium"))
    loads = list(g.env.BC_LOADS.values())
    check(len(loads) == 1 and loads[0].file == MOD_DIR + "missionVehicles/baseGame.xml",
          f"FORAGE-018 the groups are loaded again from baseGame.xml: {[l.file for l in loads]}")
    check(loads[0].baseDir == "/game/",
          f"FORAGE-018 with the base folder the game gave the first load, not the mod's: {loads[0].baseDir}")
    check(loads[0].mod1 is None and loads[0].mod2 is None,
          f"FORAGE-018 with baseGame.xml's required mods checked again: {loads[0].mod1}, {loads[0].mod2}")
    check(len(g.groups("GREEN_FORAGE")) == 9, "FORAGE-018 and all nine GREEN_FORAGE groups load")


# --- contract generation ----------------------------------------------------------------------------------------

def allow(g, name):
    g.g.g_fieldManager.missionField = g.g.newField(name)
    return g.bc.allowHarvest(g.bc)


def set_gen(g, **values):
    for k, v in values.items():
        g.bc.config[k] = v
    g.bc.updateGeneration(g.bc)


@test
def forage_generation():
    for groups in (True, False):
        g = Game().start(groups=groups)
        for name in ("CLOVER", "ALFALFA", "GRASS"):
            check(allow(g, name) is True, f"FORAGE-020 a {name} harvest is generated by default (groups {groups})")
        set_gen(g, genForage=False)
        for name in ("CLOVER", "ALFALFA", "GRASS"):
            check(allow(g, name) is False, f"FORAGE-020 no {name} harvest with Forage harvest off (groups {groups})")
        set_gen(g, genForage=True, genGrain=False, genGreen=False, genRoot=False, genVegetable=False)
        check(allow(g, "CLOVER") is True,
              f"FORAGE-020 a clover harvest only depends on Forage harvest, not on grain (groups {groups})")


@test
def other_crops_generation():
    g = Game().start()
    set_gen(g, genForage=False)
    check(allow(g, "WHEAT") is True and allow(g, "PEA") is True,
          "FORAGE-021 wheat and peas are generated with Forage harvest off")
    set_gen(g, genForage=True, genGrain=False)
    check(allow(g, "WHEAT") is False and allow(g, "PEA") is True, "FORAGE-021 wheat follows Grain harvest")
    set_gen(g, genGrain=True, genGreen=False)
    check(allow(g, "WHEAT") is True and allow(g, "PEA") is False, "FORAGE-021 peas follow Green crop harvest")


# --- deliveries ---------------------------------------------------------------------------------------------------

def selling_game():
    g = Game().start()
    return g


def sell(g, station, farm, fill_index):
    """Sells 500 l through the hooked SellingStation:addFillLevelFromTool; returns (booked fill type, result)."""
    before = len(g.g.SELLING)
    result = station.addFillLevelFromTool(station, farm, 500, fill_index, "TIP", "extra")
    rec = g.g.SELLING[before + 1]
    check(rec.delta == 500 and rec.toolType == "TIP" and rec.extra == "extra" and rec.farmId == farm
          and g.same(rec.station, station), "FORAGE-031 the amount and the other arguments pass through unchanged")
    check(result == 1000, "FORAGE-031 the game's own result is returned")
    return rec.fillTypeIndex


def running(g, fruit_name, station, farm=1, status=None, type_name="harvestMission"):
    m = g.mission(fruit=fruit_name, station=station, farmId=farm, typeName=type_name,
                  status=status if status is not None else g.g.MissionStatus.RUNNING)
    g.g.g_missionManager.missions = g.lua.table(m)
    return m


@test
def windrow_counts_for_contract():
    g = selling_game()
    clover, clover_wr = fill(g, "CLOVER"), fill(g, "CLOVER_WINDROW")
    station = g.g.newStation(g.lua.table_from({clover: True, clover_wr: True}))
    running(g, "CLOVER", station)
    check(sell(g, station, 1, clover_wr) == clover, "FORAGE-030 clover windrow is booked as clover for the contract")
    check(sell(g, station, 1, clover) == clover, "FORAGE-030 clover itself stays clover")
    station2 = g.g.newStation(None)
    running(g, "GRASS", station2)
    check(sell(g, station2, 1, fill(g, "GRASS_WINDROW")) == fill(g, "GRASS"),
          "FORAGE-030 a station without a list of accepted fill types: grass windrow is booked as grass")
    # the contract is found among others
    other = g.mission(fruit="WHEAT", station=station, farmId=1, status=g.g.MissionStatus.RUNNING)
    target = g.mission(fruit="ALFALFA", station=station, farmId=1, status=g.g.MissionStatus.RUNNING)
    g.g.g_missionManager.missions = g.lua.table(other, target)
    station.acceptedFillTypes[fill(g, "ALFALFA")] = True
    check(sell(g, station, 1, fill(g, "ALFALFA_WINDROW")) == fill(g, "ALFALFA"),
          "FORAGE-030 the farm's matching contract is found among its other contracts")


@test
def other_sales_unchanged():
    g = selling_game()
    clover, clover_wr = fill(g, "CLOVER"), fill(g, "CLOVER_WINDROW")
    station = g.g.newStation(g.lua.table_from({clover: True, clover_wr: True}))
    other_station = g.g.newStation(None)
    running(g, "CLOVER", station)
    check(sell(g, station, 2, clover_wr) == clover_wr, "FORAGE-031 another farm's windrow stays windrow")
    check(sell(g, other_station, 1, clover_wr) == clover_wr, "FORAGE-031 a sale at another station stays windrow")
    check(sell(g, station, 1, fill(g, "ALFALFA_WINDROW")) == fill(g, "ALFALFA_WINDROW"),
          "FORAGE-031 a fill type that isn't the fruit's windrow stays as it is")
    for status in ("CREATED", "PREPARING", "FINISHED"):
        running(g, "CLOVER", station, status=g.g.MissionStatus[status])
        check(sell(g, station, 1, clover_wr) == clover_wr, f"FORAGE-031 a contract that isn't running ({status}) "
              "doesn't count")
    running(g, "CLOVER", station, type_name="plowMission")
    check(sell(g, station, 1, clover_wr) == clover_wr, "FORAGE-031 a contract that isn't a harvest doesn't count")
    station.acceptedFillTypes[fill(g, "STRAW")] = True
    running(g, "WHEAT", station)
    check(sell(g, station, 1, fill(g, "STRAW")) == fill(g, "STRAW"),
          "FORAGE-031 wheat isn't grass-like: straw stays straw")
    only_windrow = g.g.newStation(g.lua.table_from({clover_wr: True}))
    running(g, "CLOVER", only_windrow)
    check(sell(g, only_windrow, 1, clover_wr) == clover_wr,
          "FORAGE-031 a station that doesn't accept clover gets the windrow")


@test
def sales_hook_needs_the_function():
    g = Game()
    g.g.SellingStation.addFillLevelFromTool = None
    g.start()
    check(g.g.SellingStation.addFillLevelFromTool is None,
          "FORAGE-032 without addFillLevelFromTool in the game nothing is hooked")
    g = Game()
    g.run("GAME_SELL = SellingStation.addFillLevelFromTool")
    g.start()
    check(g.run("return SellingStation.addFillLevelFromTool ~= GAME_SELL") is True,
          "FORAGE-032 with it, it is hooked")


# --- loaded savegames ---------------------------------------------------------------------------------------------

def loaded(g, fruit_name, status, group, size="small"):
    m = g.mission(fruit=fruit_name, status=status, group=group, size=size)
    m.field = g.g.newField(fruit_name)
    m.onSavegameLoaded(m)
    return m


@test
def saved_grass_contract_gets_new_group():
    g = Game().start()
    created, running_status = g.g.MissionStatus.CREATED, g.g.MissionStatus.RUNNING
    m = loaded(g, "CLOVER", created, 99)
    groups = list(m.groups.values())
    check(len(groups) == 3 and all(x.variant == "GREEN_FORAGE" for x in groups),
          "FORAGE-040 a loaded clover contract gets the GREEN_FORAGE groups of its size")
    check(m.vehicleGroupIdentifier in [x.identifier for x in groups] and m.vehicleGroupIdentifier != 99,
          "FORAGE-040 a contract not yet accepted with an unknown group gets a listed group")
    chosen = [x for x in groups if x.identifier == m.vehicleGroupIdentifier][0]
    check(len(list(m.vehiclesToLoad.values())) == len(list(chosen.vehicles.values()))
          and m.vehiclesToLoad[1].filename == chosen.vehicles[1].filename
          and m.vehiclesToLoad[2].filename == chosen.vehicles[2].filename,
          "FORAGE-040 and that group's vehicles")

    valid = groups[1].identifier
    m = loaded(g, "CLOVER", created, valid)
    check(m.vehicleGroupIdentifier == valid and m.vehiclesToLoad is None,
          "FORAGE-040 a contract whose saved group is listed keeps it")
    m = loaded(g, "CLOVER", running_status, 99)
    check(m.groups is not None and m.vehicleGroupIdentifier == 99 and m.vehiclesToLoad is None,
          "FORAGE-040 an accepted contract keeps its group")
    m = loaded(g, "WHEAT", created, 99)
    check(m.groups is None and m.vehicleGroupIdentifier == 99,
          "FORAGE-040 a contract on another crop isn't touched at this point")


@test
def saved_grass_contract_debug_line():
    g = Game().start()
    g.bc.config.debug = True
    loaded(g, "CLOVER", g.g.MissionStatus.CREATED, 99)
    expected = [x for x in g.log("info") if x.startswith("[BC] grass harvest")]
    first = g.groups("GREEN_FORAGE", "small")[0][1].identifier
    line = (f"[BC] grass harvest CLOVER on field 7: status 0, basegame variant GREEN_FORAGE, "
            f"used variant GREEN_FORAGE, groups 3, vehicle group 99 -> {first}")
    check(expected == [line], f"FORAGE-041 the debug line for a loaded grass contract: {expected}")
    g = Game().start()
    loaded(g, "CLOVER", g.g.MissionStatus.CREATED, 99)
    check(not [x for x in g.log() if x.startswith("[BC] grass harvest")], "FORAGE-041 no line with debug off")


@test
def additional_contracts_saved():
    g = Game(mods=["FS25_AdditionalContracts"])
    g.run('''
        local cls = setmetatable({}, {__index = AbstractFieldMission})
        function cls.onSavegameLoaded(self) end
        function cls.getDetails(self) return {} end
        g_missionManager:addMissionType("chaffMission", cls, {maxNumInstances = 10})''')
    g.start()
    g.run('''g_missionManager.missionVehicles.chaffMission = {small = {newGroup("GRAIN", 501),
        newGroup("GREEN_FORAGE", 502), newGroup("GRAIN", 503)}}''')
    grain = g.run("return function() return 'GRAIN' end")

    m = g.mission(fruit="GRASS", typeName="chaffMission", group=99)
    m.getVehicleVariant = grain
    m.field = g.g.newField("GRASS")
    m.onSavegameLoaded(m)
    ids = [x.identifier for x in (m.groups or g.lua.table()).values()]
    check(ids == [501, 503], f"FORAGE-042 a loaded chaff contract on grass gets its own GRAIN groups: {ids}")
    check(m.vehicleGroupIdentifier == 501 and m.vehiclesToLoad is not None,
          "FORAGE-042 not yet accepted, with an unknown group: it gets one of them")

    m = g.mission(fruit="GRASS", typeName="chaffMission", group=99, status=g.g.MissionStatus.RUNNING)
    m.getVehicleVariant = grain
    m.field = g.g.newField("GRASS")
    m.onSavegameLoaded(m)
    check(m.groups is not None and m.vehicleGroupIdentifier == 99, "FORAGE-042 an accepted chaff contract keeps it")

    m = g.mission(fruit="WHEAT", typeName="chaffMission", group=99)
    m.getVehicleVariant = grain
    m.field = g.g.newField("WHEAT")
    m.onSavegameLoaded(m)
    check(m.groups is None and m.vehicleGroupIdentifier == 99, "FORAGE-042 a chaff contract on wheat isn't touched")

    g = Game()
    g.run('''
        local cls = setmetatable({}, {__index = AbstractFieldMission})
        function cls.onSavegameLoaded(self) end
        g_missionManager:addMissionType("chaffMission", cls, {maxNumInstances = 10})''')
    g.start()
    g.run('g_missionManager.missionVehicles.chaffMission = {small = {newGroup("GRAIN", 501)}}')
    m = g.mission(fruit="GRASS", typeName="chaffMission", group=99)
    m.getVehicleVariant = g.run("return function() return 'GRAIN' end")
    m.field = g.g.newField("GRASS")
    m.onSavegameLoaded(m)
    check(m.groups is None and m.vehicleGroupIdentifier == 99,
          "FORAGE-042 without FS25_AdditionalContracts its contracts aren't touched")
