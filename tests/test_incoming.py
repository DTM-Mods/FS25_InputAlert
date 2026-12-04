"""INCOMING MATERIALS highlight (docs/specs/incoming.md, INC): which materials count, which rows are highlighted,
and the exact highlight the player sees.

The stand-in menu (tests/harness.py, INCOMING) has FLOUR and SUGAR storage rows ("level / 1,000 l") above the
"RECIPE: BREAD" heading; bread needs flour and sugar. Every drawFilledRect is recorded.
"""
from harness import INCOMING, check, near, new_game, test

ASPECT = 16 / 9
T = 0.015
HFILL = (0.92, 0.35, 0.31, 0.35)
HEDGE = (0.94, 0.43, 0.39, 0.80)


def rects(lua):
    t = lua.globals().rects
    return [(t[i].x, t[i].y, t[i].w, t[i].h, t[i].r, t[i].g, t[i].b, t[i].a) for i in range(1, len(t) + 1)]


def same(got, want):
    return len(got) == len(want) and all(all(near(a, b, 1e-9) for a, b in zip(g, w)) for g, w in zip(got, want))


def expected(x, y, w, h):
    """The 5 rectangles of one highlight: the fill, then the outline at the bottom, top, left and right."""
    e, ex = 0.0015, 0.0015 / ASPECT
    return [(x, y, w, h) + HFILL, (x, y, w, e) + HEDGE, (x, y + h - e, w, e) + HEDGE, (x, y, ex, h) + HEDGE,
            (x + w - ex, y, ex, h) + HEDGE]


def fills(lua):
    """The y of every highlight fill, sorted."""
    return sorted(round(r[1], 4) for r in rects(lua) if near(r[7], 0.35))


def incoming(lua, levels="{[1] = 0, [2] = 500}", extra="", call="InputAlert.drawIncoming(f, point, f.heading)"):
    lua.execute(INCOMING + f"f = incomingFrame({levels})" + "\n" + extra + "\nreset(); " + call)


# ---------------------------------------------------------------------------------------------------------------
# which materials
# ---------------------------------------------------------------------------------------------------------------

@test
def unknown_or_untitled_fill_types_are_skipped():
    lua = new_game()
    # an active product with inputs of fill types 5 (empty title), 6 (no title) and 7 (unknown), all empty;
    # a storage row whose text is blank
    incoming(lua, "{[1] = 500, [2] = 500}",
             "point.activeProductions[2] = {name = 'Odd', inputs = {{type = 5}, {type = 6}, {type = 7}}};"
             " point.storage = storage({[1] = 500, [2] = 500}, {[1] = 1000, [2] = 1000, [5] = 1000, [6] = 1000, [7] = 1000});"
             " row(f.right, '  ', 0.42, 0.64, '0 / 1,000 l')")
    check(lua.eval("#rects") == 0, "INC-001 inputs of an unknown or untitled fill type are skipped")


@test
def no_materials_draw_nothing():
    for desc, extra in (("no activeProductions", "point.activeProductions = nil"),
                        ("no switched-on product", "point.activeProductions = {}"),
                        ("a product without an inputs list", "point.activeProductions = {{name = 'Bread'}}")):
        lua = new_game()
        incoming(lua, "{[1] = 0, [2] = 0}", extra)
        check(lua.eval("#rects") == 0, f"INC-001 {desc}: nothing is drawn")


