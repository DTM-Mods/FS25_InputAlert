"""Mod package (docs/specs/package.md, PKG): modDesc.xml and the docs, the hooks on the Production Chains menu, and
that the mod only reads and draws."""
import re
import xml.etree.ElementTree as ET

from harness import BREAD, INCOMING, ROOT, SCRIPT_REL, check, new_game, script_text, test

MODDESC = ET.parse(ROOT / "modDesc.xml").getroot()


@test
def moddesc_basics():
    check(MODDESC.findtext("title/en") == "Input Alert", "PKG-001 the English title is Input Alert")
    check(MODDESC.findtext("author") == "PropaineX", "PKG-001 the author is PropaineX")
    check(MODDESC.get("descVersion") == "116", f"PKG-001 descVersion 116: {MODDESC.get('descVersion')}")
    check(MODDESC.findtext("iconFilename") == "icon_InputAlert.dds", "PKG-001 the icon is icon_InputAlert.dds")
    head = (ROOT / "icon_InputAlert.dds").read_bytes()[:128]
    width, height = int.from_bytes(head[16:20], "little"), int.from_bytes(head[12:16], "little")
    check(head[:4] == b"DDS " and (width, height) == (512, 512), f"PKG-001 the icon is a 512x512 DDS: {head[:4]} {width}x{height}")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer is supported")
    files = [f.get("filename") for f in MODDESC.find("extraSourceFiles")]
    check(files == [SCRIPT_REL], f"PKG-001 one script, {SCRIPT_REL}: {files}")
    ignored = (ROOT / ".modignore").read_text(encoding="utf-8").split()
    for rel in files + [MODDESC.findtext("iconFilename")]:
        check((ROOT / rel).is_file(), f"PKG-001 {rel} is in the repository")
        check(not any(rel == p or rel.startswith(p.rstrip("/") + "/") for p in ignored if not p.startswith("#")),
              f"PKG-001 {rel} is not left out of the zip by .modignore")


@test
def docs_state_the_thresholds_of_the_script():
    lua = new_game()
    low, good, pct = lua.eval("InputAlert.LOW_CYCLES"), lua.eval("InputAlert.GOOD_CYCLES"), lua.eval("InputAlert.LOW_PERCENT")
    check((low, good, pct) == (2, 10, 0.10), f"PKG-002 the script's thresholds are 2, 10 and 0.10: {(low, good, pct)}")
    p = round(pct * 100)
    en = MODDESC.findtext("description/en")
    for text in (f"({good} or more production cycles)", f"({low} to {good} cycles)", f"(under {low} cycles)",
                 f"at {p}% of its capacity or less", f"materials at {p}% or less"):
        check(text in en, f"PKG-002 the English description says {text}")
    de = MODDESC.findtext("description/de")
    for text in (f"({good} oder mehr Produktionszyklen)", f"({low} bis {good} Zyklen)", f"(unter {low} Zyklen)",
                 f"mit {p} % seiner Kapazität oder weniger", f"Materialien mit {p} % oder weniger"):
        check(text in de, f"PKG-002 the German description says {text}")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for text in (f"**{p}% of its capacity or less**", f"({good} or more production cycles)", f"({low} to {good} cycles)",
                 f"(under {low} cycles)", f"`InputAlert.LOW_CYCLES` ({low})", f"`InputAlert.GOOD_CYCLES` ({good})",
                 f"`InputAlert.LOW_PERCENT` ({pct:.2f})"):
        check(text in readme, f"PKG-002 the README says {text}")


@test
def docs_name_the_moddesc_version():
    version = MODDESC.findtext("version")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    check(f"badge/version-{version}-" in readme and f'alt="Version {version}"' in readme,
          f"PKG-003 the README's version badge says {version}")
    for lang in ("en", "de"):
        found = re.findall(r"Changelog (\S+):", MODDESC.findtext(f"description/{lang}"))
        check(found == [version], f"PKG-003 the {lang} description's changelog is for {version}: {found}")
        check("https://github.com/DTM-Mods/FS25_InputAlert" in MODDESC.findtext(f"description/{lang}"),
              f"PKG-003 the {lang} description links the source")


@test
def no_hotkeys():
    check(MODDESC.find("actions") is None and MODDESC.find("inputBinding") is None,
          "PKG-004 modDesc.xml declares no actions and no input bindings")
    code = script_text()
    for word in ("ActionEvent", "registerActionEvents", "g_inputBinding", "InputAction"):
        check(word not in code, f"PKG-004 the script uses no {word}")


@test
def no_pcall():
    code = script_text()
    check(re.search(r"\bx?pcall\b", code) is None, "PKG-005 the script calls no pcall or xpcall")


@test
def appended_draw_runs_after_the_games_own():
    lua = new_game()
    lua.execute(BREAD + "f = breadFrame({}); reset(); InGameMenuProductionFrame.draw(f)")
    check(lua.eval("rectsAtGameDraw") == 0 and lua.eval("boxes()") == 2,
          "PKG-010 the game's own draw runs first, then the mod draws its boxes")
    check(lua.eval("drawnFrame == f"), "PKG-010 the game's own draw gets the same frame")


@test
def prepended_reset_runs_before_the_games_own_open():
    lua = new_game()
    lua.execute("InputAlert.loggedNoRows = true; InGameMenuProductionFrame.onFrameOpen({})")
    check(lua.eval("loggedAtOpen") is False and lua.eval("opened") == 1,
          "PKG-010 the flag is reset before the game's own onFrameOpen runs, and that still runs")
    check(lua.eval("#warnings") == 0 and lua.eval("#logs") == 1, "PKG-010 one log line, no warning")


