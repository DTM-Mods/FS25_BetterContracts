"""The settings DTM added (docs/specs/settings.md, SET-)."""
import xml.etree.ElementTree as ET

from harness import MOD_NAME, Game, check, l10n, near, test

SAVE_PATH = f"/savegame1/{MOD_NAME}.xml"
PF_TITLE = "Precision Farming yield"
PF_TOOLTIP = ("Share of the expected harvest amount used for harvest contracts, if Precision Farming is active. "
              "Lower values make contracts easier to fulfill with realistic yields")
FORAGE_TITLE = "Forage harvest"
FORAGE_TOOLTIP = ("Generate harvest contracts for clover, alfalfa and grass (map crops). "
                  "Uses mowers / forage harvesters")


def properties(g):
    """ControlProperties as a list of (kind, name): ("title", key) or ("setting", name)."""
    out = []
    for p in g.env.ControlProperties.values():
        out.append(("title", p.title) if p.title is not None else ("setting", p.name))
    return out


def section_of(props, name):
    title = None
    for kind, value in props:
        if kind == "title":
            title = value
        elif value == name:
            return title
    raise AssertionError(name)


def control(g, name):
    return g.bc.settingsMgr[name]


def texts(c):
    return list(c.elements[1].texts.values())


def saved(g):
    g.g.ItemSystem.save(g.g.ItemSystem)   # the game saves its items: the mod saves its settings first
    return ET.fromstring(g.files.vfs[SAVE_PATH])


@test
def pf_yield_control():
    g = Game().start()
    props = properties(g)
    names = [v for k, v in props if k == "setting"]
    check(names.index("pfYield") == names.index("toDeliver") + 1 and section_of(props, "pfYield") is None,
          "SET-001 Precision Farming yield comes right after the harvest delivery share, in the first section")
    check(props.index(("setting", "pfYield")) == props.index(("setting", "toDeliver")) + 1,
          "SET-001 right after it, no title between")
    c = control(g, "pfYield")
    check(texts(c) == ["70 %", "75 %", "80 %", "85 %", "90 %", "95 %", "100 %"],
          f"SET-001 seven choices, 70 % to 100 % in steps of 5 %: {texts(c)}")
    check(c.elements[2].text == PF_TITLE and c.elements[1].elements[1].text == PF_TOOLTIP,
          "SET-030 the control shows the English title and tooltip")
    values = [g.env.UIHelper.getControlValue(c, i) for i in range(1, 8)]
    check(all(near(v, 0.7 + 0.05 * i) for i, v in enumerate(values)), f"SET-001 the choices' values: {values}")


@test
def pf_yield_default():
    g = Game().start()
    check(near(g.bc.config.pfYield, 1.0), "SET-002 a new savegame starts at 100 %")
    check(control(g, "pfYield").elements[1].state == 7, "SET-002 the control shows 100 %")
    g = Game().start(savegame='<BetterContracts deliver="0.9"><generation/></BetterContracts>')
    check(near(g.bc.config.pfYield, 1.0), "SET-002 a settings file without pfYield gives 100 %")


@test
def pf_yield_saved():
    g = Game().start(savegame='<BetterContracts pfYield="0.85"><generation/></BetterContracts>')
    check(near(g.bc.config.pfYield, 0.85), "SET-003 pfYield is read from the savegame")
    check(control(g, "pfYield").elements[1].state == 4, "SET-003 the control shows 85 %")
    g.bc.config.pfYield = 0.75
    root = saved(g)
    check(root.tag == "BetterContracts" and near(float(root.get("pfYield")), 0.75),
          f"SET-003 pfYield is saved as BetterContracts#pfYield: {root.attrib}")
    g2 = Game().start(savegame=g.files.vfs[SAVE_PATH])
    check(near(g2.bc.config.pfYield, 0.75), "SET-003 and read back")


@test
def forage_control():
    g = Game().start()
    props = properties(g)
    names = [v for k, v in props if k == "setting"]
    check(section_of(props, "genForage") == "bc_missionGeneration", "SET-010 Forage harvest is in Contract generation")
    check(props.index(("setting", "genForage")) == props.index(("setting", "genGreen")) + 1,
          "SET-010 right after Green crop harvest")
    c = control(g, "genForage")
    check(c["min"] is None and c["values"] is None, "SET-010 Forage harvest is an on/off switch")
    check(c.elements[2].text == FORAGE_TITLE and c.elements[1].elements[1].text == FORAGE_TOOLTIP,
          "SET-031 the switch shows the English title and tooltip")
    check(len(names) == len(set(names)), "each setting once")


@test
def forage_default():
    g = Game().start()
    check(g.bc.config.genForage is True and control(g, "genForage").elements[1].state == 2,
          "SET-011 a new savegame starts with Forage harvest on")
    g = Game().start(savegame='<BetterContracts><generation genGrain="false"/></BetterContracts>')
    check(g.bc.config.genForage is True, "SET-011 a settings file without genForage gives on")
    check(g.bc.canHarvest.FORAGE is True, "SET-011 and forage contracts are generated")


