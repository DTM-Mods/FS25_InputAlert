"""The first offline tests of Input Alert (1.1.3.0), now run by tests/run_all.py: loading and hooks, the stock
state, the recipe status boxes and the INCOMING MATERIALS highlight. Each check message starts with the
requirement IDs (docs/specs) it checks. More detailed tests per area are in test_package.py, test_recipe.py and
test_incoming.py.
"""
from harness import BREAD, INCOMING, check, new_game, test


# ---------------------------------------------------------------------------------------------------------------
# loading and hooks
# ---------------------------------------------------------------------------------------------------------------

@test
def loads_and_hooks_the_menu():
    lua = new_game()
    check(lua.eval("#logs") == 1 and lua.eval("logs[1]") == "[InputAlert] hooked the Production Chains menu",
          "PKG-010 PKG-012 expected the 'hooked' log line")
    check(lua.eval("#warnings") == 0, "PKG-010 no warning expected")
    lua.execute(BREAD + "f = breadFrame({[1] = 0, [2] = 0}); InGameMenuProductionFrame.draw(f)")
    check(lua.eval("drawn") == 1, "PKG-010 the game's own draw must still run")
    check(lua.eval("boxes()") == 2, "PKG-010 the appended draw must draw the two boxes")


@test
def without_the_menu_class_it_warns_and_does_not_fail():
    lua = new_game(with_menu=False)
    check(lua.eval("#warnings") == 1, "PKG-011 expected one warning when InGameMenuProductionFrame is missing")
    check(lua.eval("InputAlert ~= nil"), "PKG-011 InputAlert must still exist")


@test
def opening_the_menu_lets_it_log_again():
    lua = new_game()
    lua.execute("InputAlert.loggedNoRows = true; InGameMenuProductionFrame.onFrameOpen()")
    check(lua.eval("InputAlert.loggedNoRows") is False, "PKG-010 RECIPE-051 onFrameOpen must reset loggedNoRows")
    check(lua.eval("opened") == 1, "PKG-010 the game's own onFrameOpen must still run")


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
                                (5000, 10, GOOD)]:
        check(state(level, amount) == want,
              f"RECIPE-001 {level} in storage, {amount} per cycle: got {state(level, amount)}, want {want}")
    check(state(0, 0) == GOOD, "RECIPE-002 an amount of 0 per cycle counts as plenty")


@test
def state_without_storage_is_low():
    lua = new_game()
    check(lua.eval("InputAlert.getInputState({}, {type = 1, amount = 10})") == 3, "RECIPE-003 no storage must count as low")


@test
def thresholds_come_from_the_settings():
    lua = new_game()
    lua.execute("InputAlert.LOW_CYCLES = 5; InputAlert.GOOD_CYCLES = 6")
    state = lua.eval("function(level) return InputAlert.getInputState({storage = storage({[1] = level})}, {type = 1, amount = 10}) end")
    check((state(49), state(50), state(60)) == (3, 2, 1), "RECIPE-004 LOW_CYCLES / GOOD_CYCLES must move the limits")


# ---------------------------------------------------------------------------------------------------------------
# recipe status boxes
# ---------------------------------------------------------------------------------------------------------------

@test
def one_box_per_recipe_input_in_the_right_color():
    lua = new_game()
    lua.execute(BREAD)
    # flour: 0 of 10 per cycle = red; sugar: 500 of 5 per cycle = green
    lua.execute("reset(); InputAlert.drawRecipe(breadFrame({[1] = 0, [2] = 500}))")
    check(lua.eval("boxes()") == 2, f"RECIPE-010 2 boxes expected, got {lua.eval('boxes()')}")
    check(lua.eval("marks('red')") > 0 and lua.eval("marks('green')") > 0, "RECIPE-043 one red X and one green check mark expected")
    check(lua.eval("marks('yellow')") == 0, "RECIPE-043 no yellow expected")
    lua.execute("reset(); InputAlert.drawRecipe(breadFrame({[1] = 50, [2] = 500}))")
    check(lua.eval("marks('yellow')") > 0 and lua.eval("marks('red')") == 0, "RECIPE-001 RECIPE-043 5 cycles of flour must be yellow")