@test
def every_switched_on_product_counts():
    lua = new_game()
    # bread is switched off; cake (sugar) is on: only SUGAR is highlighted, though both are empty
    # (the game keeps every product of the point in `productions`, the switched-on ones in `activeProductions`)
    incoming(lua, "{[1] = 0, [2] = 0}", "local cake = {name = 'Cake', inputs = {{type = 2, amount = 1}}};"
                                        " point.productions = {bread, cake}; point.activeProductions = {cake}")
    check(fills(lua) == [0.67], f"INC-001 only the inputs of switched-on products: {fills(lua)}")
    lua.execute("point.activeProductions = {bread, point.activeProductions[1]}; reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(fills(lua) == [0.67, 0.70], f"INC-001 the inputs of every switched-on product: {fills(lua)}")


@test
def materials_sharing_a_title_are_all_checked():
    # bread also needs fill type 8, titled Flour too: the FLOUR row is low when either flour is low
    shared = ("FILL_TYPES[8] = {title = 'Flour'}; table.insert(bread.inputs, {type = 8, amount = 10});"
              " point.storage = storage(LEVELS, {[1] = 1000, [2] = 1000, [8] = 1000})")
    for levels, want, desc in (("{[1] = 50, [2] = 500, [8] = 900}", [0.70], "the first is low"),
                               ("{[1] = 900, [2] = 500, [8] = 50}", [0.70], "the second is low"),
                               ("{[1] = 900, [2] = 500, [8] = 900}", [], "neither is low")):
        lua = new_game()
        incoming(lua, levels, shared.replace("LEVELS", levels))
        check(fills(lua) == want, f"INC-005 {desc}: highlighted {fills(lua)}, want {want}")


@test
def low_percent_is_read_at_every_draw():
    lua = new_game()
    incoming(lua, "{[1] = 200, [2] = 500}")
    check(fills(lua) == [], "INC-002 200 of 1,000 is not low at 10%")
    lua.execute("InputAlert.LOW_PERCENT = 0.25; reset(); InputAlert.drawIncoming(f, point, f.heading)")
    check(fills(lua) == [0.70], f"INC-002 with LOW_PERCENT 0.25, 200 of 1,000 is low: {fills(lua)}")


@test
def storage_without_capacity_is_never_low():
    cases = (
        ("no getCapacity", "point.storage = {getFillLevel = function() return 0 end}", []),
        ("no getFillLevel", "point.storage = {getCapacity = function() return 1000 end}", []),
        ("no storage", "point.storage = nil", []),
        ("capacity nil", "point.storage = storage({[1] = 0, [2] = 0}, {})", []),
        ("capacity 0", "point.storage = storage({[1] = 0, [2] = 0}, {[1] = 0, [2] = 0})", []),
        ("capacity -1", "point.storage = storage({[1] = 0, [2] = 0}, {[1] = -1, [2] = -1})", []),
        ("no fill level, capacity 1,000", "point.storage = storage({}, {[1] = 1000, [2] = 1000})", [0.67, 0.70]),
    )
    for desc, extra, want in cases:
        lua = new_game()
        incoming(lua, "{[1] = 0, [2] = 0}", extra)
        check(fills(lua) == want, f"INC-003 {desc}: highlighted {fills(lua)}, want {want}")


@test
def which_production_point():
    lua = new_game()
    # the menu reports the point with the selected product; its own selectedProductionPoint (all full) is ignored
    incoming(lua, extra="f.selectedProductionPoint = {storage = storage({[1] = 900, [2] = 900}, {[1] = 1000, [2] = 1000}),"
                        " activeProductions = {bread}}", call="InputAlert.draw(f)")
    check(fills(lua) == [0.70], f"INC-004 the point getSelectedProduction reports: {fills(lua)}")
    for desc, extra in (("no getSelectedProduction", "f.getSelectedProduction = nil"),
                        ("nothing selected", "f.production = nil; f.point = nil")):
        lua = new_game()
        incoming(lua, extra=extra + "; f.selectedProductionPoint = point", call="InputAlert.draw(f)")
        check(fills(lua) == [0.70], f"INC-004 {desc}: the menu's selectedProductionPoint: {fills(lua)}")
        lua = new_game()
        incoming(lua, extra=extra, call="InputAlert.draw(f)")
        check(lua.eval("#rects") == 0, f"INC-004 {desc} and no selectedProductionPoint: nothing is drawn")
    lua = new_game()
    # a production point with no product selected: no box, but the highlight
    incoming(lua, extra="f.production = nil", call="InputAlert.draw(f)")
    check(fills(lua) == [0.70] and lua.eval("boxes()") == 0,
          f"INC-004 the highlight needs no selected product: {fills(lua)}")


# ---------------------------------------------------------------------------------------------------------------
# which rows
# ---------------------------------------------------------------------------------------------------------------

@test
def row_texts():
    cases = (("FLOUR", [0.70]), (" Flour ", [0.70]), ("flour", [0.70]), ("\tFLOUR\t", [0.70]), ("10x FLOUR", []),
             ("FLOUR MILL", []), ("RYE FLOUR", []))
    for text, want in cases:
        lua = new_game()
        incoming(lua, extra=f"flourIn.label.text = {text!r}")
        check(fills(lua) == want, f"INC-010 the text {text!r}: highlighted {fills(lua)}, want {want}")
    for desc, extra in (("hidden", "flourIn.label.visible = false"), ("without a text size", "flourIn.label.textSize = nil"),
                        ("without a position", "flourIn.label.absPosition = nil")):
        lua = new_game()
        incoming(lua, extra=extra)
        check(fills(lua) == [], f"INC-010 a text {desc} is not looked at: {fills(lua)}")


@test
def only_texts_above_the_heading():
    # exact binary numbers: the heading's top is at 0.53125
    base = "f.heading.absPosition[2] = 0.5; f.heading.absSize[2] = 0.03125; "
    for y, want in ((0.53125, []), (0.53125 + 2 ** -20, [0.5313])):
        lua = new_game()
        incoming(lua, extra=base + f"flourIn.absPosition[2] = {y!r}; flourIn.label.absPosition[2] = {y!r}")
        check(fills(lua) == want, f"INC-011 a row whose bottom is at {y}: highlighted {fills(lua)}, want {want}")
    lua = new_game()
    # a FLOUR storage row under the heading: highlighted only when there is no heading
    incoming(lua, extra="flourIn.label.visible = false; row(f.right, 'FLOUR', 0.42, 0.30, '0 / 1,000 l')",
             call="InputAlert.drawIncoming(f, point, nil)")
    check(fills(lua) == [0.30], f"INC-011 without a heading there is no limit: {fills(lua)}")
    lua = new_game()
    incoming(lua, extra="flourIn.label.visible = false; row(f.right, 'FLOUR', 0.42, 0.30, '0 / 1,000 l'); f.heading.text = 'X'",
             call="InputAlert.draw(f)")
    check(fills(lua) == [0.30], f"INC-011 no heading found for the selected product: no limit: {fills(lua)}")
    lua = new_game()
    incoming(lua, extra="flourIn.label.visible = false; row(f.right, 'FLOUR', 0.42, 0.30, '0 / 1,000 l')",
             call="InputAlert.draw(f)")
    check(fills(lua) == [], f"INC-011 the heading of the selected product limits the rows: {fills(lua)}")


@test
def only_right_of_the_products_list():
    # exact binary numbers: the PRODUCTS list ends at 0.3125
    base = "f.productsList.absPosition[1] = 0.0625; f.productsList.absSize[1] = 0.25; "
    for x, want in ((0.3125, [0.70]), (0.3125 - 2 ** -20, [])):
        lua = new_game()
        incoming(lua, extra=base + f"flourIn.label.absPosition[1] = {x!r}")
        check(fills(lua) == want, f"INC-012 a text starting at {x}: highlighted {fills(lua)}, want {want}")
    lua = new_game()
    incoming(lua, extra="f.productsList = nil; flourIn.label.absPosition[1] = 0.10")
    check(fills(lua) == [0.70], f"INC-012 without a PRODUCTS list there is no such limit: {fills(lua)}")
    lua = new_game()
    incoming(lua, extra="f.productsList.absSize = nil; flourIn.label.absPosition[1] = 0.10")
    check(fills(lua) == [0.70], f"INC-012 a PRODUCTS list without a size sets no limit: {fills(lua)}")


@test
def only_storage_rows():
    cases = (("0 / 1,000 l", [0.70]), ("12/0", [0.70]), ("1 /", []), ("/ 5", []), ("empty", []), ("50 l", []),
             ("0 of 1,000", []))
    for amount, want in cases:
        lua = new_game()
        incoming(lua, extra=f"flourIn.amount.text = {amount!r}")
        check(fills(lua) == want, f"INC-013 next to {amount!r}: highlighted {fills(lua)}, want {want}")
    lua = new_game()
    # the amount sits in another row
    incoming(lua, "{[1] = 0, [2] = 0}", "flourIn.amount.text = 'empty'")
    check(fills(lua) == [0.67], f"INC-013 the amount must be in the text's own row: {fills(lua)}")
    lua = new_game()
    # a material whose own title looks like an amount: its own text doesn't count
    incoming(lua, "{[1] = 500, [2] = 500}",
             "FILL_TYPES[8] = {title = 'Mix 1/2'}; point.activeProductions[2] = {name = 'Mix', inputs = {{type = 8}}};"
             " point.storage = storage({[8] = 0}, {[8] = 1000}); row(f.right, 'MIX 1/2', 0.42, 0.64, 'empty')")
    check(fills(lua) == [], f"INC-013 another text of the row must show the amount: {fills(lua)}")
    lua = new_game()
    incoming(lua, extra="flourIn.label.parent = nil")
    check(fills(lua) == [], "INC-013 a text without a row is not a storage row")


# ---------------------------------------------------------------------------------------------------------------
# the highlight
# ---------------------------------------------------------------------------------------------------------------

@test
def the_highlight_exactly():
    lua = new_game()
    incoming(lua)
    # the FLOUR row: x 0.42, y 0.70, 0.30 wide, 0.02 high
    check(same(rects(lua), expected(0.42, 0.70, 0.30, 0.02)),
          f"INC-020 INC-022 the row's soft red fill and outline: {rects(lua)}")


@test
def row_or_band():
    # exact binary numbers: text 0.125 wide with a text size of 1/64
    t = 1 / 64
    base = f"flourIn.label.absSize[1] = 0.125; flourIn.label.textSize = {t!r}; "
    band = expected(0.45 - 2.5 * t / ASPECT, 0.70 - 0.6 * t, 0.36, 0.02 + 1.2 * t)
    cases = (("a row 1.5 times as wide as the text", "flourIn.absSize[1] = 0.1875", band),
             ("a wider row", "flourIn.absSize[1] = 0.1875 + 2^-20", expected(0.42, 0.70, 0.1875 + 2 ** -20, 0.02)),
             ("a row 6 text sizes high", "flourIn.absSize[2] = 6 / 64", band),
             ("a lower row", "flourIn.absSize[2] = 6 / 64 - 2^-20", expected(0.42, 0.70, 0.30, 6 / 64 - 2 ** -20)))
    for desc, extra, want in cases:
        lua = new_game()
        incoming(lua, extra=base + extra)
        check(same(rects(lua), want), f"INC-020 {desc}: {rects(lua)[:1]}, want {want[:1]}")


@test
def clipped_to_the_list():
    lua = new_game()
    # a clipping list from 0.705 up: the FLOUR row (0.70..0.72) is cut at the bottom
    incoming(lua, extra="local list = element(f.right, nil, 0.40, 0.705, 0.55, 0.10); list.clipping = true;"
                        " flourIn.parent = list")
    check(same(rects(lua), expected(0.42, 0.705, 0.30, 0.72 - 0.705)), f"INC-021 cut at the bottom: {rects(lua)[:1]}")
    lua = new_game()
    incoming(lua, extra="local list = element(f.right, nil, 0.40, 0.60, 0.55, 0.11); list.clipping = true;"
                        " flourIn.parent = list")
    check(same(rects(lua), expected(0.42, 0.70, 0.30, 0.60 + 0.11 - 0.70)), f"INC-021 cut at the top: {rects(lua)[:1]}")
    lua = new_game()
    # two levels up: the right panel clips too
    incoming(lua, extra="local list = element(f.right, nil, 0.40, 0.60, 0.55, 0.30); list.clipping = true;"
                        " flourIn.parent = list; f.right.clipping = true; f.right.absSize[2] = 0.615")
    check(same(rects(lua), expected(0.42, 0.70, 0.30, 0.10 + 0.615 - 0.70)),
          f"INC-021 every clipping element above counts: {rects(lua)[:1]}")
    # exact binary numbers: the row is 0.6875..0.71875, the list starts where it ends
    for desc, y in (("starts at the row's top", 0.71875), ("is above the row", 0.75)):
        lua = new_game()
        incoming(lua, extra="flourIn.absPosition[2] = 0.6875; flourIn.absSize[2] = 0.03125;"
                            f" flourIn.label.absPosition[2] = 0.6875; local list = element(f.right, nil, 0.40, {y}, 0.55, 0.1);"
                            " list.clipping = true; flourIn.parent = list")
        check(lua.eval("#rects") == 0, f"INC-021 the clipping list {desc}: nothing is drawn")
    lua = new_game()
    incoming(lua, extra="local list = element(f.right, nil, 0.40, 0.705, 0.55, 0.10); flourIn.parent = list")
    check(same(rects(lua), expected(0.42, 0.70, 0.30, 0.02)), "INC-021 an element that doesn't clip doesn't cut")
    lua = new_game()
    # the text clips itself, 0.01 high: its own clipping doesn't cut the row's highlight
    incoming(lua, extra="flourIn.label.clipping = true; flourIn.label.absSize[2] = 0.01")
    check(same(rects(lua), expected(0.42, 0.70, 0.30, 0.02)), f"INC-021 the text's own clipping doesn't cut: {rects(lua)[:1]}")


@test
def cut_sideways():
    # the FLOUR row is 0.42..0.72 wide (x), 0.70..0.72 high; a clipping list 0.60..0.90 high cuts it only sideways
    for desc, x, w, want in (("on the right", 0.40, 0.20, (0.42, 0.18)), ("on the left", 0.50, 0.45, (0.50, 0.22))):
        lua = new_game()
        incoming(lua, extra=f"local list = element(f.right, nil, {x}, 0.60, {w}, 0.30); list.clipping = true;"
                            " flourIn.parent = list")
        check(same(rects(lua), expected(want[0], 0.70, want[1], 0.02)),
              f"INC-024 cut by the clipping list {desc}: {rects(lua)[:1]}, want x {want[0]} w {want[1]}")
    lua = new_game()
    incoming(lua, extra="local list = element(f.right, nil, 0.75, 0.60, 0.20, 0.30); list.clipping = true;"
                        " flourIn.parent = list")
    check(lua.eval("#rects") == 0, f"INC-024 a clipping list right of the row leaves nothing: {rects(lua)[:1]}")
    # the band of INC-020 (row not wider than 1.5 texts) reaching past the screen's right and left edges
    band = "flourIn.absSize[1] = 0.1; "
    for desc, tx, extra in (("right", 0.80, ""), ("left", 0.01, "f.productsList = nil; ")):
        lua = new_game()
        incoming(lua, extra=band + extra + f"flourIn.label.absPosition[1] = {tx}")
        x0 = tx - 2.5 * T / ASPECT
        x1, x2 = max(x0, 0.0), min(x0 + 0.36, 1.0)
        check(same(rects(lua), expected(x1, 0.70 - 0.6 * T, x2 - x1, 0.02 + 1.2 * T)),
              f"INC-024 the band is cut at the screen's {desc} edge: {rects(lua)[:1]}, want x {x1} w {x2 - x1}")


@test
def cut_to_the_screen():
    # no clipping element; exact binary numbers: rows 0.03125 high, reaching over the screen's top or bottom
    for desc, y, want in (("top", 0.984375, (0.984375, 0.015625)), ("bottom", -0.015625, (0.0, 0.015625))):
        lua = new_game()
        incoming(lua, extra=f"flourIn.absPosition[2] = {y}; flourIn.absSize[2] = 0.03125; flourIn.label.absPosition[2] = {y}",
                 call="InputAlert.drawIncoming(f, point, nil)")
        check(same(rects(lua), expected(0.42, want[0], 0.30, want[1])), f"INC-021 cut at the screen's {desc}: {rects(lua)[:1]}")
