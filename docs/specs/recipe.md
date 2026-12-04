# Recipe status boxes (RECIPE)
In the game's Production Chains menu, every input in the recipe of the selected product gets a small status box to
the left of its icon: a green check mark, a yellow plus or a red X, by how many production cycles the stock in storage
lasts. The menu's own code is not public, so the mod finds the "RECIPE: <name>" heading and the rows under it by
their text and position.

## Stock state
- **RECIPE-001** An input's stock lasts (fill level of its fill type in the production point's storage) / (the
  input's amount per cycle) cycles. Under `InputAlert.LOW_CYCLES` (2) cycles it is low (red X), from 2 to under
  `InputAlert.GOOD_CYCLES` (10) it is okay (yellow plus), from 10 cycles on it is plenty (green check mark): with 10 per
  cycle, 19 in storage is low, 20 and 99 are okay, 100 is plenty.
- **RECIPE-002** An input whose amount per cycle is 0, below 0 or missing counts as plenty.
- **RECIPE-003** A production point without a storage, a storage without `getFillLevel`, or no fill level counts as
  0 in stock, so the input is low (unless RECIPE-002 applies).
- **RECIPE-004** The limits are read from `InputAlert.LOW_CYCLES` and `InputAlert.GOOD_CYCLES` at every draw, so
  changing them moves the limits.

## Selected product
- **RECIPE-010** Boxes are drawn only for the product the menu reports as selected (`getSelectedProduction`, which
  gives the production and its production point). With no such function, no selected production, no production
  point or a production without an inputs list, no box is drawn and nothing is logged.
- **RECIPE-011** An input whose fill type is unknown or has an empty title is skipped; when no input is left, no box
  is drawn and nothing is logged.

## Recipe heading
- **RECIPE-020** The recipe heading is the first visible text element (one with a text size), walking the menu's
  elements depth first (an element, then everything inside it, then its next sibling), that has a colon in it, ends
  with the production's name (upper and lower case alike) and is longer than the name: `RECIPE: BREAD`,
  `Rezept: Bread`. A text without a colon, a hidden one, one without a text size, one ending in another name or one
  that is only the name is not the heading.
- **RECIPE-021** A production without a name has no heading.
- **RECIPE-022** Without a heading no box is drawn and the log says
  `[InputAlert] could not find the recipe heading for '<name>'; status boxes not shown`, once until the menu is
  opened again (see RECIPE-051).
- **RECIPE-023** A production without a name (none, an empty one or one that is not text) is named `(no name)`
  in the log line of RECIPE-022 (`... heading for '(no name)'; ...`), never `nil` or an empty name.

## Recipe rows
- **RECIPE-030** Only visible texts entirely under the heading (their top at most 0.001 above the heading's bottom)
  that start at most 0.01 left of the heading are recipe rows; the heading itself, the INCOMING MATERIALS list above
  it and the PRODUCTS list to its left get no box.
- **RECIPE-031** A row belongs to an input when its text, in upper case and without trailing spaces, ends with the
  input's fill type title and what comes before the title has no letter A to Z other than X (every X there is taken
  for the amount's x): `10x FLOUR`, `10 x Flour`, `10X flour`, `400× Flour`, `FLOUR`, `  10x Flour  ` and
  `XX FLOUR` match the input Flour; `RYE FLOUR`, `MEHL` and `FLOUR 10x` don't. Only A to Z are letters here,
  whatever the C library's locale says: under a code page like cp1252, where the first byte of `×` is a letter,
  `400× Flour` still matches.
- **RECIPE-032** Each input gets one box, on its left-most row (an output of the same fill type further right gets
  none); of rows less than 0.001 apart, the first one found keeps the box.
- **RECIPE-033** A row whose box would not fit entirely inside the vertical clipping area of every clipping element
  above it (a scrolled list; its parents, not the text itself) and inside the screen (y from 0 to 1) gets no box.
- **RECIPE-034** Inputs whose fill types share a title (two fill types both called Flour) are all checked: their
  rows can't be told apart, so the title gets as many boxes as it has inputs, on its left-most row (RECIPE-032) and
  the next rows found in the same column (less than 0.001 from it) on other lines, and every one of those boxes
  shows the worst state of those inputs (low before okay before plenty): a low input is never shown as fine.

## The box
- **RECIPE-040** The box is 1.15 times the row's text size high and, on screen, as wide (height divided by
  `g_screenAspectRatio`), centered vertically on the row's text.
- **RECIPE-041** The box's right edge sits 0.35 text sizes (divided by the aspect ratio) left of the row's icon: the
  left-most visible sibling of the text that has no text, lies left of it, overlaps it vertically and is more than 0
  and less than 0.1 wide. Without such an icon, the icon's left edge is taken as 1.6 text sizes (divided by the
  aspect ratio) left of the text.
- **RECIPE-042** The box is a gray frame (0.43, 0.43, 0.43) filled dark (0.27, 0.28, 0.27); the frame is 8% of the
  box height thick (divided by the aspect ratio at the sides).
- **RECIPE-043** The mark in the box is two strokes of 11 evenly spaced squares, each 14% of the box height high
  (divided by the aspect ratio for the width). In box coordinates (0 to 1 from the bottom left): plenty is a green
  (0.55, 0.75, 0.12) check mark from (0.22, 0.52) to (0.42, 0.28) to (0.80, 0.76); okay is a yellow (0.92, 0.70, 0.16) plus
  from (0.50, 0.22) to (0.50, 0.78) and from (0.22, 0.50) to (0.78, 0.50); low is a red (0.88, 0.20, 0.20) X from
  (0.25, 0.25) to (0.75, 0.75) and from (0.25, 0.75) to (0.75, 0.25).
- **RECIPE-044** In the running game the boxes sit just left of the recipe icons without covering the text, and the
  marks read as a check mark, a plus and an X. [manual]
- **RECIPE-045** In the running game with English texts, every recipe input of base game, map and mod productions
  gets its box. [manual]

## Log
- **RECIPE-050** When the heading is found but no row belongs to an input, no box is drawn and the log says
  `[InputAlert] no recipe rows found for '<name>'; status boxes not shown`, then
  `[InputAlert]   input title: '<TITLE>'` for each input, then
  `[InputAlert]   text below heading: '<text>' x=<x with 3 decimals> bytes=<its first 8 bytes>` (the bytes as decimal
  numbers joined by commas) for the first 20 visible, non-empty texts (with or without a text size; one without a
  height counts as 0 high), depth first, whose top is at most 0.001 above the heading's bottom, wherever they are
  left or right (the x limit of RECIPE-030 doesn't apply here).
- **RECIPE-051** RECIPE-022 and RECIPE-050 share one flag: once either has logged, neither logs again until the menu
  is opened again (see PKG-010). Rows that are found but clipped (RECIPE-033) don't count as "no rows".