@test
def forage_saved():
    g = Game().start(savegame='<BetterContracts><generation genForage="false"/></BetterContracts>')
    check(g.bc.config.genForage is False, "SET-012 genForage is read from the savegame")
    check(g.bc.canHarvest.FORAGE is False, "SET-012 and applied at mission start")
    root = saved(g)
    check(root.find("generation").get("genForage") == "false", "SET-012 saved as BetterContracts.generation#genForage")
    g.bc.config.genForage = True
    root = saved(g)
    check(root.find("generation").get("genForage") == "true", "SET-012 saved as true")
    g2 = Game().start(savegame=g.files.vfs[SAVE_PATH])
    check(g2.bc.config.genForage is True, "SET-012 and read back")


def click(g, name, state):
    """The player picks a choice on the settings tab (the control's onClick callback)."""
    mgr = g.bc.settingsMgr
    callback = control(g, name).elements[1].callbacks.onClickCallback
    mgr[callback](mgr, state)


@test
def forage_switch_takes_effect():
    g = Game().start()
    g.g.g_fieldManager.missionField = g.g.newField("CLOVER")
    check(g.bc.allowHarvest(g.bc) is True, "clover harvests are generated")
    click(g, "genForage", 1)
    check(g.bc.config.genForage is False and g.bc.canHarvest.FORAGE is False,
          "SET-013 switching Forage harvest off applies at once")
    check(g.bc.allowHarvest(g.bc) is False, "SET-013 no more clover harvests")
    click(g, "genForage", 2)
    check(g.bc.allowHarvest(g.bc) is True, "SET-013 switching it on again applies at once")


@test
def join_gets_values():
    server = Game().start(savegame='<BetterContracts pfYield="0.8"><generation genForage="false"/></BetterContracts>')
    client = Game().start()
    names = [s.name for s in server.bc.settingsMgr.settings.values()]
    check("pfYield" in names and "genForage" in names, "SET-020 both are in the list of synced settings")
    tab = [v for k, v in properties(server) if k == "setting"]
    check(names == tab, f"SET-020 the synced settings are in the order of the settings tab: {names}")
    server.bc.onWriteStream(server.bc, 1)
    written = list(server.streams.items[1])
    check(len(written) == len(names), "one value per setting")
    check(written[names.index("pfYield")] == ("Int32", 3) and written[names.index("genForage")] == ("Int32", 1),
          f"SET-020 written in the order of the settings tab: 80 % is choice 3, off is choice 1: {written}")
    client.streams.items[1] = written
    client.bc.onReadStream(client.bc, 1)
    check(near(client.bc.config.pfYield, 0.8) and client.bc.config.genForage is False,
          "SET-020 the joining player gets both values")
    check(client.bc.canHarvest.FORAGE is False, "SET-020 and the game applies them")


@test
def change_is_sent():
    g = Game().start()
    before = len(g.g.SENT)
    click(g, "pfYield", 2)
    sent = list(g.g.SENT.values())[before:]
    check(len(sent) == 1 and sent[0].event.setting.name == "pfYield",
          "SET-021 a change is sent as a settings event for pfYield")
    g.env.SettingsEvent.writeStream(sent[0].event, 5)
    written = list(g.streams.items[5])
    check(written == [("String", "pfYield"), ("Int32", 2)], f"SET-021 it names the setting and its choice: {written}")
    other = Game().start()
    other.streams.items[5] = written
    connection = other.lua.table(getIsServer=other.run("return function() return true end"))
    other.env.SettingsEvent.readStream(other.run("return setmetatable({}, {__index = SettingsEvent})"), 5, connection)
    check(near(other.bc.config.pfYield, 0.75), "SET-021 the other side applies it")

    click(g, "genForage", 1)
    sent = list(g.g.SENT.values())[-1]
    check(sent.event.setting.name == "genForage", "SET-021 a change of Forage harvest is sent too")


@test
def english_texts():
    en = l10n("en")
    check(en["bc_pfYield"] == PF_TITLE and en["bc_pfYield_tooltip"] == PF_TOOLTIP,
          "SET-030 the English title and tooltip of Precision Farming yield")
    check(en["bc_genForage"] == FORAGE_TITLE and en["bc_genForage_tooltip"] == FORAGE_TOOLTIP,
          "SET-031 the English title and tooltip of Forage harvest")


def open_settings_tab(g):
    """InGameMenuSettingsFrame:onFrameOpen() with the mod's appended function (the frame itself is a stand-in)."""
    frame = g.lua.eval("setmetatable({}, {__index = function() return function() end end})")
    g.env.onSettingsFrameOpen(frame)


@test
def pf_yield_disabled_without_precision_farming():
    g = Game().start()
    c = control(g, "pfYield")
    open_settings_tab(g)
    check(c.elements[1].disabled is True and c.elements[2].disabled is True,
          "SET-004 without Precision Farming the control and its title are disabled when the tab opens")
    check(not control(g, "toDeliver").elements[1].disabled, "SET-004 only the Precision Farming yield is disabled")
    g = Game(mods=["FS25_precisionFarming"]).start()
    c = control(g, "pfYield")
    c.elements[1].disabled = True   # as if disabled before: opening the tab sets it again
    open_settings_tab(g)
    check(c.elements[1].disabled is False and c.elements[2].disabled is False,
          "SET-004 with Precision Farming the control and its title are enabled")
