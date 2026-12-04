"""Recipe status boxes (docs/specs/recipe.md, RECIPE): the stock state, the selected product, the "RECIPE: <name>"
heading, which rows get a box, the exact box and mark the player sees, and the log lines.

The stand-in records every drawFilledRect, so the box checks compare positions, sizes and colors with what the spec
says, rectangle by rectangle.
"""
from harness import BREAD, check, near, new_game, test

ASPECT = 16 / 9
T = 0.015  # the text size of every text in the stand-in menu
GOOD, OK, LOW = 1, 2, 3

EDGE = (0.43, 0.43, 0.43, 1)
FILL = (0.27, 0.28, 0.27, 1)
MARKS = {
    GOOD: ((0.55, 0.75, 0.12, 1), [(0.22, 0.52, 0.42, 0.28), (0.42, 0.28, 0.80, 0.76)]),
    OK: ((0.92, 0.70, 0.16, 1), [(0.50, 0.22, 0.50, 0.78), (0.22, 0.50, 0.78, 0.50)]),
    LOW: ((0.88, 0.20, 0.20, 1), [(0.25, 0.25, 0.75, 0.75), (0.25, 0.75, 0.75, 0.25)]),
}


def rects(lua):
    t = lua.globals().rects
    return [(t[i].x, t[i].y, t[i].w, t[i].h, t[i].r, t[i].g, t[i].b, t[i].a) for i in range(1, len(t) + 1)]


def logs(lua):
    t = lua.globals().logs
    return [t[i] for i in range(1, len(t) + 1)]


def expected_box(icon_left, text_y, text_h, state, text_size=T):
    """The 24 rectangles of one box (frame, fill, 2 x 11 squares), from the spec's numbers."""
    h = text_size * 1.15
    w = h / ASPECT
    y = text_y + text_h / 2 - h / 2
    x = icon_left - w - 0.35 * text_size / ASPECT
    b = h * 0.08
    out = [(x, y, w, h) + EDGE, (x + b / ASPECT, y + b, w - 2 * b / ASPECT, h - 2 * b) + FILL]
    color, strokes = MARKS[state]
    s = h * 0.14
    sx = s / ASPECT
    for ax, ay, bx, by in strokes:
        for i in range(11):
            t = i / 10
            out.append((x + (ax + (bx - ax) * t) * w - sx / 2, y + (ay + (by - ay) * t) * h - s / 2, sx, s) + color)
    return out


def same(got, want):
    return len(got) == len(want) and all(all(near(a, b, 1e-9) for a, b in zip(g, w)) for g, w in zip(got, want))


def boxes_at(lua):
    """The frame rectangles (one per box), by the y of their center."""
    return sorted(round(r[1] + r[3] / 2, 4) for r in rects(lua) if r[4:7] == EDGE[:3])


def bread(lua, levels="{}", extra=""):
    lua.execute(BREAD + f"f = breadFrame({levels})" + "\n" + extra + "\nreset(); InputAlert.drawRecipe(f)")


# ---------------------------------------------------------------------------------------------------------------
# stock state
# ---------------------------------------------------------------------------------------------------------------

@test
def amount_zero_negative_or_missing_is_plenty():
    lua = new_game()
    state = lua.eval("function(input) return InputAlert.getInputState({storage = storage({[1] = 0})}, input) end")
    for desc, input in (("0", "{type = 1, amount = 0}"), ("-5", "{type = 1, amount = -5}"), ("missing", "{type = 1}")):
        check(state(lua.eval(input)) == GOOD, f"RECIPE-002 an amount of {desc} per cycle counts as plenty")
    check(lua.eval("InputAlert.getInputState({}, {type = 1})") == GOOD,
          "RECIPE-002 no amount is plenty even without a storage")


