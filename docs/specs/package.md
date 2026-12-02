# Mod package (PKG)
What the mod ships, how its one script hooks into the game's Production Chains menu, and what it leaves alone. The
mod only reads the production's storage and draws on top of the menu: it changes nothing, sends nothing over the
network and binds no key.

## modDesc and docs
- **PKG-001** modDesc.xml (descVersion 116) has the English title "Input Alert", the author PropaineX, the icon
  `icon_InputAlert.dds` (a 512x512 DDS), supports multiplayer and loads one script, `scripts/InputAlertMenu.lua`; both
  files ship with the mod.
- **PKG-002** The thresholds in the script are 2 cycles (`InputAlert.LOW_CYCLES`), 10 cycles
  (`InputAlert.GOOD_CYCLES`) and 10% of capacity (`InputAlert.LOW_PERCENT` = 0.10), and the English and German
  descriptions and the README state exactly these: 10 or more cycles green, 2 to 10 yellow, under 2 red, highlighted
  at 10% of capacity or less.
- **PKG-003** The README's version badge and the "Changelog <version>" lines of the English and German descriptions
  name the version in modDesc.xml, and both descriptions link the source, https://github.com/DTM-Mods/FS25_InputAlert.
- **PKG-004** modDesc.xml declares no actions and no input bindings, and the script registers no action events: the
  mod adds no hotkeys.
- **PKG-005** The script calls no `pcall` or `xpcall` (the GIANTS TestRunner rejects them).
- **PKG-006** The mod zip passes the GIANTS TestRunner (0.9.24, as the README says) without errors. [manual]

## Hooks
- **PKG-010** When the script loads and the game's `InGameMenuProductionFrame` exists, the mod's draw is appended to
  the frame's `draw` (the game's own draw runs first, with the same frame) and a reset of the "already logged" flag
  (see RECIPE-051) is prepended to `onFrameOpen` (the game's own still runs, after it); the log says
  `[InputAlert] hooked the Production Chains menu` and nothing is warned.
- **PKG-011** Without `InGameMenuProductionFrame` the script warns
  `[InputAlert] InGameMenuProductionFrame not found, status boxes will not be shown` through the game's warning log,
  prints nothing else and loads without a script error.
- **PKG-012** Every log line the mod prints starts with `[InputAlert] `.
- **PKG-013** Each draw of the menu first highlights the incoming materials (see INC-001) and then draws the recipe
  status boxes (see RECIPE-010), on top of what the game drew.
- **PKG-014** The script adds one global, `InputAlert`, and nothing else.

## Read only
- **PKG-020** Drawing changes nothing: the production point, its productions, its storage and the menu's elements
  hold the same values after a draw, and the only storage functions the mod calls are `getFillLevel` and
  `getCapacity`.
- **PKG-021** The mod has no network traffic of its own: the script defines no event, writes no stream, uses no
  server or client connection and does not hook `ProductionPoint`.
- **PKG-022** In the running game, in single player and on a multiplayer client, the boxes and highlights match the
  storage levels the production shows, which the game itself syncs to every player. [manual]
