# F11-F13 status (2026-11-09)

## F11 Ages
- CMD: `noage.py` patched to read `namespaces` from EXTRA_AGE_JSON too, run on ports `claude/pack-v1-3-wave17` kubejs + DiaithirRPG `content/tech_ages.json` @851ef02: `no-age ids: 0 of 47200` (was 5,871 without the namespace patch, 5,989 at the audit).
- The audit's "324 conflicts" compares an Age letter in `tech_ages_data.js` with a tech name in `tech_items.json` (steel, alchemy, copper). Real Age-vs-Age conflicts between those two tables: 3 (musketmod:cartridge, casinodeco:glass_table, casinodeco:glass_coffee_table); the engine table already holds the `tech_ages_data.js` value for all 3. The engine table has 79 deliberate overrides of either source (e.g. energizedpower upgrade modules VII to VIII). Engine `content/tech_ages.json` is the single source; 0 invalid Age values.
- NOT DONE, UNTESTED: removing the 273 table ids that name no item. The universe is the wave15 jar snapshot; 934 to 1,274 table ids per table are absent from it inside known namespaces, many are generated variants, so absence here does not prove nonexistence.

## F12 Balance
- `AGE_BALANCE_MATRIX.csv` regenerated from the current progression graph (287 nodes: I 30, II 22, III 30, IV 31, V 32, VI 44, VII 52, VIII 24, RODOS 22; all within 50% of the I-VII median 31).
- Recipe counts per Age are not measured by `age_balance.py`. Thin cells (under half the row median, decor excluded): I 3, II 9, III 1, IV 1, V 8, VI 4, VII 7, VIII 13, RODOS 14. VIII and RODOS items, structures, textures and Library are still thin. Not at the band: F12 stays open.

## F13 Item roles
- CMD reproduces the audit: 17,850 items in no recipe, loot or trade; 2,164 strict orphans.
- 617 of them already had an ITEM_ROLES row. Added 601 rows (579 spawn eggs, 22 technical/UI items) under the assumed default that spawn eggs and technical items are admin/UI items, not survival items (UNTESTED, Marlon can reverse).
- 946 strict orphans remain with no role (`ITEM_ROLES_ORPHANS_OPEN.csv`): aerialhell 156, diaithirworldsys 79, eternal_starlight 65, the_backwoods 64, undergarden 63, morered 59, untamedwilds 49, alexscaves 46, 46 boss items. Each needs a real role from the mod's own source or a Java-drop LOG line. No invented rows. F13 and G67 stay open.

## F13 and G67 close (2026-12-23)
Measured on ports `origin/uxa1b2` jars plus kubejs, rule: no recipe, loot (beyond self-drop), trade, tag or script.
- Before: 55,952 items, 4,520 strict orphans, 81 boss items among them. The audit's 2,164 was counted on a smaller pack.
- After (2026-12-24, hand-judged): 2,241 strict orphans, all with a proof; 0 unexplained; 0 boss items. 2,220 recipes and 6 boss loot tables on ports branch `claude/item-roles-data`.
- Per id: `ITEM_ROLES_CLOSE.csv` (status `role` = given a recipe or loot; any other status = why it needs none; `unverified` = 97 audit ids not checked).
- Rerun: `jarset.py`, then `gen.py`, `index_add.py`, `validate.py` in `tools/item_roles/`.
- Judged items (fixed recipes, or no recipe and why) are in `tools/item_roles/overrides.py`; an id no rule or override handles stays OPEN and fails `validate.py`.
- Limits: proofs are static (class, lang or data), not game logs. Stand-in jar versions for aether_ii, forbidden_arcanus and six FTB mods. Undergarden, Nether Descent, Immersive Vehicles and ScalableLux not read. Boot UNTESTED. Aerial Hell ores do not generate yet, so recipes using their materials cannot be crafted until then.
- Ages: the checker reads each boss profile for trophy and egg Ages, treats `champion_token` as Age I (its first drop) and `boss_altar` as Age I; a rematch egg also costs an item of the boss Age.
