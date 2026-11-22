"""Offline tests for Input Alert: the real scripts/InputAlertMenu.lua in Lua 5.1 (the lupa package), with a small
stand-in for the game. No game needed.

    pip install lupa
    python tests/test_offline.py            exit code 0 = all passed
    python tests/test_offline.py --script other.lua     test another copy of the script

The game's Production Chains menu is not public, so the mod finds its rows by their text and position. A game patch
that renames or moves things breaks that without any error. These tests rebuild the menu as the mod expects it
(a "RECIPE: <name>" heading, the recipe rows under it, the INCOMING MATERIALS list above it, the PRODUCTS list on the
left) and check what the mod draws: which rows get a status box, in which colour, and which rows are highlighted.
"""
import pathlib
import sys

import lupa.lua51 as lua51

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "InputAlertMenu.lua"
if "--script" in sys.argv:
    SCRIPT = pathlib.Path(sys.argv[sys.argv.index("--script") + 1])

# The game, as far as the script uses it. Screen coordinates run 0..1, y upwards (like the game's GUI).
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
FILL_TYPES = {[1] = {title = "Flour"}, [2] = {title = "Sugar"}, [3] = {title = "Manure"}, [4] = {title = "Sugar Beet Cut"}}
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

-- fill levels and capacities per fill type index
function storage(levels, capacities)
    return {getFillLevel = function(self, index) return levels[index] or 0 end,
            getCapacity = function(self, index) return (capacities or {})[index] or 0 end}
end

-- the Production Chains frame: PRODUCTS list on the left, on the right INCOMING MATERIALS (top), the
-- "RECIPE: <name>" heading (middle) and the recipe rows under it
function newFrame(production, point)
    local f = element(nil, nil, 0, 0, 1, 1)
    f.productsList = element(f, nil, 0.05, 0.10, 0.30, 0.80)
    f.right = element(f, nil, 0.40, 0.10, 0.55, 0.80)
    f.heading = element(f.right, "RECIPE: " .. string.upper(production.name), 0.42, 0.50, 0.30, 0.02)
    function f:getSelectedProduction() return self.production, self.point end
    f.production, f.point = production, point
    return f
end

function reset() rects, logs, warnings = {}, {}, {} end
function countRects(test) local n = 0 for _, r in ipairs(rects) do if test(r) then n = n + 1 end end return n end
local function near(a, b) return math.abs(a - b) < 0.001 end
function boxes() return countRects(function(r) return near(r.r, 0.43) and near(r.g, 0.43) end) end
function marks(colour)
    local c = ({green = {0.55, 0.75, 0.12}, yellow = {0.92, 0.70, 0.16}, red = {0.88, 0.20, 0.20}})[colour]
    return countRects(function(r) return near(r.r, c[1]) and near(r.g, c[2]) and near(r.b, c[3]) end)
end
function highlights() return countRects(function(r) return near(r.a, 0.35) end) end
function leftmostBoxX()
    local x = nil
    for _, r in ipairs(rects) do if near(r.r, 0.43) and (x == nil or r.x < x) then x = r.x end end
    return x