@test
def box_sits_left_of_the_rows_icon():
    lua = new_game()
    lua.execute(BREAD + "reset(); InputAlert.drawRecipe(breadFrame({}))")
    check(lua.eval("leftmostBoxX() < flourRow.icon.absPosition[1]"), "RECIPE-041 the box must be left of the icon")
    check(lua.eval("leftmostBoxX() > flourRow.icon.absPosition[1] - 0.05"), "RECIPE-041 the box must be next to the icon")


@test
def amount_spellings_match():
    for text in ["10x FLOUR", "10 x Flour", "10X flour", "FLOUR", "  10x Flour  ", "400× Flour"]:
        lua = new_game()
        lua.execute(BREAD + "f = breadFrame({})")
        lua.globals().flourRow.label.text = text
        lua.execute("reset(); InputAlert.drawRecipe(f)")
        check(lua.eval("boxes()") == 2, f"RECIPE-031 row text {text!r} must still get its box")


@test
def other_texts_ending_in_the_name_do_not_match():
    for text in ["RYE FLOUR", "MEHL", "FLOUR 10x"]:
        lua = new_game()
        lua.execute(BREAD + "f = breadFrame({})")
        lua.globals().flourRow.label.text = text
        lua.execute("reset(); InputAlert.drawRecipe(f)")
        check(lua.eval("boxes()") == 1, f"RECIPE-031 {text!r} is not the input 'FLOUR'")


@test
def incoming_list_above_the_heading_gets_no_boxes():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); row(f.right, 'FLOUR', 0.42, 0.70, '0 / 1000'); row(f.right, 'SUGAR', 0.42, 0.67, '0 / 1000')")
    lua.execute("reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 2, "RECIPE-030 only the two recipe rows under the heading get a box")


@test
def an_output_with_the_same_name_further_right_gets_no_box():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); row(f.right, '1x FLOUR', 0.70, 0.45)")
    lua.execute("reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 2, "RECIPE-032 one box per input, on its left-most row")
    check(lua.eval("leftmostBoxX() < 0.45"), "RECIPE-032 the box belongs to the left (input) row")


@test
def hidden_and_clipped_rows_get_no_box():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); flourRow.label.visible = false; reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 1, "RECIPE-030 a hidden row gets no box")
    # the list scrolls: the sugar row is outside the clipping area
    lua.execute("f = breadFrame({}); f.right.clipping = true; sugarRow.label.absPosition[2] = 0.05;"
                " sugarRow.icon.absPosition[2] = 0.05; reset(); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 1, "RECIPE-033 a row scrolled out of the clipping area gets no box")


@test
def no_heading_means_no_boxes_and_one_log_line():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); f.heading.text = 'REZEPT'; reset(); InputAlert.drawRecipe(f); InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 0, "RECIPE-020 RECIPE-022 no heading, no boxes")
    check(lua.eval("#logs") == 1 and "recipe heading" in lua.eval("logs[1]"), "RECIPE-022 exactly one log line about the heading")


@test
def no_rows_logs_what_it_saw_once():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); flourRow.label.text = 'MEHL'; sugarRow.label.text = 'ZUCKER';"
                " reset(); InputAlert.drawRecipe(f); n = #logs; InputAlert.drawRecipe(f)")
    check(lua.eval("boxes()") == 0, "RECIPE-050 no matching rows, no boxes")
    check(lua.eval("n") > 1 and lua.eval("#logs") == lua.eval("n"), "RECIPE-051 the row texts are logged once, not on every frame")
    check(any("MEHL" in lua.eval(f"logs[{i}]") for i in range(1, lua.eval("n") + 1)), "RECIPE-050 the log must show the texts it found")


