# Incoming materials highlight (INC)
In the INCOMING MATERIALS list at the top of the menu's right panel, every material that a switched-on product
needs and that is at 10% of its capacity or less gets a soft red highlight over its row, whatever product is
selected. Only storage rows (the ones showing `level / capacity`) right of the PRODUCTS list and above the recipe
heading are highlighted.

## Which materials
- **INC-001** The materials are the inputs of the production point's switched-on products (`activeProductions`), by
  fill type title; a material that only switched-off products use is never highlighted, and an unknown fill type or
  one with an empty title is skipped. With no material, nothing is drawn.
- **INC-002** A material is low when its fill level in the production point's storage divided by its capacity there
  is at most `InputAlert.LOW_PERCENT` (0.10): of 1,000 l, 100 l is low and 101 l is not. The limit is read at every
  draw, so changing it moves it.
- **INC-003** A capacity of 0 or less or none, no storage, or a storage without `getFillLevel` or `getCapacity` is
  never low; no fill level counts as 0.
- **INC-004** The production point is the one the menu reports with the selected product, otherwise the menu's
  `selectedProductionPoint`; without either nothing is highlighted. A product doesn't have to be selected.
- **INC-005** When the materials of several fill types share a title, each of them is checked: a row with that title
  counts as low when any of them is low.

## Which rows
- **INC-010** A row is highlighted when one of its visible text elements (with a text size and a position), trimmed
  and in upper case, is exactly a low material's title (`FLOUR`, ` Flour `; not `10x FLOUR`).
- **INC-011** Only texts above the recipe heading of the selected product (their bottom higher than the heading's
  top) count; with no product selected or no heading found there is no such limit.
- **INC-012** When the menu has a PRODUCTS list, only texts starting at or right of its right edge count: nothing over
  or left of it is highlighted.
- **INC-013** Only storage rows count: another text in the same row shows a digit, then a slash, then a digit
  (`0 / 1,000 l`). A product in the PRODUCTS list with the same name, or a row reading `empty`, is not highlighted.

## The highlight
- **INC-020** The highlight covers the text's row (its parent) when the row is more than 1.5 times as wide as the
  text and less than 6 text sizes high; otherwise it is a band 0.36 wide starting 2.5 text sizes (divided by the
  aspect ratio) left of the text, from 0.6 text sizes under the text to 0.6 text sizes over it.
- **INC-021** The highlight is cut to the screen (y from 0 to 1) and to the vertical clipping area of every clipping
  element above the text (its parents, not the text itself); nothing is drawn when nothing of it is left.
- **INC-024** The highlight is also cut sideways: to the screen (x from 0 to 1) and to the horizontal clipping
  area of the same clipping elements, so the band of INC-020 never reaches past a clipping list's left or right
  edge; nothing is drawn when nothing of it is left. The outline follows the cut edges.
- **INC-022** It is a soft red fill (0.92, 0.35, 0.31, alpha 0.35) with an outline (0.94, 0.43, 0.39, alpha 0.80)
  0.0015 thick at the top and bottom and 0.0015 divided by the aspect ratio at the sides.
- **INC-023** In the running game the highlight lies over the INCOMING MATERIALS row and its text stays readable.
  [manual]
