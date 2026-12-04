"""Precision Farming yield (docs/specs/pfyield.md, PFY-)."""
from harness import Game, check, near, test

PF = "FS25_precisionFarming"
SAVE_08 = '<BetterContracts pfYield="0.8"><generation/></BetterContracts>'


def expected(g, m):
    return g.bc.getExpectedLiters(g.bc, m)


@test
def expected_amount_with_precision_farming():
    g = Game(mods=[PF]).start(savegame=SAVE_08)
    m = g.mission(fruit="WHEAT", expected=10000)
    check(near(expected(g, m), 8000), f"PFY-001 with Precision Farming a harvest expects 80 %: {expected(g, m)}")
    g.bc.config.pfYield = 0.7
    check(near(expected(g, m), 7000), "PFY-001 the setting's current value is used")
    g.bc.config.pfYield = None
    check(near(expected(g, m), 10000), "PFY-001 an unset yield counts as 100 %")


@test
def expected_amount_unchanged():
    g = Game().start(savegame=SAVE_08)
    m = g.mission(fruit="WHEAT", expected=10000)
    check(near(expected(g, m), 10000), "PFY-002 without Precision Farming the game's expected liters")
    g = Game(mods=[PF]).start(savegame=SAVE_08)
    for type_name in ("chaffMission", "mowbaleMission", "fruitCollectMission"):
        m = g.mission(fruit="WHEAT", expected=10000, typeName=type_name)
        check(near(expected(g, m), 10000), f"PFY-002 a {type_name} keeps the game's expected liters")
    m = g.mission(fruit="WHEAT")
    check(expected(g, m) == 0, "PFY-002 a contract without expected liters expects 0")


def add_mission(g, m, price=0.5):
    """MissionManager:addMission() for a harvest contract on a field, sold at a station with `price` per liter."""
    station = g.g.newStation(g.lua.table())
    station.fillTypePrices[m.fillTypeIndex] = price
    station.getEffectiveFillTypePrice = g.run("return function(self, ft) return self.fillTypePrices[ft] end")
    m.sellingStation = station
    m.field = g.g.newField("WHEAT")
    # the upstream work time estimate needs the vehicles' specs: a fixed 10 minutes here
    g.run("BetterContracts.estimateMissionWorktime = function() return 600 end")
    g.g.MissionManager.addMission(g.g.g_missionManager, m)
    return m.info


@test
def numbers_when_added():
    g = Game(mods=[PF]).start(savegame=SAVE_08)
    check(near(g.g.HarvestMission.SUCCESS_FACTOR, 0.94), "share to deliver: the default 94 %")
    info = add_mission(g, g.mission(fruit="WHEAT", expected=10000, reward=1000))
    check(info.keep == 480, f"PFY-010 keep = floor(8000 * 0.06) = 480: {info.keep}")
    check(near(info.profit, 240) and near(info.price, 0.5), f"PFY-010 extra profit = keep * price: {info.profit}")
    check(info.deliver == 7520, f"PFY-010 deliver = ceil(8000 - 480): {info.deliver}")
    g = Game().start(savegame=SAVE_08)
    info = add_mission(g, g.mission(fruit="WHEAT", expected=10000, reward=1000))
    check(info.keep == 600 and info.deliver == 9400, "PFY-010 without Precision Farming: 600 kept, 9400 to deliver")
    g = Game(mods=[PF]).start(savegame='<BetterContracts pfYield="0.75" deliver="0.88"><generation/></BetterContracts>')
    info = add_mission(g, g.mission(fruit="WHEAT", expected=20001, reward=1000))
    # 20001 * 0.75 = 15000.75; keep floor(15000.75 * 0.12) = 1800; deliver ceil(15000.75 - 1800) = 13201
    check(info.keep == 1800 and info.deliver == 13201, f"PFY-010 floor and ceil: {info.keep} {info.deliver}")


def details(g, m):
    return [(row.title, row.value) for row in m.getDetails(m).values()]


@test
def contract_details():
    g = Game(mods=[PF]).start(savegame=SAVE_08)
    m = g.mission(fruit="WHEAT", expected=10000, reward=1000)
    add_mission(g, m)
    rows = details(g, m)
    check(("Must deliver:", "7500 l") in rows, f"PFY-011 a new contract: deliver 7520 rounded to 7500 l: {rows}")
    check(("Can keep:", "500 l") in rows, f"PFY-011 a new contract: keep 480 rounded to 500 l: {rows}")
    check(("Profit from harvest:", "$240") in rows, f"PFY-011 profit = keep * price: {rows}")
    m.status = g.g.MissionStatus.RUNNING
    m.depositedLiters = 3040
    rows = details(g, m)
    check(("Delivered:", "3000 l") in rows, f"PFY-011 a running contract: delivered rounded to 100 l: {rows}")
    check(("To go:", "4500 l") in rows, f"PFY-011 to go = 8000 - 480 - 3000 = 4520, rounded to 4500 l: {rows}")
    check(("Profit from harvest:", "$240") in rows, f"PFY-011 profit on a running contract: {rows}")
    m.depositedLiters = 9000
    check(("To go:", "0 l") in details(g, m), "PFY-011 to go never goes below 0")

    g = Game().start(savegame=SAVE_08)
    m = g.mission(fruit="WHEAT", expected=10000, reward=1000)
    add_mission(g, m)
    check(("Must deliver:", "9400 l") in details(g, m), "PFY-011 without Precision Farming: 9400 l to deliver")


