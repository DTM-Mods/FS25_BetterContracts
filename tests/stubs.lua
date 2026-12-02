-- A small stand-in for the Farming Simulator 25 engine, enough to load Better Contracts' real scripts offline.
--
-- This file runs in Lua's global table, which plays the game's global environment. The mod's scripts run in
-- their own environment (Game.env in harness.py; as in the game: a table whose metatable __index is the global environment,
-- so `getmetatable(_G).__index` works in betterContracts.lua).
--
-- Only what the DTM additions touch is modeled (fruit and fill types, harvest missions, selling stations,
-- the mission manager and its vehicle groups, XML files, settings controls, streams, the log). Every other
-- engine global the scripts touch while loading is an "Any": a table that answers every field and call with
-- another Any, so the upstream code around the DTM additions loads without a hand-written stub for each class.
-- PY (filled by harness.py) gives file and XML access.

-- ------------------------------------------------------------------------------------------------------------
-- Any: the catch-all stub
-- ------------------------------------------------------------------------------------------------------------
local anyNames = setmetatable({}, {__mode = "k"})
local AnyMT = {}
function newAny(name)
	local t = setmetatable({}, AnyMT)
	anyNames[t] = name
	return t
end
function isAny(v)
	return type(v) == "table" and getmetatable(v) == AnyMT
end
AnyMT.__index = function(t, k)
	local v = newAny((anyNames[t] or "?") .. "." .. tostring(k))
	rawset(t, k, v)
	return v
end
AnyMT.__call = function(t, ...)
	return newAny((anyNames[t] or "?") .. "()")
end
AnyMT.__tostring = function(t) return "Any<" .. (anyNames[t] or "?") .. ">" end

-- Globals the scripts test with `X = X or {}`: they must start as nil
local NIL_GLOBALS = {Utility = true, TableUtility = true}
UNKNOWN_GLOBALS = {}
setmetatable(_G, {__index = function(t, k)
	if NIL_GLOBALS[k] or type(k) ~= "string" then return nil end
	local v = newAny(k)
	rawset(t, k, v)
	UNKNOWN_GLOBALS[k] = true
	return v
end})

-- ------------------------------------------------------------------------------------------------------------
-- The log, print, and GIANTS' additions to the Lua libraries
-- ------------------------------------------------------------------------------------------------------------
LOG = {}
-- The game's log formats any value with %s (nil, booleans, tables), as mods' log lines rely on: so does this one
local function addLog(level, text, ...)
	if select("#", ...) > 0 then
		local args = {...}
		for i = 1, select("#", ...) do
			if type(args[i]) ~= "number" then args[i] = tostring(args[i]) end
		end
		text = string.format(text, unpack(args, 1, select("#", ...)))
	end
	table.insert(LOG, {level = level, text = tostring(text)})
end
Logging = {}
for _, level in ipairs({"info", "warning", "error", "devInfo", "devWarning", "devError"}) do
	Logging[level] = function(text, ...) addLog(level, text, ...) end
end
function Logging.xmlError(xmlFile, text, ...) addLog("xmlError", text, ...) end
function Logging.xmlWarning(xmlFile, text, ...) addLog("xmlWarning", text, ...) end
function print(...)
	local parts = {}
	for i = 1, select("#", ...) do parts[i] = tostring((select(i, ...))) end
	table.insert(LOG, {level = "print", text = table.concat(parts, " ")})
end
function printf(text, ...) addLog("print", text, ...) end
function printCallstack() end