end
"""


def new_game(with_menu=True):
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(GAME)
    if with_menu:
        lua.execute("drawn = 0; opened = 0\n"
                    "InGameMenuProductionFrame = {draw = function() drawn = drawn + 1 end,"
                    " onFrameOpen = function() opened = opened + 1 end}")
    lua.execute(SCRIPT.read_text(encoding="utf-8"))
    return lua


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

tests = []


def test(fn):
    tests.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


# ---------------------------------------------------------------------------------------------------------------
# loading and hooks
# ---------------------------------------------------------------------------------------------------------------

@test
def loads_and_hooks_the_menu():
    lua = new_game()
    check(lua.eval("#logs") == 1 and "hooked" in lua.eval("logs[1]"), "expected the 'hooked' log line")
    check(lua.eval("#warnings") == 0, "no warning expected")
    lua.execute(BREAD + "f = breadFrame({[1] = 0, [2] = 0}); InGameMenuProductionFrame.draw(f)")
    check(lua.eval("drawn") == 1, "the game's own draw must still run")
    check(lua.eval("boxes()") == 2, "the appended draw must draw the two boxes")


@test
def without_the_menu_class_it_warns_and_does_not_fail():
    lua = new_game(with_menu=False)
    check(lua.eval("#warnings") == 1, "expected one warning when InGameMenuProductionFrame is missing")
    check(lua.eval("InputAlert ~= nil"), "InputAlert must still exist")


@test
def opening_the_menu_lets_it_log_again():
    lua = new_game()
    lua.execute("InputAlert.loggedNoRows = true; InGameMenuProductionFrame.onFrameOpen()")
    check(lua.eval("InputAlert.loggedNoRows") is False, "onFrameOpen must reset loggedNoRows")
    check(lua.eval("opened") == 1, "the game's own onFrameOpen must still run")


# ---------------------------------------------------------------------------------------------------------------
# how many cycles the stock lasts
# ---------------------------------------------------------------------------------------------------------------

@test
def state_thresholds():
    lua = new_game()
    state = lua.eval("function(level, amount) return InputAlert.getInputState("
                     "{storage = storage({[1] = level})}, {type = 1, amount = amount}) end")
    GOOD, OK, LOW = 1, 2, 3
    for level, amount, want in [(0, 10, LOW), (19, 10, LOW), (20, 10, OK), (99, 10, OK), (100, 10, GOOD),
                                (5000, 10, GOOD), (0, 0, GOOD)]:
        check(state(level, amount) == want, f"{level} in storage, {amount} per cycle: got {state(level, amount)}, want {want}")


@test
def state_without_storage_is_low():
    lua = new_game()
    check(lua.eval("InputAlert.getInputState({}, {type = 1, amount = 10})") == 3, "no storage must count as low")


@test
def thresholds_come_from_the_settings():
    lua = new_game()
    lua.execute("InputAlert.LOW_CYCLES = 5; InputAlert.GOOD_CYCLES = 6")
    state = lua.eval("function(level) return InputAlert.getInputState({storage = storage({[1] = level})}, {type = 1, amount = 10}) end")
    check((state(49), state(50), state(60)) == (3, 2, 1), "LOW_CYCLES / GOOD_CYCLES must move the limits")


# ---------------------------------------------------------------------------------------------------------------
# recipe status boxes
# ---------------------------------------------------------------------------------------------------------------

@test
def one_box_per_recipe_input_in_the_right_colour():
    lua = new_game()
    lua.execute(BREAD)
    # flour: 0 of 10 per cycle = red; sugar: 500 of 5 per cycle = green
    lua.execute("reset(); InputAlert.drawRecipe(breadFrame({[1] = 0, [2] = 500}))")
    check(lua.eval("boxes()") == 2, f"2 boxes expected, got {lua.eval('boxes()')}")
    check(lua.eval("marks('red')") > 0 and lua.eval("marks('green')") > 0, "one red X and one green tick expected")
    check(lua.eval("marks('yellow')") == 0, "no yellow expected")
    lua.execute("reset(); InputAlert.drawRecipe(breadFrame({[1] = 50, [2] = 500}))")
    check(lua.eval("marks('yellow')") > 0 and lua.eval("marks('red')") == 0, "5 cycles of flour must be yellow")


@test
def box_sits_left_of_the_rows_icon():
    lua = new_game()
    lua.execute(BREAD + "reset(); InputAlert.drawRecipe(breadFrame({}))")
    check(lua.eval("leftmostBoxX() < flourRow.icon.absPosition[1]"), "the box must be left of the icon")
    check(lua.eval("leftmostBoxX() > flourRow.icon.absPosition[1] - 0.05"), "the box must be next to the icon")


@test
def amount_spellings_match():
    for text in ["10x FLOUR", "10 x Flour", "10X flour", "FLOUR", "  10x Flour  "]:
        lua = new_game()
        lua.execute(BREAD + "f = breadFrame({})")
        lua.globals().flourRow.label.text = text
        lua.execute("reset(); InputAlert.drawRecipe(f)")
        check(lua.eval("boxes()") == 2, f"row text {text!r} must still get its box")


@test
def other_texts_ending_in_the_name_do_not_match():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({})")
    lua.globals().flourRow.label.text = "WHOLEMEAL FLOUR"
    lua.execute("reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 1, "'WHOLEMEAL FLOUR' is not the input 'FLOUR'")


@test
def incoming_list_above_the_heading_gets_no_boxes():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); row(f.right, 'FLOUR', 0.42, 0.70, '0 / 1000'); row(f.right, 'SUGAR', 0.42, 0.67, '0 / 1000')")
    lua.execute("reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 2, "only the two recipe rows under the heading get a box")


@test
def an_output_with_the_same_name_further_right_gets_no_box():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); row(f.right, '1x FLOUR', 0.70, 0.45)")
    lua.execute("reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 2, "one box per input, on its left-most row")
    check(lua.eval("leftmostBoxX() < 0.45"), "the box belongs to the left (input) row")


@test
def hidden_and_clipped_rows_get_no_box():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); flourRow.label.visible = false; reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 1, "a hidden row gets no box")
    # the list scrolls: the sugar row is outside the clipping area
    lua.execute("f = breadFrame({}); f.right.clipping = true; sugarRow.label.absPosition[2] = 0.05;"
                " sugarRow.icon.absPosition[2] = 0.05; reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 1, "a row scrolled out of the clipping area gets no box")


@test
def no_heading_means_no_boxes_and_one_log_line():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); f.heading.text = 'REZEPT'; reset(); InputAlert.drawRecipe(f); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 0, "no heading, no boxes")
    check(lua.eval("#logs") == 1 and "recipe heading" in lua.eval("logs[1]"), "exactly one log line about the heading")


@test
def no_rows_logs_what_it_saw_once():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); flourRow.label.text = 'MEHL'; sugarRow.label.text = 'ZUCKER';"
                " reset(); InputAlert.drawRecipe(f); n = #logs; InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 0, "no matching rows, no boxes")
    check(lua.eval("n") > 1 and lua.eval("#logs") == lua.eval("n"), "the row texts are logged once, not on every frame")
    check(any("MEHL" in lua.eval(f"logs[{i}]") for i in range(1, lua.eval("n") + 1)), "the log must show the texts it found")


@test
def nothing_selected_draws_nothing():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); f.production = nil; reset(); InputAlert.draw(f)")
    check(lua.eval("#rects") == 0, "no selected production: nothing to draw")
    lua.execute("f = breadFrame({}); f.getSelectedProduction = nil; f.point = nil; reset(); InputAlert.draw(f)")
    check(lua.eval("#rects") == 0, "a frame without getSelectedProduction must not fail")


# ---------------------------------------------------------------------------------------------------------------
# INCOMING MATERIALS highlight
# ---------------------------------------------------------------------------------------------------------------

INCOMING = BREAD + r"""
function incomingFrame(levels)
    local f = breadFrame(levels, {[1] = 1000, [2] = 1000, [3] = 1000})
    flourIn = row(f.right, "FLOUR", 0.42, 0.70, "x / 1,000 l")
    sugarIn = row(f.right, "SUGAR", 0.42, 0.67, "x / 1,000 l")
    flourIn.amount.text, sugarIn.amount.text = (levels[1] or 0) .. " / 1,000 l", (levels[2] or 0) .. " / 1,000 l"
    return f