@test
def completion():
    g = Game(mods=[PF]).start(savegame=SAVE_08)
    m = g.mission(fruit="WHEAT", expected=10000, deposited=3760, fieldCompletion=0.475)
    c = m.getCompletion(m)
    # field: 0.475 / 0.95 = 0.5; sold: 3760 / 8000 / 0.94 = 0.5
    check(near(c, 0.5), f"PFY-012 0.8 * 0.5 + 0.2 * 0.5 with the Precision Farming amount: {c}")
    m.depositedLiters = 9000
    m.fieldCompletion = 1.9
    check(near(m.getCompletion(m), 1), "PFY-012 field and sale shares are capped at 1, the result too")
    m.depositedLiters = 3760
    m.fieldCompletion = 1.9
    check(near(m.getCompletion(m), 0.9), f"PFY-012 field capped at 1: 0.8 + 0.2 * 0.5: {m.getCompletion(m)}")
    g = Game().start(savegame=SAVE_08)
    m = g.mission(fruit="WHEAT", expected=10000, deposited=3760, fieldCompletion=0.475)
    check(near(m.getCompletion(m), 0.48), f"PFY-012 without Precision Farming: 0.4 + 0.2 * 0.4: {m.getCompletion(m)}")


PROGRESS = """
local function el()
    return {startSize = {0.001}, size = {1}, margin = {0},
        setVisible = function(s, v) s.visible = v end, setText = function(s, t) s.text = t end,
        setSize = function(s, x) s.width = x end}
end
for _, name in ipairs({"bcProgressBars", "bcProgressBox", "progressBarBg", "progressBar1", "progressBar2",
        "prog1", "prog2"}) do
    BetterContracts.my[name] = el()
end
"""


@test
def progress_bar():
    for mods, keep, text in (([PF], 480, "  50%"), ([], 600, "  40%")):
        g = Game(mods=mods).start(savegame=SAVE_08)
        g.run(PROGRESS)
        m = g.mission(fruit="WHEAT", expected=10000, deposited=3760, fieldPercentageDone=0.25, keep=keep)
        g.bc.showProgressBars(g.bc, g.lua.table(mission=m), True)
        check(g.bc.my.prog2.text == text,
              f"PFY-013 delivered / (expected - keep) = 3760 / {10000 * (0.8 if mods else 1) - keep:.0f}: "
              f"{g.bc.my.prog2.text!r}")
        check(near(g.bc.my.progressBar2.width, int(text.strip()[:-1]) / 100),
              f"PFY-013 the bar's width follows it: {g.bc.my.progressBar2.width}")


def is_number(x):
    return x == x and x not in (float("inf"), float("-inf"))


@test
def completion_with_nothing_expected():
    for mods in ([PF], []):
        g = Game(mods=mods).start(savegame=SAVE_08)
        m = g.mission(fruit="WHEAT", expected=0, deposited=0, fieldCompletion=0.475)
        c = m.getCompletion(m)
        check(is_number(c) and near(c, 0.6),
              f"PFY-014 0 expected: the delivery share counts as 1, 0.8 * 0.5 + 0.2 = 0.6, never NaN: {c}")
        m.fieldCompletion = 0.95
        c = m.getCompletion(m)
        check(near(c, 1), f"PFY-014 0 expected and the field done: the contract completes: {c}")
        m.depositedLiters = 500
        m.fieldCompletion = 0.475
        c = m.getCompletion(m)
        check(is_number(c) and near(c, 0.6), f"PFY-014 0 expected, something delivered: never infinite: {c}")


@test
def progress_bar_with_nothing_to_deliver():
    for expected_liters, deposited in ((0, 0), (0, 300)):
        g = Game(mods=[PF]).start(savegame=SAVE_08)
        g.run(PROGRESS)
        m = g.mission(fruit="WHEAT", expected=expected_liters, deposited=deposited, fieldPercentageDone=0.25, keep=0)
        g.bc.showProgressBars(g.bc, g.lua.table(mission=m), True)
        check(g.bc.my.prog2.text == "  100%",
              f"PFY-015 nothing to deliver shows 100 %, not inf or nan: {g.bc.my.prog2.text!r}")
        check(near(g.bc.my.progressBar2.width, 1), f"PFY-015 and the bar is full: {g.bc.my.progressBar2.width}")