function string.startsWith(s, prefix) return s:sub(1, #prefix) == prefix end
function string.split(s, sep)
	local out = {}
	for part in (s .. sep):gmatch("(.-)" .. sep:gsub("%p", "%%%0")) do table.insert(out, part) end
	return out
end
function table.hasElement(t, value)
	for _, v in pairs(t) do if v == value then return true end end
	return false
end
function table.size(t)
	local n = 0
	for _ in pairs(t) do n = n + 1 end
	return n
end
function table.ifilter(t, f)
	local out = {}
	for _, v in ipairs(t) do if f(v) then table.insert(out, v) end end
	return out
end
-- the game picks at random; the tests take the first element, so results are repeatable
function table.getRandomElement(t) return t[1] end
function table.copyIndex(t)
	local out = {}
	for i, v in ipairs(t) do out[i] = v end
	return out
end
function table.removeElement(t, value)
	for i, v in ipairs(t) do if v == value then table.remove(t, i) return true end end
	return false
end

MathUtil = {}
function MathUtil.round(value, precision)
	local m = 10 ^ (precision or 0)
	return math.floor(value * m + 0.5) / m
end

-- ------------------------------------------------------------------------------------------------------------
-- Classes and function hooks, with GIANTS' semantics
-- ------------------------------------------------------------------------------------------------------------
function Class(members, baseClass)
	members = members or {}
	if baseClass ~= nil then
		setmetatable(members, {__index = baseClass})
	end
	return {__index = members}
end
FrameElement = {}
function FrameElement.new(target, customMt) return setmetatable({}, customMt or {}) end

Utils = {}
function Utils.appendedFunction(oldFunc, newFunc)
	if oldFunc == nil then return newFunc end
	return function(...) oldFunc(...); newFunc(...) end
end
function Utils.prependedFunction(oldFunc, newFunc)
	if oldFunc == nil then return newFunc end
	return function(...) newFunc(...); return oldFunc(...) end
end
function Utils.overwrittenFunction(oldFunc, newFunc)
	return function(self, ...) return newFunc(self, oldFunc, ...) end
end
function Utils.getNoNil(value, default)
	if value == nil then return default end
	return value
end
-- "$data/..." is a path in the game's folder: the game drops the "$"; other names are relative to baseDir
function Utils.getFilename(filename, baseDir)
	if filename == nil then return nil end
	if filename:sub(1, 1) == "$" then return filename:sub(2) end
	return (baseDir or "") .. filename
end
function Utils.getFilenameFromPath(path) return path:match("([^/\\]+)$") end

-- ------------------------------------------------------------------------------------------------------------
-- Files and XML (in-memory savegame and modSettings; the mod's own files are read from the repository)
-- ------------------------------------------------------------------------------------------------------------
function getUserProfileAppPath() return "/profile/" end
function fileExists(path) return PY.file_exists(path) end
function createFolder(path) end

XMLValueType = {BOOL = "BOOL", INT = "INT", FLOAT = "FLOAT", STRING = "STRING"}
XMLSchema = {}
local XMLSchema_mt = {__index = XMLSchema}
function XMLSchema.new(name) return setmetatable({name = name, types = {}}, XMLSchema_mt) end
function XMLSchema:register(valueType, key) self.types[key] = valueType end

local function convert(valueType, s)
	if valueType == "BOOL" then return s:lower() == "true" end
	if valueType == "INT" or valueType == "FLOAT" then return tonumber(s) end
	return s
end
XMLFile = {}
local XMLFile_mt = {__index = XMLFile}
local function wrap(handle, schema)
	if handle == nil then return nil end
	return setmetatable({handle = handle, schema = schema}, XMLFile_mt)
end
function XMLFile.load(name, path, schema)
	local handle = PY.xml_load(path)
	if handle == nil then addLog("error", "XMLFile.load: cannot load %s", path) end
	return wrap(handle, schema)
end
function XMLFile.loadIfExists(name, path, schema) return wrap(PY.xml_load(path), schema) end
function XMLFile.create(name, path, rootKey, schema) return wrap(PY.xml_create(path, rootKey), schema) end
function XMLFile:getValue(key, default)
	local s = PY.xml_get(self.handle, key)
	if s == nil then return default end
	local valueType = self.schema and self.schema.types[key]
	if valueType == nil then error("XMLFile:getValue: key not registered in the schema: " .. key) end
	return convert(valueType, s)
end
function XMLFile:getString(key, default) local s = PY.xml_get(self.handle, key); if s == nil then return default end return s end
function XMLFile:getFloat(key, default) local s = PY.xml_get(self.handle, key); if s == nil then return default end return tonumber(s) end
function XMLFile:getInt(key, default) local s = PY.xml_get(self.handle, key); if s == nil then return default end return tonumber(s) end
function XMLFile:getBool(key, default) local s = PY.xml_get(self.handle, key); if s == nil then return default end return s:lower() == "true" end
function XMLFile:hasProperty(key) return PY.xml_has(self.handle, key) end
function XMLFile:iterator(key)
	local n, i = PY.xml_count(self.handle, key), 0
	return function()
		i = i + 1
		if i <= n then return i, string.format("%s(%d)", key, i - 1) end
	end
end
function XMLFile:setValue(key, value) PY.xml_set(self.handle, key, tostring(value)) end
function XMLFile:setBool(key, value) PY.xml_set(self.handle, key, tostring(value == true)) end
function XMLFile:setInt(key, value) PY.xml_set(self.handle, key, string.format("%d", value)) end
function XMLFile:setFloat(key, value) PY.xml_set(self.handle, key, string.format("%.6f", value)) end
function XMLFile:setString(key, value) PY.xml_set(self.handle, key, value) end
function XMLFile:save() PY.xml_save(self.handle) end
function XMLFile:delete() PY.xml_delete(self.handle) end

-- ------------------------------------------------------------------------------------------------------------
-- Network streams (typed, shared between games through harness.py) and events
-- ------------------------------------------------------------------------------------------------------------
for _, kind in ipairs({"Bool", "Int32", "Int8", "UInt8", "Float32", "String"}) do
	_G["streamWrite" .. kind] = function(id, value) PY.stream_write(id, kind, value) end
	_G["streamRead" .. kind] = function(id) return PY.stream_read(id, kind) end
end
SENT = {}   -- events a game sent: {to = "clients"|"server", event = ...}
function newServer()
	return {broadcastEvent = function(self, event, ...) table.insert(SENT, {to = "clients", event = event}) end}
end
function newClient()
	local connection = {sendEvent = function(self, event) table.insert(SENT, {to = "server", event = event}) end,
		getIsServer = function() return true end}
	return {getServerConnection = function() return connection end}
end
g_server = newServer()
g_client = newClient()

-- ------------------------------------------------------------------------------------------------------------
-- Texts
-- ------------------------------------------------------------------------------------------------------------
g_i18n = {texts = {}}
function g_i18n:getText(key)
	local text = self.texts[key]
	if text == nil then return "Missing '" .. tostring(key) .. "' in l10n" end
	return text
end
function g_i18n:setText(key, value) self.texts[key] = value end
function g_i18n:hasText(key) return self.texts[key] ~= nil end
function g_i18n:formatVolume(liters) return string.format("%.0f l", liters) end
function g_i18n:formatMoney(money) return string.format("$%.0f", money) end
function g_i18n:formatNumber(n) return tostring(n) end
function g_i18n:formatMinutes(m) return string.format("%.0f min", m) end

-- ------------------------------------------------------------------------------------------------------------
-- Fruit types, fill types
-- ------------------------------------------------------------------------------------------------------------
FruitType = {}
FillType = {}
g_fillTypeManager = {fillTypes = {}, nameToIndex = {}}
function g_fillTypeManager:getFillTypeIndexByName(name) return self.nameToIndex[name] end
function g_fillTypeManager:getFillTypeNameByIndex(index)
	local ft = self.fillTypes[index]
	return ft and ft.name
end
function g_fillTypeManager:addFillType(name)
	if self.nameToIndex[name] then return self.nameToIndex[name] end
	local index = #self.fillTypes + 1
	self.fillTypes[index] = {name = name, index = index, title = name:lower()}
	self.nameToIndex[name] = index
	FillType[name] = index
	return index
end

g_fruitTypeManager = {fruitTypes = {}}
function g_fruitTypeManager:getFruitTypeByIndex(index)
	if index == nil then return nil end
	return self.fruitTypes[index]
end
function g_fruitTypeManager:getFruitTypes() return self.fruitTypes end
function g_fruitTypeManager:getFruitTypeByName(name)
	for _, ft in ipairs(self.fruitTypes) do if ft.name == name then return ft end end
end

-- Sets up the map's fruit types. fruits: list of {name, windrow = fill type name or nil}.
-- api: how the game exposes a fruit's windrow fill type:
--   "method" (getWindrowFillTypeIndexByFruitTypeIndex), "map" (fruitTypeIndexToWindrowFillTypeIndex) or
--   "name" (only fruitType.windrowName). With "method" and "map" the fruit types carry no windrowName.
function setupCrops(fruits, api)
	api = api or "method"
	local ftm = g_fruitTypeManager
	ftm.fruitTypes = {}
	ftm.getWindrowFillTypeIndexByFruitTypeIndex = nil
	ftm.fruitTypeIndexToWindrowFillTypeIndex = nil
	local windrows = {}
	for i, f in ipairs(fruits) do
		local fillIndex = g_fillTypeManager:addFillType(f.name)
		local ft = {name = f.name, index = i, fillType = g_fillTypeManager.fillTypes[fillIndex]}
		if f.windrow ~= nil then
			if api == "name" then
				ft.windrowName = f.windrow
				if not f.noWindrowFillType then g_fillTypeManager:addFillType(f.windrow) end
			else
				windrows[i] = g_fillTypeManager:addFillType(f.windrow)
			end
		end
		ftm.fruitTypes[i] = ft
		FruitType[f.name] = i
	end
	if api == "method" then
		function ftm:getWindrowFillTypeIndexByFruitTypeIndex(index) return windrows[index] end
	elseif api == "map" then
		ftm.fruitTypeIndexToWindrowFillTypeIndex = windrows
	end
end

-- ------------------------------------------------------------------------------------------------------------
-- Missions
-- ------------------------------------------------------------------------------------------------------------
MissionStatus = {CREATED = 0, PREPARING = 1, RUNNING = 2, FINISHED = 3}

AbstractMission = {}
AbstractFieldMission = setmetatable({}, {__index = AbstractMission})
function AbstractFieldMission.setField() end   -- field mission types have it
HarvestMission = setmetatable({NAME = "harvestMission", SUCCESS_FACTOR = 0.93}, {__index = AbstractFieldMission})
-- the base game's harvest vehicle variant per fruit name (GRAIN for every fruit not listed)
BASE_VARIANTS = {MAIZE = "MAIZE", POTATO = "POTATO", SUGARBEET = "SUGARBEET", SUGARCANE = "SUGARCANE",
	COTTON = "COTTON", PEA = "PEA", SPINACH = "SPINACH", GREENBEAN = "GREENBEAN", ONION = "ONION",
	CARROT = "VEGETABLES", PARSNIP = "VEGETABLES", BEETROOT = "VEGETABLES"}
function HarvestMission.getVehicleVariant(self)
	local ft = g_fruitTypeManager:getFruitTypeByIndex(self.fruitTypeIndex)
	if ft == nil then return nil end
	local variant = BASE_VARIANTS[ft.name]
	if variant == false then return nil end   -- a test's fruit the game has no harvest vehicles for
	return variant or "GRAIN"
end
function HarvestMission.getDetails(self) return {{title = "base", value = "base"}} end
function HarvestMission.onSavegameLoaded(self) end
function HarvestMission.getCompletion(self) return 0 end
BaleMission = {FILL_SUCCESS_FACTOR = 0.9}

SellingStation = {}
SELLING = {}   -- every call of the game's own addFillLevelFromTool
function SellingStation.addFillLevelFromTool(self, farmId, delta, fillTypeIndex, toolType, extra)
	table.insert(SELLING, {station = self, farmId = farmId, delta = delta, fillTypeIndex = fillTypeIndex,
		toolType = toolType, extra = extra})
	return delta * 2   -- something the hook must return unchanged
end
function newStation(accepted)
	return setmetatable({acceptedFillTypes = accepted, fillTypePrices = {}}, {__index = SellingStation})
end

MissionManager = {MAX_MISSIONS_PER_GENERATION = 10, MAX_TRIES_PER_GENERATION = 20, MAX_MISSIONS = 25}
g_missionManager = {missions = {}, missionVehicles = {}, missionTypes = {}}
function g_missionManager:getMissionType(name)
	for _, t in ipairs(self.missionTypes) do
		if t.name:lower() == name:lower() then return t end
	end
	return nil
end
function g_missionManager:getMissionTypeById(id) return self.missionTypes[id] end
function g_missionManager:getMissionTypeDataByName(name)
	local t = self:getMissionType(name)
	return t and t.data
end
function g_missionManager:addMissionType(name, classObject, data)
	local t = {name = name, typeId = #self.missionTypes + 1, classObject = classObject, data = data}
	table.insert(self.missionTypes, t)
	return t
end
-- the mission types baseGame.xml has vehicles for (field missions), and one without a field
-- (`continue` in onStartMission's loop over the types is an empty `do end` in the copy the tests load, so
-- field types carry a maxNumInstances too)
for _, name in ipairs({"harvestMission", "plowMission", "sowMission", "weedMission", "herbicideMission",
		"fertilizeMission", "cultivateMission"}) do
	local class = name == "harvestMission" and HarvestMission or setmetatable({}, {__index = AbstractFieldMission})
	g_missionManager:addMissionType(name, class, {maxNumInstances = 10})
end
g_missionManager:addMissionType("deadwoodMission", setmetatable({}, {__index = AbstractMission}), {maxNumInstances = 8})

local Mission = {}
for k, v in pairs({
	getMissionTypeName = function(self) return self.type.name end,
	getVehicleSize = function(self) return self.size end,
	getTitle = function(self) return "Harvest" end,
	getReward = function(self) return self.reward or 0 end,
	getFieldCompletion = function(self) return self.fieldCompletion or 0 end,
	getMaxCutLiters = function(self) return self.maxCutLiters or 0 end,
}) do Mission[k] = v end

-- A harvest mission (or another type with typeName) on fruit `fruit`; fields as given in o.
function newMission(o)
	o = o or {}
	local typeName = o.typeName or "harvestMission"
	local class = g_missionManager:getMissionType(typeName) and g_missionManager:getMissionType(typeName).classObject
		or AbstractFieldMission
	local m = {type = {name = typeName}, info = {}, size = o.size or "small", status = o.status or MissionStatus.CREATED,
		farmId = o.farmId, sellingStation = o.station, expectedLiters = o.expected, depositedLiters = o.deposited,
		vehicleGroupIdentifier = o.group, reward = o.reward, fieldCompletion = o.fieldCompletion,
		fieldPercentageDone = o.fieldPercentageDone}
	if o.fruit ~= nil then
		m.fruitTypeIndex = FruitType[o.fruit]
		m.fillTypeIndex = g_fillTypeManager.nameToIndex[o.fruit]
	end
	if o.keep ~= nil then m.info.keep = o.keep end
	return setmetatable(m, {__index = function(t, k)
		if Mission[k] ~= nil then return Mission[k] end
		return class[k]
	end})
end

-- A vehicle group as MissionManager keeps it
function newGroup(variant, identifier, vehicles)
	return {variant = variant, identifier = identifier, rewardScale = 1, vehicles = vehicles or {{filename = variant}}}
end

-- ------------------------------------------------------------------------------------------------------------
-- The rest of the game the DTM additions touch
-- ------------------------------------------------------------------------------------------------------------
g_modIsLoaded = {}
g_modNameToDirectory = {}
g_storeManager = {xmlFilenameToItem = {}, missing = {}}
function g_storeManager:getItemByXMLFilename(filename)
	if self.missing[filename] then return nil end
	return {name = filename, brandIndex = 1}
end
g_vehicleConfigurationManager = {}
function g_vehicleConfigurationManager:getConfigurationDescByName(name) return {name = name} end
g_fieldManager = {fields = {}}
function g_fieldManager:getFieldForMission() return self.missionField end
function newField(fruit)
	return {getFieldState = function() return {fruitTypeIndex = FruitType[fruit]} end,
		getName = function() return "7" end}
end

FSBaseMission = {INGAME_NOTIFICATION_CRITICAL = "CRITICAL"}
NOTIFICATIONS = {}
g_currentMission = {
	missionInfo = {savegameDirectory = "/savegame1", savegameIndex = 1, map = {id = "MapUS", isModMap = false}},
	missionDynamicInfo = {isMultiplayer = false},
	isServer = true, isClient = true,
}
function g_currentMission:getIsServer() return self.isServer end
function g_currentMission:getIsClient() return self.isClient end
function g_currentMission:addIngameNotification(kind, text) table.insert(NOTIFICATIONS, {kind = kind, text = text}) end

-- ------------------------------------------------------------------------------------------------------------
-- GUI elements for the settings page: a box holds an option (with its tooltip) and a title
-- ------------------------------------------------------------------------------------------------------------
GuiElement = {}
local GuiElement_mt = {__index = GuiElement}
function GuiElement.new(children)
	local e = setmetatable({elements = {}, state = 1, texts = {}, callbacks = {}}, GuiElement_mt)
	for i, child in ipairs(children or {}) do e.elements[i] = child; child.parent = e end
	return e
end
function GuiElement:clone(parent)
	local children = {}
	for i, child in ipairs(self.elements) do children[i] = child:clone() end
	local e = GuiElement.new(children)
	if parent ~= nil then table.insert(parent.elements, e); e.parent = parent end
	return e
end
function GuiElement:setText(text) self.text = text end
function GuiElement:setTexts(texts) self.texts = texts end
function GuiElement:setState(state) self.state = state end
function GuiElement:getState() return self.state end
function GuiElement:setCallback(name, callback) self.callbacks[name] = callback end
function GuiElement:setDisabled(disabled) self.disabled = disabled end
function GuiElement:setVisible(visible) self.visible = visible end
function GuiElement:setSize(x, y) self.width = x end
function GuiElement:invalidateLayout() end
function GuiElement:delete() end

-- the Better Contracts settings page with its prefabs
function newSettingsPage()
	local function box() return GuiElement.new({GuiElement.new({GuiElement.new()}), GuiElement.new()}) end
	return {settingsLayout = GuiElement.new(), subTitlePrefab = GuiElement.new(), binaryPrefab = box(),
		multiPrefab = box(), doublePrefab = GuiElement.new({box(), box(), GuiElement.new()})}
end

-- ------------------------------------------------------------------------------------------------------------
-- Loading: the map's own vehicle groups (the game's MissionManager:loadVehicleGroups, which the mod overwrites)
-- and the GUI files (g_gui fills a frame's elements from its XML; the settings frame gets the stand-in page)
-- ------------------------------------------------------------------------------------------------------------
MAP_GROUPS_LOADED = 0
function MissionManager.loadVehicleGroups(self, xmlFilename, baseDir)
	MAP_GROUPS_LOADED = MAP_GROUPS_LOADED + 1
	return true
end
g_aspectScaleX, g_aspectScaleY = 1, 1
g_gui = newAny("g_gui")
function g_gui:loadGui(fname, name, target)
	if name == "BCSettingsFrame" then
		for k, v in pairs(newSettingsPage()) do target[k] = v end
		target.bcPage = newAny("bcPage")
		target.bcTab = newAny("bcTab")
		target.bcNoPermissionText = GuiElement.new()
	end
	return target
end
