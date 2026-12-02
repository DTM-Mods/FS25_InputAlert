# Specs

What Input Alert must do, as numbered requirements. The offline tests in `tests/` name the IDs they check
(`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**INC-012**~~ Retired in 1.2.0.0, replaced by INC-031.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [recipe.md](recipe.md) | Status boxes on the recipe inputs of the selected product: stock state, heading and rows, the box, the log | `RECIPE-` |
| [incoming.md](incoming.md) | Soft red highlight of low materials in the INCOMING MATERIALS list | `INC-` |
| [package.md](package.md) | modDesc and docs, the hooks on the Production Chains menu, read only | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, gray; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