@test
def no_fill_level_counts_as_empty():
    lua = new_game()
    check(lua.eval("InputAlert.getInputState({storage = {}}, {type = 1, amount = 10})") == LOW,
          "RECIPE-003 a storage without getFillLevel counts as 0 in stock")
    check(lua.eval("InputAlert.getInputState({storage = storage({})}, {type = 1, amount = 10})") == LOW,
          "RECIPE-003 no fill level for the fill type counts as 0 in stock")
    # 0.01 per cycle: any stock at all would last for many cycles, so only "0 in stock" is low
    for desc, point in (("no storage", "{}"), ("a storage without getFillLevel", "{storage = {}}"),
                        ("no fill level", "{storage = storage({})}")):
        check(lua.eval(f"InputAlert.getInputState({point}, {{type = 1, amount = 0.01}})") == LOW,
              f"RECIPE-003 {desc} counts as 0 in stock, even at 0.01 per cycle")
    check(lua.eval("InputAlert.getInputState({storage = storage({[1] = 1000})}, {type = 1, amount = 10})") == GOOD,
          "RECIPE-001 the fill level of the input's own fill type is read")
    check(lua.eval("InputAlert.getInputState({storage = storage({[2] = 1000})}, {type = 1, amount = 10})") == LOW,
          "RECIPE-001 another fill type's stock doesn't count")


# ---------------------------------------------------------------------------------------------------------------
# selected product
# ---------------------------------------------------------------------------------------------------------------

@test
def nothing_selected_no_box_no_log():
    for desc, extra in (("no getSelectedProduction", "f.getSelectedProduction = nil"),
                        ("no selected production", "f.production = nil"),
                        ("no production point", "f.point = nil; f.selectedProductionPoint = point"),
                        ("no inputs list", "bread.inputs = nil")):
        lua = new_game()
        bread(lua, "{[1] = 0, [2] = 0}", extra)
        check(lua.eval("#rects") == 0 and lua.eval("#logs") == 0, f"RECIPE-010 {desc}: no box and no log line")


@test
def the_selected_product_gets_the_boxes():
    lua = new_game()
    # the menu reports another product (cake: sugar only) of the same production point
    bread(lua, "{[1] = 0, [2] = 0}", "f.production = {name = 'Bread', inputs = {{type = 2, amount = 5}}}")
    check(boxes_at(lua) == [0.43], f"RECIPE-010 only the reported product's one input (sugar) gets a box: {boxes_at(lua)}")


@test
def unknown_fill_types_are_skipped():
    lua = new_game()
    # 5: empty title, 6: no title, 7: unknown to the game
    bread(lua, "{}", "bread.inputs = {{type = 5, amount = 1}, {type = 6, amount = 1}, {type = 7, amount = 1}};"
                     " row(f.right, '', 0.42, 0.39)")
    check(lua.eval("#rects") == 0 and lua.eval("#logs") == 0,
          f"RECIPE-011 only unknown or untitled inputs: no box and no log line ({logs(lua)})")
    lua = new_game()
    bread(lua, "{}", "table.insert(bread.inputs, {type = 7, amount = 1}); table.insert(bread.inputs, {type = 5, amount = 1})")
    check(boxes_at(lua) == [0.43, 0.46], f"RECIPE-011 the known inputs still get their boxes: {boxes_at(lua)}")


# ---------------------------------------------------------------------------------------------------------------
# recipe heading
# ---------------------------------------------------------------------------------------------------------------

@test
def heading_texts():
    for text, want in (("RECIPE: BREAD", 2), ("Rezept: Bread", 2), ("recipe:bread", 2), ("RECIPE BREAD", 0),
                       ("RECIPE: CAKE", 0), ("RECIPE: BREAD 2", 0)):
        lua = new_game()
        bread(lua, "{}", f"f.heading.text = '{text}'")
        check(lua.eval("boxes()") == want, f"RECIPE-020 heading {text!r}: {want} boxes, got {lua.eval('boxes()')}")
    lua = new_game()
    bread(lua, "{}", "f.heading.visible = false")
    check(lua.eval("boxes()") == 0, "RECIPE-020 a hidden heading is no heading")
    lua = new_game()
    bread(lua, "{}", "f.heading.textSize = nil")
    check(lua.eval("boxes()") == 0, "RECIPE-020 a text without a text size is no heading")
    # a name with a colon in it: the text must be longer than the name
    lua = new_game()
    bread(lua, "{}", "bread.name = 'Bread: Rye'; f.heading.text = 'BREAD: RYE'")
    check(lua.eval("boxes()") == 0, "RECIPE-020 a text that is only the name is not the heading")
    lua = new_game()
    bread(lua, "{}", "bread.name = 'Bread: Rye'; f.heading.text = 'RECIPE: BREAD: RYE'")
    check(lua.eval("boxes()") == 2, "RECIPE-020 a longer text ending with the name is the heading")
    # a heading with another "RECIPE: BREAD" inside it, low on screen: depth first the outer one comes first
    lua = new_game()
    bread(lua, "{}", "element(f.heading, 'RECIPE: BREAD', 0.42, 0.20, 0.30, 0.02)")
    check(boxes_at(lua) == [0.43, 0.46], f"RECIPE-020 an element is walked before what is inside it: {boxes_at(lua)}")