end
"""


@test
def low_material_is_highlighted_at_ten_percent():
    lua = new_game()
    lua.execute(INCOMING)
    for flour, sugar, want in [(100, 500, 1), (101, 500, 0), (0, 0, 2), (500, 100, 1)]:
        lua.execute(f"f = incomingFrame({{[1] = {flour}, [2] = {sugar}}}); reset(); InputAlert.drawIncoming(f, point, f.heading)")
        check(lua.eval("highlights()") == want, f"flour {flour}/1000, sugar {sugar}/1000: {lua.eval('highlights()')} highlighted, want {want}")


@test
def highlight_covers_the_row():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 500}); reset(); InputAlert.drawIncoming(f, point, f.heading)")
    lua.execute("for _, r in ipairs(rects) do if math.abs(r.a - 0.35) < 0.001 then band = r end end")
    check(lua.eval("math.abs(band.x - flourIn.absPosition[1]) < 0.001 and math.abs(band.w - flourIn.absSize[1]) < 0.001"),
          "the highlight must cover the storage row")


@test
def only_switched_on_products_count():
    lua = new_game()
    # manure is only used by a product that is switched off
    lua.execute(INCOMING + "f = incomingFrame({[1] = 500, [2] = 500, [3] = 0}); row(f.right, 'MANURE', 0.42, 0.64, '0 / 1,000 l');"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "a material no switched-on product uses is not highlighted")
    lua.execute("point.activeProductions[2] = {name = 'Compost', inputs = {{type = 3, amount = 1}}};"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 1, "once its product is switched on, it is highlighted")


@test
def products_list_is_never_highlighted():
    lua = new_game()
    # a product called like a low material, in the PRODUCTS list on the left: no amount next to it
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 500}); p = row(f.productsList, 'FLOUR', 0.06, 0.70);"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 1, "only the storage row, not the product of the same name")
    # even a row with an amount is left alone when it sits in the PRODUCTS column
    lua.execute("f = incomingFrame({[1] = 500, [2] = 500}); point.storage = storage({[1] = 0, [2] = 500}, {[1] = 1000, [2] = 1000});"
                " flourIn.visible = false; flourIn.label.visible = false; row(f.productsList, 'FLOUR', 0.06, 0.70, '0 / 1,000 l');"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "nothing over or left of the PRODUCTS list is highlighted")


@test
def rows_without_an_amount_or_below_the_heading_are_not_highlighted():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 500}); flourIn.amount.text = 'empty';"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "a row without 'level / capacity' is not a storage row")
    # a row called FLOUR under the recipe heading (with an amount) is not part of the incoming list
    lua.execute("f = incomingFrame({[1] = 0, [2] = 500}); flourIn.label.visible = false; row(f.right, 'FLOUR', 0.42, 0.30, '0 / 1,000 l');"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "rows under the recipe heading are not highlighted")


@test
def no_capacity_or_storage_means_no_highlight():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 0}); point.storage = storage({}, {});"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "capacity 0 must not count as low")
    lua.execute("point.storage = nil; reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "a production without storage must not fail")


@test
def draw_does_both():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 500}); reset(); InputAlert.draw(f)")
    check(lua.eval("highlights()") == 1 and lua.eval("boxes()") == 2, "draw: one highlight and two boxes")


# ---------------------------------------------------------------------------------------------------------------

def main():
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"ok    {fn.__name__}")
        except Exception as e:  # a Lua error in the script is a failed test too
            failed += 1
            print(f"FAIL  {fn.__name__}: {e}")
    print(f"\n{len(tests) - failed} of {len(tests)} passed ({SCRIPT.name})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
