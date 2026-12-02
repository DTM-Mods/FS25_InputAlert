"""A small stand-in for Farming Simulator 25, enough to run Input Alert's real script offline.

scripts/InputAlertMenu.lua is loaded unchanged into Lua 5.1 (the lupa package) on top of stubs for the engine
globals it touches: rectangle drawing, print and the warning log, Utils.appendedFunction / prependedFunction, the
fill type manager and the GUI elements of the Production Chains menu. Every drawn rectangle is recorded (position,
size, color), so tests check what the player would see.

Screen coordinates run 0..1 with y upwards, like the game's GUI. The game's Production Chains menu is not public,
so the mod finds its rows by their text and position; `newFrame` rebuilds the menu as the mod expects it: the
PRODUCTS list on the left, and on the right the INCOMING MATERIALS list (top), the "RECIPE: <name>" heading
(middle) and the recipe rows under it.

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
`python tests/run_all.py --script <copy.lua>` runs the tests against another copy of the script.
"""
import locale
import pathlib
import sys

# Lua's "%a" asks the C library which bytes are letters. Python on Windows switches to the user's code page
# (cp1252: the first byte of "×" counts as a letter there); a C program, and Python on CI's Linux, use the C locale,
# where only A to Z are letters. Pin it, so the tests see the same letters everywhere (the "400× Flour" recipe row).
locale.setlocale(locale.LC_CTYPE, "C")

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT_REL = "scripts/InputAlertMenu.lua"
SCRIPT = ROOT / SCRIPT_REL
if "--script" in sys.argv:
    SCRIPT = pathlib.Path(sys.argv[sys.argv.index("--script") + 1])

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def near(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


GAME = r"""
rects, logs, warnings = {}, {}, {}
function drawFilledRect(x, y, w, h, r, g, b, a) rects[#rects + 1] = {x = x, y = y, w = w, h = h, r = r, g = g, b = b, a = a} end
function print(text) logs[#logs + 1] = tostring(text) end
g_screenAspectRatio = 16 / 9
Logging = {warning = function(text) warnings[#warnings + 1] = tostring(text) end}
Utils = {
    appendedFunction = function(old, new) return function(...) if old ~= nil then old(...) end return new(...) end end,
    prependedFunction = function(old, new) return function(...) new(...) if old ~= nil then return old(...) end end end,
}
-- 5 has an empty title, 6 none at all; 7 (and up) is unknown to the game
FILL_TYPES = {[1] = {title = "Flour"}, [2] = {title = "Sugar"}, [3] = {title = "Manure"}, [4] = {title = "Sugar Beet Cut"},
              [5] = {title = ""}, [6] = {}}
g_fillTypeManager = {getFillTypeByIndex = function(self, index) return FILL_TYPES[index] end}

-- a GUI element; `text` nil makes it an icon or a container
function element(parent, text, x, y, w, h)
    local e = {text = text, textSize = text ~= nil and 0.015 or nil, absPosition = {x, y}, absSize = {w, h},
               elements = {}, parent = parent, visible = true}
    function e:getIsVisible() return self.visible end
    if parent ~= nil then parent.elements[#parent.elements + 1] = e end
    return e
end

-- a row: an icon, then the text, and (for storage rows) "level / capacity"
function row(parent, text, x, y, amountText)
    local r = element(parent, nil, x, y, 0.30, 0.02)
    r.icon = element(r, nil, x + 0.005, y, 0.012, 0.02)
    r.label = element(r, text, x + 0.03, y, 0.10, 0.02)
    if amountText ~= nil then r.amount = element(r, amountText, x + 0.20, y, 0.08, 0.02) end
    return r
end

-- fill levels and capacities per fill type index; every function the mod looks up on it is recorded in `used`
storageUsed = {}
function storage(levels, capacities)
    local real = {getFillLevel = function(self, index) return levels[index] end,
                  getCapacity = function(self, index) return (capacities or {})[index] end,
                  setFillLevel = function(self, index, level) levels[index] = level end}
    return setmetatable({}, {__index = function(t, key) storageUsed[key] = true return real[key] end})
end

-- the Production Chains frame: PRODUCTS list on the left, on the right INCOMING MATERIALS (top), the
-- "RECIPE: <name>" heading (middle) and the recipe rows under it
function newFrame(production, point)
    local f = element(nil, nil, 0, 0, 1, 1)
    f.productsList = element(f, nil, 0.05, 0.10, 0.30, 0.80)
    f.right = element(f, nil, 0.40, 0.10, 0.55, 0.80)
    f.heading = element(f.right, "RECIPE: " .. string.upper(production.name or ""), 0.42, 0.50, 0.30, 0.02)
    function f:getSelectedProduction() return self.production, self.point end
    f.production, f.point = production, point
    return f
end

function reset() rects, logs, warnings = {}, {}, {} end
function countRects(test) local n = 0 for _, r in ipairs(rects) do if test(r) then n = n + 1 end end return n end
local function near(a, b) return math.abs(a - b) < 0.001 end
function isFrame(r) return near(r.r, 0.43) and near(r.g, 0.43) and near(r.b, 0.43) end
function boxes() return countRects(isFrame) end
COLORS = {green = {0.55, 0.75, 0.12}, yellow = {0.92, 0.70, 0.16}, red = {0.88, 0.20, 0.20}}
function marks(color)
    local c = COLORS[color]
    return countRects(function(r) return near(r.r, c[1]) and near(r.g, c[2]) and near(r.b, c[3]) end)
end
function isHighlight(r) return near(r.a, 0.35) end
function highlights() return countRects(isHighlight) end
function leftmostBoxX()
    local x = nil
    for _, r in ipairs(rects) do if isFrame(r) and (x == nil or r.x < x) then x = r.x end end
    return x
end
-- the box frame drawn around the given y (the row's center), or nil
function boxAt(y)
    for _, r in ipairs(rects) do if isFrame(r) and r.y <= y and r.y + r.h >= y then return r end end
    return nil
end
-- the color name of the marks inside a box frame
function markIn(box)
    for name, c in pairs(COLORS) do
        for _, r in ipairs(rects) do
            if near(r.r, c[1]) and near(r.g, c[2]) and near(r.b, c[3]) and r.x >= box.x - 0.01 and r.x <= box.x + box.w
                and r.y >= box.y - 0.01 and r.y <= box.y + box.h then return name end
        end
    end
    return nil
end
"""

# bread needs 10 flour and 5 sugar per cycle
BREAD = r"""
bread = {name = "Bread", inputs = {{type = 1, amount = 10}, {type = 2, amount = 5}}}
function breadFrame(levels, capacities)
    point = {storage = storage(levels, capacities), activeProductions = {bread}}
    frame = newFrame(bread, point)
    flourRow = row(frame.right, "10x FLOUR", 0.42, 0.45)
    sugarRow = row(frame.right, "5x SUGAR", 0.42, 0.42)
    return frame
end
"""

# the INCOMING MATERIALS list above the heading: FLOUR and SUGAR with "level / 1,000 l"
INCOMING = BREAD + r"""
function incomingFrame(levels)
    local f = breadFrame(levels, {[1] = 1000, [2] = 1000, [3] = 1000})
    flourIn = row(f.right, "FLOUR", 0.42, 0.70, "x / 1,000 l")
    sugarIn = row(f.right, "SUGAR", 0.42, 0.67, "x / 1,000 l")
    flourIn.amount.text, sugarIn.amount.text = (levels[1] or 0) .. " / 1,000 l", (levels[2] or 0) .. " / 1,000 l"
    return f
end
"""


def script_text():
    return SCRIPT.read_text(encoding="utf-8")


def new_game(with_menu=True, setup=""):
    """A fresh Lua 5.1 state with the game stubs and the mod's script loaded."""
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(GAME)
    if with_menu:
        # the game's own draw and onFrameOpen record that they ran, and what the mod had done by then
        lua.execute("drawn = 0; opened = 0\n"
                    "InGameMenuProductionFrame = {"
                    " draw = function(self) drawn = drawn + 1; drawnFrame = self; rectsAtGameDraw = #rects end,"
                    " onFrameOpen = function(self) opened = opened + 1; loggedAtOpen = InputAlert.loggedNoRows end}")
    if setup:
        lua.execute(setup)
    lua.execute(script_text())
    return lua