@test
def first_heading_depth_first_wins():
    lua = new_game()
    # a second "RECIPE: BREAD", two levels deep in the PRODUCTS list (walked before the right panel), low on screen:
    # depth first it is found first, and no recipe row lies under it
    bread(lua, "{}", "local inner = element(f.productsList, nil, 0.05, 0.10, 0.30, 0.20);"
                     " element(inner, 'RECIPE: BREAD', 0.42, 0.20, 0.30, 0.02)")
    check(lua.eval("boxes()") == 0, "RECIPE-020 the first heading found depth first is the heading")
    check(logs(lua)[:1] == ["[InputAlert] no recipe rows found for 'Bread'; status boxes not shown"],
          f"RECIPE-020 the rows were looked for under the first heading: {logs(lua)[:1]}")


@test
def production_without_a_name_has_no_heading():
    for name in ("nil", "''", "42"):
        lua = new_game()
        bread(lua, "{}", f"bread.name = {name}; f.heading.text = 'RECIPE: '")
        check(lua.eval("boxes()") == 0, f"RECIPE-021 a production named {name} has no heading, so no box")
        check(logs(lua) == ["[InputAlert] could not find the recipe heading for '(no name)'; status boxes not shown"],
              f"RECIPE-022 RECIPE-023 the heading log calls a production named {name} '(no name)': {logs(lua)}")


@test
def no_heading_logs_once_per_opening():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); f.heading.text = 'REZEPT'; reset();"
                " for i = 1, 3 do InputAlert.drawRecipe(f) end")
    want = "[InputAlert] could not find the recipe heading for 'Bread'; status boxes not shown"
    check(logs(lua) == [want], f"RECIPE-022 the exact line, once for three draws: {logs(lua)}")
    check(lua.eval("#rects") == 0, "RECIPE-022 no box without a heading")
    lua.execute("InGameMenuProductionFrame.onFrameOpen(f); InputAlert.drawRecipe(f)")
    check(logs(lua) == [want, want], f"RECIPE-022 RECIPE-051 logged again after the menu is opened again: {logs(lua)}")


# ---------------------------------------------------------------------------------------------------------------
# recipe rows
# ---------------------------------------------------------------------------------------------------------------

@test
def rows_must_lie_under_the_heading():
    # the heading's bottom is at 0.50; a row may reach at most 0.001 above it
    for y, want in ((0.4805, [0.43, 0.4905]), (0.4815, [0.43])):
        lua = new_game()
        bread(lua, "{}", f"flourRow.label.absPosition[2] = {y}; flourRow.icon.absPosition[2] = {y}")
        check(boxes_at(lua) == want, f"RECIPE-030 a row whose top is at {y + 0.02:.4f}: boxes at {boxes_at(lua)}, want {want}")