@test
def nothing_selected_draws_nothing():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); f.production = nil; reset(); InputAlert.draw(f)")
    check(lua.eval("#rects") == 0, "RECIPE-010 no selected production: nothing to draw")
    lua.execute("f = breadFrame({}); f.getSelectedProduction = nil; f.point = nil; reset(); InputAlert.draw(f)")
    check(lua.eval("#rects") == 0, "RECIPE-010 a frame without getSelectedProduction must not fail")


# ---------------------------------------------------------------------------------------------------------------
# INCOMING MATERIALS highlight
# ---------------------------------------------------------------------------------------------------------------

@test
def low_material_is_highlighted_at_ten_percent():
    lua = new_game()
    lua.execute(INCOMING)
    for flour, sugar, want in [(100, 500, 1), (101, 500, 0), (0, 0, 2), (500, 100, 1)]:
        lua.execute(f"f = incomingFrame({{[1] = {flour}, [2] = {sugar}}}); reset(); InputAlert.drawIncoming(f, point, f.heading)")
        check(lua.eval("highlights()") == want,
              f"INC-002 flour {flour}/1000, sugar {sugar}/1000: {lua.eval('highlights()')} highlighted, want {want}")


@test
def highlight_covers_the_row():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 500}); reset(); InputAlert.drawIncoming(f, point, f.heading)")
    lua.execute("for _, r in ipairs(rects) do if math.abs(r.a - 0.35) < 0.001 then band = r end end")
    check(lua.eval("math.abs(band.x - flourIn.absPosition[1]) < 0.001 and math.abs(band.w - flourIn.absSize[1]) < 0.001"),
          "INC-020 the highlight must cover the storage row")


@test
def only_switched_on_products_count():
    lua = new_game()
    # manure is only used by a product that is switched off
    lua.execute(INCOMING + "f = incomingFrame({[1] = 500, [2] = 500, [3] = 0}); row(f.right, 'MANURE', 0.42, 0.64, '0 / 1,000 l');"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "INC-001 a material no switched-on product uses is not highlighted")
    lua.execute("point.activeProductions[2] = {name = 'Compost', inputs = {{type = 3, amount = 1}}};"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 1, "INC-001 once its product is switched on, it is highlighted")


@test
def products_list_is_never_highlighted():
    lua = new_game()
    # a product called like a low material, in the PRODUCTS list on the left: no amount next to it
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 500}); p = row(f.productsList, 'FLOUR', 0.06, 0.70);"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 1, "INC-013 only the storage row, not the product of the same name")
    # even a row with an amount is left alone when it sits in the PRODUCTS column
    lua.execute("f = incomingFrame({[1] = 500, [2] = 500}); point.storage = storage({[1] = 0, [2] = 500}, {[1] = 1000, [2] = 1000});"
                " flourIn.visible = false; flourIn.label.visible = false; row(f.productsList, 'FLOUR', 0.06, 0.70, '0 / 1,000 l');"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "INC-012 nothing over or left of the PRODUCTS list is highlighted")


@test
def rows_without_an_amount_or_below_the_heading_are_not_highlighted():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 500}); flourIn.amount.text = 'empty';"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "INC-013 a row without 'level / capacity' is not a storage row")
    # a row called FLOUR under the recipe heading (with an amount) is not part of the incoming list
    lua.execute("f = incomingFrame({[1] = 0, [2] = 500}); flourIn.label.visible = false; row(f.right, 'FLOUR', 0.42, 0.30, '0 / 1,000 l');"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "INC-011 rows under the recipe heading are not highlighted")


@test
def no_capacity_or_storage_means_no_highlight():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 0}); point.storage = storage({}, {});"
                " reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "INC-003 no capacity must not count as low")
    lua.execute("point.storage = nil; reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(lua.eval("highlights()") == 0, "INC-003 a production without storage must not fail")


@test
def draw_does_both():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 500}); reset(); InputAlert.draw(f)")
    check(lua.eval("highlights()") == 1 and lua.eval("boxes()") == 2, "PKG-013 draw: one highlight and two boxes")
