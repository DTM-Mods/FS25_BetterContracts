"""A small stand-in for Farming Simulator 25, enough to run Better Contracts' real scripts offline.

The scripts in modDesc's <extraSourceFiles> order are loaded unchanged into Lua 5.1 (the lupa package), in their
own environment, on top of tests/stubs.lua (the engine globals). The mod's own files (missionVehicles/baseGame.xml,
the l10n files) are read from the repository; the savegame and modSettings live in memory.

This is a fork of Mmtrx's Better Contracts: the tests check only what DTM added on top of upstream
(docs/specs). Tests register with `test`, assert with `check`, and start a game with `Game()`.
"""
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = pathlib.Path(__file__).resolve().parent
MOD_DIR = ROOT.as_posix() + "/"
MOD_NAME = "FS25_BetterContracts"

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped files are never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def near(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


def mod_desc():
    return ET.parse(ROOT / "modDesc.xml").getroot()


def scripts():
    """The mod's Lua files in modDesc order."""
    return [e.get("filename") for e in mod_desc().find("extraSourceFiles")]


def l10n(lang="en"):
    """name -> text of one l10n file."""
    root = ET.parse(ROOT / "l10n" / f"l10n_{lang}.xml").getroot()
    return {t.get("name"): t.get("text") for t in root.iter("text")}


# ---------------------------------------------------------------------------------------------------------------
# XML in GIANTS' key syntax ("a.b(1).c#attr"), files in memory except the mod's own
# ---------------------------------------------------------------------------------------------------------------

class Files:
    def __init__(self):
        self.vfs = {}          # path -> text (savegame, modSettings)
        self.handles = {}      # handle -> [path, root element]
        self.next_handle = 1

    def exists(self, path):
        if path in self.vfs:
            return True
        return path.startswith(MOD_DIR) and pathlib.Path(path).is_file()

    def read(self, path):
        if path in self.vfs:
            return self.vfs[path]
        return pathlib.Path(path).read_text(encoding="utf-8-sig")

    def _handle(self, path, root):
        h = self.next_handle
        self.next_handle += 1
        self.handles[h] = [path, root]
        return h

    def load(self, path):
        if not self.exists(path):
            return None
        return self._handle(path, ET.fromstring(self.read(path).encode("utf-8")))

    def create(self, path, root_name):
        return self._handle(path, ET.Element(root_name))

    def _node(self, handle, key, create=False):
        root = self.handles[int(handle)][1]
        path, _, attr = key.partition("#")
        parts = path.split(".")
        if parts[0] != root.tag:
            return None, attr
        node = root
        for part in parts[1:]:
            m = re.fullmatch(r"(\w+)(?:\((\d+)\))?", part)
            name, idx = m.group(1), int(m.group(2) or 0)
            children = [c for c in node if c.tag == name]
            while create and len(children) <= idx:
                children.append(ET.SubElement(node, name))
            if idx >= len(children):
                return None, attr
            node = children[idx]
        return node, attr

    def get(self, handle, key):
        node, attr = self._node(handle, key)
        if node is None:
            return None
        return node.get(attr) if attr else node.text

    def has(self, handle, key):
        node, attr = self._node(handle, key)
        return node is not None and (not attr or node.get(attr) is not None)

    def count(self, handle, key):
        path, _, name = key.rpartition(".")
        node, _ = self._node(handle, path)
        if node is None:
            return 0
        return len([c for c in node if c.tag == name])

    def set(self, handle, key, value):
        node, attr = self._node(handle, key, create=True)
        node.set(attr, value)

    def save(self, handle):
        path, root = self.handles[int(handle)]
        self.vfs[path] = ET.tostring(root, encoding="unicode")

    def delete(self, handle):
        self.handles.pop(int(handle), None)


class Streams:
    """Typed network streams: a reader that reads another type than was written fails."""

    def __init__(self):
        self.items = {}

    def write(self, sid, kind, value):
        self.items.setdefault(sid, []).append((kind, value))

    def read(self, sid, kind):
        items = self.items.get(sid) or []
        if not items:
            raise AssertionError(f"stream {sid}: read {kind} past the end")
        item = items.pop(0)
        if item[0] != kind:
            raise AssertionError(f"stream {sid}: read {kind} but {item} was written")
        return item[1]


# ---------------------------------------------------------------------------------------------------------------
# The game
# ---------------------------------------------------------------------------------------------------------------

LOADER = """
return function(code, name, env)
    local f, err = loadstring(code, name)
    if f == nil then error(err, 0) end
    setfenv(f, env)
    return f()
end
"""


class Game:
    """A fresh Lua state with the stubs and the mod's scripts loaded (nothing initialized yet).

    mods: names in g_modIsLoaded (FS25_precisionFarming, FS25_Contracts_Plus, ...).
    """

    def __init__(self, mods=(), skip=()):
        self.lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
        self.files = Files()
        self.streams = Streams()
        g = self.lua.globals()
        py = self.lua.table()
        py.file_exists = lambda p: self.files.exists(p)
        py.xml_load = lambda p: self.files.load(p)
        py.xml_create = lambda p, r: self.files.create(p, r)
        py.xml_get = lambda h, k: self.files.get(h, k)
        py.xml_has = lambda h, k: self.files.has(h, k)
        py.xml_count = lambda h, k: self.files.count(h, k)
        py.xml_set = lambda h, k, v: self.files.set(h, k, v)
        py.xml_save = lambda h: self.files.save(h)
        py.xml_delete = lambda h: self.files.delete(h)
        py.stream_write = lambda s, kind, v: self.streams.write(s, kind, v)
        py.stream_read = lambda s, kind: self.streams.read(s, kind)
        g.PY = py
        self.load_chunk = self.lua.execute(LOADER)
        self._eq = self.lua.eval("function(a, b) return a == b end")
        self.load_chunk((HERE / "stubs.lua").read_text(encoding="utf-8"), "@stubs.lua", g)
        g.MOD_DIR = MOD_DIR
        g.g_currentModDirectory = MOD_DIR
        g.g_currentModName = MOD_NAME
        for text_name, text in l10n("en").items():
            g.g_i18n.texts[text_name] = text
        for mod in mods:
            g.g_modIsLoaded[mod] = True
        # the mod's scripts run in their own environment, as in the game
        self.env = self.lua.eval("setmetatable({}, {__index = _G})")
        self.env._G = self.env
        self.env.source = lambda path: self._source(path)
        for name in scripts():
            if name not in skip:
                self._source(MOD_DIR + name)
        self.bc = self.env.BetterContracts

    def _source(self, path):
        code = CONTINUE_RE.sub("do end", pathlib.Path(path).read_text(encoding="utf-8-sig"))
        self.load_chunk(code, "@" + pathlib.Path(path).relative_to(ROOT).as_posix(), self.env)

    # --- helpers -------------------------------------------------------------------------------------------
    @property
    def g(self):
        return self.lua.globals()

    def run(self, code):
        """Runs Lua code in the mod's environment and returns its results."""
        return self.load_chunk(code, "=test", self.env)

    def start(self, savegame=None, crops=None, api="method", groups=True):
        """initialize(), onPostLoadMap() and onStartMission() as the game calls them on a server.

        savegame: text of the savegame's FS25_BetterContracts.xml, or None.
        crops: list of (fruit name, windrow fill type name or None); default: the test map's crops.
        groups: True loads missionVehicles/baseGame.xml through the mod's loadVehicleGroups hook.
        """
        if savegame is not None:
            self.files.vfs[f"/savegame1/{MOD_NAME}.xml"] = savegame
        self.setup_crops(crops if crops is not None else DEFAULT_CROPS, api)
        self.bc.initialize(self.bc)
        if groups:
            self.load_groups()
        self.bc.onPostLoadMap(self.bc, None, None)
        self.bc.onStartMission(self.bc)
        return self

    def setup_crops(self, crops, api="method"):
        t = self.lua.table()
        for i, (name, windrow) in enumerate(crops, 1):
            entry = self.lua.table(name=name)
            if windrow is not None:
                if isinstance(windrow, tuple):  # (windrow name, no fill type of that name)
                    entry.windrow, entry.noWindrowFillType = windrow[0], True
                else:
                    entry.windrow = windrow
            t[i] = entry
        self.g.setupCrops(t, api)

    def load_groups(self):
        """MissionManager:loadVehicleGroups() for the map's file, through the mod's hook."""
        return self.g.MissionManager.loadVehicleGroups(self.g.g_missionManager, "map/missionVehicles.xml", "/game/")

    def log(self, level=None):
        out = []
        for e in self.g.LOG.values():
            if level is None or e.level == level:
                out.append(e.text)
        return out

    def groups(self, variant, size=None):
        """The loaded harvestMission vehicle groups of a variant: [(size, group)]."""
        out = []
        typeVecs = self.g.g_missionManager.missionVehicles.harvestMission
        if typeVecs is None:
            return out
        for s in ("small", "medium", "large"):
            if size is not None and s != size:
                continue
            for grp in (typeVecs[s] or self.lua.table()).values():
                if grp.variant == variant:
                    out.append((s, grp))
        return out

    def same(self, a, b):
        """Lua's ==, for tables (lupa's wrappers of one table don't compare equal in Python)."""
        return self._eq(a, b)

    def mission(self, **o):
        return self.g.newMission(self.lua.table(**o))


# the test map: base game crops, plus map crops (clover, alfalfa on mod maps; hemp has a windrow but is combined)
DEFAULT_CROPS = [
    ("WHEAT", "STRAW"), ("BARLEY", "STRAW"), ("MAIZE", None), ("POTATO", None), ("GRASS", "GRASS_WINDROW"),
    ("MEADOW", "GRASS_WINDROW"), ("CLOVER", "CLOVER_WINDROW"), ("ALFALFA", "ALFALFA_WINDROW"),
    ("HEMP", "HEMP_WINDROW"), ("PEA", None),
]