@test
def rows_must_not_start_left_of_the_heading():
    # the heading starts at 0.42; a row may start at most 0.01 left of it
    for x, want in ((0.4105, 2), (0.4095, 1)):
        lua = new_game()
        bread(lua, "{}", f"flourRow.label.absPosition[1] = {x}")
        check(lua.eval("boxes()") == want, f"RECIPE-030 a row starting at {x}: {want} boxes, got {lua.eval('boxes()')}")
    lua = new_game()
    # PRODUCTS list rows under the heading's height, named like an input
    bread(lua, "{}", "row(f.productsList, '10x FLOUR', 0.06, 0.30); row(f.productsList, 'SUGAR', 0.06, 0.27)")
    check(boxes_at(lua) == [0.43, 0.46], f"RECIPE-030 the PRODUCTS list on the left gets no box: {boxes_at(lua)}")


@test
def hidden_or_non_text_rows_get_no_box():
    lua = new_game()
    bread(lua, "{}", "flourRow.label.textSize = nil")
    check(boxes_at(lua) == [0.43], "RECIPE-030 a text without a text size is no row")
    lua = new_game()
    # a production named Flour; its heading "1X: FLOUR" has no height, so it lies "under" itself and would match FLOUR
    bread(lua, "{}", "bread.name = 'Flour'; f.heading.text = '1X: FLOUR'; f.heading.absSize[2] = 0")
    check(boxes_at(lua) == [0.43, 0.46], f"RECIPE-030 the heading itself gets no box: {boxes_at(lua)}")


@test
def every_x_before_the_title_is_ignored():
    for text, want in (("XX FLOUR", [0.43, 0.46]), ("X10X FLOUR", [0.43, 0.46]), ("10Y FLOUR", [0.43])):
        lua = new_game()
        bread(lua, "{}", f"flourRow.label.text = '{text}'")
        check(boxes_at(lua) == want, f"RECIPE-031 the row {text!r}: boxes at {boxes_at(lua)}, want {want}")


# string.find as a C library with the cp1252 code page sees it: "%a" also takes the letters 192 to 255 (not 215, 247),
# so the first byte of "×" (195 151 in UTF-8) is a letter there
CP1252_FIND = r"""
local realFind = string.find
string.find = function(s, pattern, init, plain)
    if not plain and type(pattern) == "string" and realFind(pattern, "%%a") then
        s = s:gsub("[\192-\255]", function(c) local b = c:byte() if b ~= 215 and b ~= 247 then return "A" end end)
    end
    return realFind(s, pattern, init, plain)
end
"""


@test
def the_times_sign_is_no_letter_under_any_locale():
    lua = new_game()
    bread(lua, "{}", CP1252_FIND + "check1252 = string.find('400', '%a') == nil and string.find('400\\195\\151', '%a') ~= nil; flourRow.label.text = '400\\195\\151 Flour'")
    check(lua.eval("check1252") is True, "the emulated cp1252 library takes the first byte of the times sign for a letter")
    check(boxes_at(lua) == [0.43, 0.46], f"RECIPE-031 '400× Flour' matches under a cp1252 C library: boxes at {boxes_at(lua)}")
    # the real thing where the machine has such a locale (Windows: cp1252)
    import locale
    for name in ("English_United States.1252", "en_US.ISO-8859-1", "en_US.iso88591", "de_DE.ISO-8859-1"):
        try:
            locale.setlocale(locale.LC_CTYPE, name)
        except locale.Error:
            continue
        try:
            lua = new_game()
            bread(lua, "{}", "flourRow.label.text = '400\\195\\151 Flour'")
            check(boxes_at(lua) == [0.43, 0.46], f"RECIPE-031 '400× Flour' matches under the locale {name}: boxes at {boxes_at(lua)}")
        finally:
            locale.setlocale(locale.LC_CTYPE, "C")
        break


# a second fill type titled Flour (8), needed by bread too, on its own recipe row under the others
SHARED_FLOUR = ("FILL_TYPES[8] = {title = 'Flour'}; table.insert(bread.inputs, {type = 8, amount = 10});"
                " row(f.right, '10x FLOUR', 0.42, 0.39)")