@test
def without_the_menu_class_only_the_warning():
    lua = new_game(with_menu=False)
    check(lua.eval("warnings[1]") == "[InputAlert] InGameMenuProductionFrame not found, status boxes will not be shown",
          f"PKG-011 the warning text: {lua.eval('warnings[1]')}")
    check(lua.eval("#warnings") == 1 and lua.eval("#logs") == 0, "PKG-011 one warning and no other log line")
    check(lua.eval("InGameMenuProductionFrame") is None, "PKG-011 nothing is hooked")
    check(lua.eval("type(InputAlert.draw)") == "function", "PKG-011 the rest of the script loaded")


@test
def every_log_line_has_the_prefix():
    lua = new_game()
    # no heading, then (menu opened again) a heading but no rows: every kind of log line the mod prints
    lua.execute(BREAD + "f = breadFrame({}); f.heading.text = 'REZEPT'; InputAlert.drawRecipe(f);"
                " InGameMenuProductionFrame.onFrameOpen(f); f = breadFrame({}); flourRow.label.text = 'MEHL';"
                " sugarRow.label.text = 'ZUCKER'; InputAlert.drawRecipe(f)")
    logs = [lua.eval(f"logs[{i}]") for i in range(1, lua.eval("#logs") + 1)]
    check(len(logs) >= 6, f"PKG-012 the hook, heading, rows, titles and texts were logged: {logs}")
    check(all(line.startswith("[InputAlert] ") for line in logs), f"PKG-012 every line starts with [InputAlert]: {logs}")


@test
def highlights_are_drawn_before_the_boxes():
    lua = new_game()
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 0}); reset(); InputAlert.draw(f)")
    kinds = lua.eval("function() local k = {} for i, r in ipairs(rects) do"
                     " k[i] = isHighlight(r) and 'h' or (isFrame(r) and 'b' or '-') end return table.concat(k) end")()
    check(kinds.count("h") == 2 and kinds.count("b") == 2, f"PKG-013 two highlights and two boxes: {kinds}")
    check(kinds.rindex("h") < kinds.index("b"), f"PKG-013 every highlight is drawn before the first box: {kinds}")


@test
def one_global():
    lua = new_game(setup="globalsBefore = {}; for k in pairs(_G) do globalsBefore[k] = true end; globalsBefore.globalsBefore = true")
    # every path of the script: hook, highlight, boxes, both log kinds
    lua.execute(INCOMING + "f = incomingFrame({[1] = 0, [2] = 50}); InGameMenuProductionFrame.draw(f);"
                " f.heading.text = 'REZEPT'; InputAlert.draw(f); InGameMenuProductionFrame.onFrameOpen(f);"
                " f = breadFrame({}); flourRow.label.text = 'MEHL'; sugarRow.label.text = 'ZUCKER'; InputAlert.draw(f)")
    added = lua.eval("function() local t = {} for k in pairs(_G) do if not globalsBefore[k] then t[#t + 1] = tostring(k) end end"
                     " table.sort(t) return table.concat(t, ',') end")()
    test_names = {"bread", "point", "frame", "flourRow", "sugarRow", "f", "flourIn", "sugarIn", "breadFrame",
                  "incomingFrame", "drawn", "opened", "drawnFrame", "rectsAtGameDraw", "loggedAtOpen"}
    check([k for k in added.split(",") if k not in test_names] == ["InputAlert"],
          f"PKG-014 the script adds only the global InputAlert: {added}")


DUMP = r"""
function dump(v, seen)
    if type(v) ~= "table" then return tostring(v) end
    seen = seen or {}
    if seen[v] then return "<seen>" end
    seen[v] = true
    local keys = {}
    for k in pairs(v) do if k ~= "parent" then keys[#keys + 1] = k end end
    table.sort(keys, function(a, b) return tostring(a) < tostring(b) end)
    local out = {}
    for _, k in ipairs(keys) do out[#out + 1] = tostring(k) .. "=" .. dump(v[k], seen) end
    return "{" .. table.concat(out, ",") .. "}"
end
function levels() local t = {} for i = 1, 3 do t[i] = tostring(point.storage:getFillLevel(i)) .. "/" .. tostring(point.storage:getCapacity(i)) end return table.concat(t, ",") end
"""


@test
def drawing_changes_nothing():
    lua = new_game()
    lua.execute(INCOMING + DUMP + "f = incomingFrame({[1] = 0, [2] = 50}); "
                "before = dump(point) .. dump(f) .. levels(); storageUsed = {}")
    lua.execute("InGameMenuProductionFrame.draw(f); InGameMenuProductionFrame.draw(f)")
    check(lua.eval("highlights()") > 0 and lua.eval("boxes()") > 0, "PKG-020 the draw did draw")
    check(lua.eval("before == dump(point) .. dump(f) .. levels()"),
          "PKG-020 the production point, its productions, storage and the menu's elements are unchanged")
    used = lua.eval("function() local t = {} for k in pairs(storageUsed) do t[#t + 1] = k end table.sort(t) return table.concat(t, ',') end")()
    check(used == "getCapacity,getFillLevel", f"PKG-020 only getFillLevel and getCapacity are called on the storage: {used}")


@test
def no_network_traffic():
    code = script_text()
    for word in ("Event", "stream", "g_server", "g_client", "connection", "Connection"):
        check(word not in code, f"PKG-021 the script has no {word!r}: no event, stream or connection")
    # the class itself, not the menu's field selectedProductionPoint
    check(re.search(r"(?<![\w.])ProductionPoint\b", code) is None, "PKG-021 the script does not touch ProductionPoint")