@test
def inputs_sharing_a_title_are_all_checked():
    # flour 1 plenty, flour 8 low, sugar plenty: both flour rows show the worst (red)
    lua = new_game()
    bread(lua, "{[1] = 1000, [2] = 100, [8] = 0}", SHARED_FLOUR)
    check(boxes_at(lua) == [0.40, 0.43, 0.46], f"RECIPE-034 one box per input of a shared title: boxes at {boxes_at(lua)}")
    check(lua.eval("markIn(boxAt(0.46))") == "red" and lua.eval("markIn(boxAt(0.40))") == "red",
          "RECIPE-034 each row of the shared title shows the worst state, low")
    check(lua.eval("markIn(boxAt(0.43))") == "green", "RECIPE-034 the other input keeps its own state")
    # the other way round: the first is low, the second plenty
    lua = new_game()
    bread(lua, "{[1] = 0, [2] = 100, [8] = 1000}", SHARED_FLOUR)
    check(lua.eval("markIn(boxAt(0.46))") == "red" and lua.eval("markIn(boxAt(0.40))") == "red",
          "RECIPE-034 a low first input is not hidden by a plenty second one")
    # okay and plenty: okay on both
    lua = new_game()
    bread(lua, "{[1] = 1000, [2] = 100, [8] = 50}", SHARED_FLOUR)
    check(lua.eval("markIn(boxAt(0.46))") == "yellow" and lua.eval("markIn(boxAt(0.40))") == "yellow",
          "RECIPE-034 okay before plenty")
    # a row further right (an output) and a second text on the same line get no extra box
    lua = new_game()
    bread(lua, "{[1] = 1000, [2] = 100, [8] = 1000}",
          "FILL_TYPES[8] = {title = 'Flour'}; table.insert(bread.inputs, {type = 8, amount = 10});"
          " row(f.right, '1x FLOUR', 0.60, 0.39); local r = row(f.right, '10x FLOUR', 0.42, 0.45); r.label.absPosition[1] = 0.4505")
    check(boxes_at(lua) == [0.43, 0.46], f"RECIPE-034 only rows of the same column on other lines: boxes at {boxes_at(lua)}")


@test
def leftmost_row_keeps_the_box():
    lua = new_game()
    # found later, 0.0005 further left (less than 0.001): the first one keeps the box
    bread(lua, "{}", "local r = row(f.right, '1x FLOUR', 0.42, 0.30); r.label.absPosition[1] = 0.4495")
    check(boxes_at(lua) == [0.43, 0.46] and lua.eval("boxAt(0.31) == nil") is True,
          f"RECIPE-032 of rows less than 0.001 apart the first found keeps the box: {boxes_at(lua)}")
    lua = new_game()
    # found later and 0.002 further left: that one is the input row
    bread(lua, "{}", "local r = row(f.right, '1x FLOUR', 0.42, 0.30); r.label.absPosition[1] = 0.448")
    check(lua.eval("boxAt(0.31) ~= nil") is True and lua.eval("boxAt(0.46) == nil") is True and lua.eval("boxes()") == 2,
          f"RECIPE-032 the left-most row of an input gets its one box: {boxes_at(lua)}")


@test
def boxes_must_fit_in_every_clipping_area():
    # the flour row's box runs from 0.451375 to 0.468625 (centered on 0.46, 1.15 text sizes high)
    for bottom, top, want in ((0.451, 0.469, [0.43, 0.46]), (0.452, 0.469, [0.43]), (0.451, 0.468, [0.43])):
        lua = new_game()
        bread(lua, "{}", f"local list = element(f.right, nil, 0.40, {bottom}, 0.55, {top - bottom}); list.clipping = true;"
                         " flourRow.parent = list; f.right.clipping = true")
        check(boxes_at(lua) == want,
              f"RECIPE-033 clipping area {bottom}..{top}: boxes at {boxes_at(lua)}, want {want}")
    lua = new_game()
    # an element above that doesn't clip doesn't limit the box
    bread(lua, "{}", "local list = element(f.right, nil, 0.40, 0.452, 0.55, 0.01); flourRow.parent = list")
    check(boxes_at(lua) == [0.43, 0.46], "RECIPE-033 only clipping elements limit the box")
    lua = new_game()
    # the text clips itself, 0.01 high (its box, 0.01725 high, is larger): its own clipping doesn't count
    bread(lua, "{}", "flourRow.label.clipping = true; flourRow.label.absSize[2] = 0.01")
    check(boxes_at(lua) == [0.43, 0.455], f"RECIPE-033 the text's own clipping doesn't limit its box: {boxes_at(lua)}")


@test
def boxes_must_fit_on_the_screen():
    # no clipping element at all; a box is 0.01725 high, centered on the row (0.02 high)
    for y, want in ((0.0, [0.01, 0.43]), (-0.002, [0.43])):
        lua = new_game()
        bread(lua, "{}", f"flourRow.label.absPosition[2] = {y}; flourRow.icon.absPosition[2] = {y}")
        check(boxes_at(lua) == want, f"RECIPE-033 a row at y {y} near the screen's bottom: boxes at {boxes_at(lua)}, want {want}")
    # the heading above the screen, so rows may lie near its top
    for y, want in ((0.98, [0.43, 0.99]), (0.982, [0.43])):
        lua = new_game()
        bread(lua, "{}", f"f.heading.absPosition[2] = 1.2; flourRow.label.absPosition[2] = {y}; flourRow.icon.absPosition[2] = {y}")
        check(boxes_at(lua) == want, f"RECIPE-033 a row at y {y} near the screen's top: boxes at {boxes_at(lua)}, want {want}")


# ---------------------------------------------------------------------------------------------------------------
# the box
# ---------------------------------------------------------------------------------------------------------------

@test
def the_box_and_its_marks_exactly():
    # flour 0 of 10 per cycle: low; sugar 25 of 5 per cycle: okay; then flour 100: plenty
    lua = new_game()
    bread(lua, "{[1] = 0, [2] = 25}")
    got = rects(lua)
    flour = expected_box(0.425, 0.45, 0.02, LOW)
    sugar = expected_box(0.425, 0.42, 0.02, OK)
    check(len(got) == 48, f"RECIPE-043 two boxes of 24 rectangles each: {len(got)}")
    ordered = sorted([got[:24], got[24:]], key=lambda b: -b[0][1])
    check(same(ordered[0][:1], flour[:1]) and same(ordered[1][:1], sugar[:1]),
          "RECIPE-040 RECIPE-041 the frame is 1.15 text sizes high, as wide on screen, centered on the row and"
          " 0.35 text sizes left of the icon")
    check(same(ordered[0][:2], flour[:2]) and same(ordered[1][:2], sugar[:2]),
          "RECIPE-042 a gray frame 8% of the box height thick, filled dark")
    check(same(ordered[0], flour), f"RECIPE-043 the low input's red X, square by square: {ordered[0][2:4]}")
    check(same(ordered[1], sugar), f"RECIPE-043 the okay input's yellow plus, square by square: {ordered[1][2:4]}")
    lua = new_game()
    bread(lua, "{[1] = 100, [2] = 0}")
    got = rects(lua)
    box = got[:24] if near(got[0][1] + got[0][3] / 2, 0.46) else got[24:]
    check(same(box, expected_box(0.425, 0.45, 0.02, GOOD)), "RECIPE-043 the plentiful input's green check mark, square by square")


@test
def box_size_follows_the_text_size():
    lua = new_game()
    bread(lua, "{[1] = 0, [2] = 0}", "flourRow.label.textSize = 0.03")
    box = [r for r in rects(lua) if r[4:7] == EDGE[:3] and near(r[1] + r[3] / 2, 0.46)]
    check(len(box) == 1 and same(box, expected_box(0.425, 0.45, 0.02, LOW, 0.03)[:1]),
          f"RECIPE-040 RECIPE-041 the box scales with the row's own text size: {box}")


@test
def which_sibling_is_the_icon():
    # flour row: text at x 0.45, y 0.45..0.47; its icon at x 0.425, 0.012 wide
    fallback = 0.45 - 1.6 * T / ASPECT
    cases = (
        ("the icon", "", 0.425),
        ("a hidden icon", "flourRow.icon.visible = false", fallback),
        ("an icon with a text", "flourRow.icon.text = ''", fallback),
        ("an icon right of the text", "flourRow.icon.absPosition[1] = 0.46", fallback),
        ("an icon at the text's own x", "flourRow.icon.absPosition[1] = 0.45", fallback),
        ("an icon below the row", "flourRow.icon.absPosition[2] = 0.4295", fallback),
        ("an icon above the row", "flourRow.icon.absPosition[2] = 0.4705", fallback),
        ("an icon just overlapping from below", "flourRow.icon.absPosition[2] = 0.4301", 0.425),
        ("an icon just overlapping from above", "flourRow.icon.absPosition[2] = 0.4699", 0.425),
        ("an icon 0 wide", "flourRow.icon.absSize[1] = 0", fallback),
        ("an icon 0.1 wide", "flourRow.icon.absSize[1] = 0.1", fallback),
        ("an icon 0.099 wide", "flourRow.icon.absSize[1] = 0.099", 0.425),
        ("an element without a position", "flourRow.icon.absPosition = nil", fallback),
        ("two icons", "element(flourRow, nil, 0.415, 0.45, 0.01, 0.02)", 0.415),
        ("two icons, the other further right", "element(flourRow, nil, 0.435, 0.45, 0.01, 0.02)", 0.425),
        ("a row without a parent", "flourRow.label.parent = nil", fallback),
    )
    for desc, extra, icon_left in cases:
        lua = new_game()
        bread(lua, "{[1] = 0, [2] = 0}", extra)
        box = [r for r in rects(lua) if r[4:7] == EDGE[:3] and near(r[1] + r[3] / 2, 0.46)]
        want = expected_box(icon_left, 0.45, 0.02, LOW)[:1]
        check(len(box) == 1 and same(box, want),
              f"RECIPE-041 {desc}: the box's right edge sits 0.35 text sizes left of x {icon_left:.4f}: {box}")
    # an icon that only touches the text's row (exact binary numbers: text 0.4375..0.46875) doesn't overlap it
    for desc, icon_y in (("touching it from below", 0.40625), ("touching it from above", 0.46875)):
        lua = new_game()
        bread(lua, "{[1] = 0, [2] = 0}", "flourRow.label.absPosition[2] = 0.4375; flourRow.label.absSize[2] = 0.03125;"
                                         f" flourRow.icon.absPosition[2] = {icon_y}; flourRow.icon.absSize[2] = 0.03125")
        box = [r for r in rects(lua) if r[4:7] == EDGE[:3] and near(r[1] + r[3] / 2, 0.453125)]
        check(len(box) == 1 and same(box, expected_box(fallback, 0.4375, 0.03125, LOW)[:1]),
              f"RECIPE-041 an icon {desc} is not the row's icon: {box}")


# ---------------------------------------------------------------------------------------------------------------
# log
# ---------------------------------------------------------------------------------------------------------------

@test
def no_rows_log_lines_exactly():
    lua = new_game()
    bread(lua, "{}", "flourRow.label.text = 'MEHL'; sugarRow.label.text = 'ZUCKER'")
    got = logs(lua)
    check(got[0] == "[InputAlert] no recipe rows found for 'Bread'; status boxes not shown",
          f"RECIPE-050 the first line: {got[:1]}")
    check(sorted(got[1:3]) == ["[InputAlert]   input title: 'FLOUR'", "[InputAlert]   input title: 'SUGAR'"],
          f"RECIPE-050 one line per input title: {got[1:3]}")
    check(got[3:] == ["[InputAlert]   text below heading: 'MEHL' x=0.450 bytes=77,69,72,76",
                      "[InputAlert]   text below heading: 'ZUCKER' x=0.450 bytes=90,85,67,75,69,82"],
          f"RECIPE-050 one line per text under the heading, with x and bytes: {got[3:]}")
    check(lua.eval("#rects") == 0, "RECIPE-050 no rows, no box")


@test
def no_rows_log_shows_at_most_20_texts_of_8_bytes():
    lua = new_game()
    bread(lua, "{}", "flourRow.label.text = 'MEHL'; sugarRow.label.text = 'ZUCKER';"
                     " element(f.productsList, 'LEFT OF IT', 0.06, 0.30, 0.10, 0.02);"
                     " element(f.right, 'ABOVE', 0.42, 0.60, 0.10, 0.02);"
                     " element(f.right, '', 0.42, 0.20, 0.10, 0.02);"
                     " element(f.right, 'HIDDEN', 0.42, 0.20, 0.10, 0.02).visible = false;"
                     " for i = 1, 30 do element(f.right, 'ABCDEFGHIJ' .. i, 0.42, 0.20, 0.10, 0.02) end")
    texts = [line for line in logs(lua) if "text below heading" in line]
    check(len(texts) == 20, f"RECIPE-050 at most 20 texts: {len(texts)}")
    check(texts[0] == "[InputAlert]   text below heading: 'LEFT OF IT' x=0.060 bytes=76,69,70,84,32,79,70,32",
          f"RECIPE-050 a text under the heading left of it is listed too, with its first 8 bytes: {texts[0]}")
    check(texts[1:3] == ["[InputAlert]   text below heading: 'MEHL' x=0.450 bytes=77,69,72,76",
                         "[InputAlert]   text below heading: 'ZUCKER' x=0.450 bytes=90,85,67,75,69,82"],
          f"RECIPE-050 then the texts in the order they are found: {texts[1:3]}")
    check(texts[3] == "[InputAlert]   text below heading: 'ABCDEFGHIJ1' x=0.420 bytes=65,66,67,68,69,70,71,72",
          f"RECIPE-050 empty, hidden and higher texts are left out: {texts[3]}")


@test
def no_rows_log_lists_texts_without_a_size_too():
    lua = new_game()
    bread(lua, "{}", "flourRow.label.text = 'MEHL'; sugarRow.label.text = 'ZUCKER';"
                     " element(f.right, 'NO SIZE', 0.42, 0.20, 0.10, 0.02).textSize = nil;"
                     " local e = element(f.right, 'NO HEIGHT', 0.42, 0.50, 0.10, 0.02); e.absSize = {0.10}; e.textSize = nil")
    texts = [line.split("'")[1] for line in logs(lua) if "text below heading" in line]
    check(texts == ["MEHL", "ZUCKER", "NO SIZE", "NO HEIGHT"],
          f"RECIPE-050 a text without a text size, and one without a height (0 high, at the heading's bottom): {texts}")


@test
def heading_and_row_logs_share_one_flag():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); f.heading.text = 'REZEPT'; reset(); InputAlert.drawRecipe(f);"
                " f.heading.text = 'RECIPE: BREAD'; flourRow.label.text = 'MEHL'; sugarRow.label.text = 'ZUCKER';"
                " InputAlert.drawRecipe(f)")
    check(len(logs(lua)) == 1 and "recipe heading" in logs(lua)[0],
          f"RECIPE-051 after the heading line, the no-rows lines wait for the menu to open again: {logs(lua)}")
    lua.execute("InGameMenuProductionFrame.onFrameOpen(f); InputAlert.drawRecipe(f)")
    check(len(logs(lua)) > 1 and "no recipe rows" in logs(lua)[1], f"RECIPE-051 after opening, they are logged: {logs(lua)}")
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); flourRow.label.text = 'MEHL'; sugarRow.label.text = 'ZUCKER'; reset();"
                " InputAlert.drawRecipe(f); f.heading.text = 'REZEPT'; InputAlert.drawRecipe(f)")
    check(not any("recipe heading" in line for line in logs(lua)),
          f"RECIPE-051 after the no-rows lines, the heading line waits too: {logs(lua)}")


@test
def clipped_rows_are_not_no_rows():
    lua = new_game()
    # both recipe rows scrolled out of the clipping list: found, but no box and no log line
    bread(lua, "{}", "f.right.clipping = true; for _, r in ipairs({flourRow, sugarRow}) do"
                     " r.label.absPosition[2] = 0.02; r.icon.absPosition[2] = 0.02 end")
    check(lua.eval("#rects") == 0 and logs(lua) == [], f"RECIPE-051 RECIPE-033 clipped rows: no box, no log: {logs(lua)}")
