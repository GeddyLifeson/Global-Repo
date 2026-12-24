# noloot.py: blocks in our jars with a blockstate and no loot table. Says why each has none, and writes the tables that were missing.
# PYTHONPATH=. if started through low.py.
# python noloot.py audit jarset.json <pack>/kubejs            exits 1 when a block is neither explained nor on the UNDECIDED list
# python noloot.py gen jarset.json <pack>/kubejs <Create Fly clone> <BetterNether clone>
# Upstream files copied: ZurrTum/Create-Fly branch 26.1 (CC0, Create code MIT) and quiqueck/BetterNether release/26.1 (MIT).
# Every other table is written here; nothing else is copied.
import collections, json, os, re, sys
import blockprops, measure, partb_scan

# another branch writes the data of these
OTHERS = ('diaithircropgenes', 'diaithirforcefield', 'diaithirstoragenet', 'diaithirupgrades', 'diaithirworldsys', 'stellaris')
CREATE_TABLES = 'src/main/resources/data/create/loot_table/blocks'
BN_TABLES = 'src/main/generated/data/betternether/loot_table/blocks'

# blocks that could lose or duplicate items and cannot be decided from the files: {id: why}
UNDECIDED = {}

# (namespace, path regex, table kind); 'pot:<id>' is a flower pot holding that item, 'keep:<component>' copies it off the block entity
TABLE = [
    ('betternether', r'(?!.*wall).*_hanging_sign|roof_tile_(cincinnasite|nether_bricks)|egg_plant|(gray|red)_mold', 'upstream'),
    ('betternether', r'cincinnasite_bars|(blue_obsidian|obsidian|quartz)_glass_pane|quartz_glass_framed_pane(_\w+)?', 'upstream'),
    ('alexscaves', r'enigmatic_engine|gobthumper', 'self'),
    ('alexscaves', r'potted_thornwood_sapling', 'pot:alexscaves:thornwood_sapling'),
    ('chronodawn', r'potted_(\w+)', r'pot:chronodawn:\1'),
    ('chronodawn', r'unstable_fungus', 'self'),
    ('ecologics', r'sappy_maple_log', 'self'),
    ('enderio_endergy', r'\w+_block', 'self'),
    ('extendedcrafting', r'frame', 'self'),
    ('immersive_pillagers', r'reinforced_chest', 'keep:minecraft:custom_name'),
    ('integratedterminals', r'chorus_glass', 'silk'),
    ('integratedterminals', r'menril_glass', 'self'),
    ('millager', r'potted_rose', 'pot:millager:rose'),
    ('mysticalagriculture', r'soul_glass', 'silk'),
    ('storagedrawers', r'keybutton_(drawer|quantify|concealment)', 'self'),
    ('structurize', r'block(fluid|solid)?substitution', 'self'),
    ('structurize', r'blocktagsubstitution', 'keep:structurize:captured_block'),
    ('untamedwilds', r'block_(lard|pearl)', 'self'),
]

# (namespace, path regex, evidence class, what was read, 'Class' or 'Class.method' that must exist in our jars)
# The first matching row wins.
NONE = [
    ('actuallyadditions', r'.*_oil', 'fluid', 'fluid registered by InitFluids', 'InitFluids'),
    ('advanced_ae', r'quantum_infusion_block', 'not-registered', 'no class names the id', None),
    ('aerialhell', r'aerial_hell_portal', 'no-drop', 'portal block from realms/aerialhell.json, like the nether portal', 'RealmPortalBlock'),
    ('alexscaves', r'acid|purple_soda', 'fluid', 'LiquidBlock, noLootTable', 'AcidBlock'),
    ('alexscaves', r'ambersol_light', 'no-drop', 'noLootTable', 'AmbersolLightBlock'),
    ('alexscaves', r'.*_wall_hanging_sign', 'reuses-loot', 'dropsLike the standing block', None),
    ('alexscaves', r'cave_painting_(friendship|hunt)', 'not-registered', 'item and blockstate only; no class names the id', None),
    ('apothic_enchanting', r'.*', 'not-registered', 'no class registers these ids', None),
    ('bclib', r'test_.*', 'not-registered', 'no class names the id', None),
    ('betternether', r'.*_wall(_hanging)?_sign', 'reuses-loot', 'overrideLootTable of the standing sign', 'BehaviourBuilders.createWallSign'),
    ('betternether', r'.*_door', 'code-drop', 'returns itself for the lower half only', 'BaseDoorBlock.getDrops'),
    ('betternether', r'chest_of_drawers', 'code-drop', 'returns itself and its contents', 'BlockChestOfDrawers.getDrops'),
    ('betternether', r'bone_(block|tile)', 'code-drop', 'returns itself', 'BNBoneBlock.getDrops'),
    ('betternether', r'agave', 'code-drop', 'own getDrops', 'BlockAgave.getDrops'),
    ('betternether', r'barrel_cactus', 'code-drop', 'own getDrops', 'BlockBarrelCactus.getDrops'),
    ('betternether', r'cincinnasite_anvil', 'code-drop', 'returns itself with the right tool', 'BlockCincinnasiteAnvil.getDrops'),
    ('betternether', r'jellyfish_mushroom', 'code-drop', 'own getDrops', 'BlockJellyfishMushroom.getDrops'),
    ('betternether', r'lucis_mushroom', 'code-drop', 'own getDrops', 'BlockLucisMushroom.getDrops'),
    ('betternether', r'potted_plant', 'code-drop', 'own getDrops', 'BlockPottedPlant.getDrops'),
    ('betternether', r'soul_lily', 'code-drop', 'own getDrops', 'BlockSoulLily.getDrops'),
    ('betternether', r'stalagnate_bowl', 'code-drop', 'own getDrops', 'BlockStalagnateBowl.getDrops'),
    ('betternether', r'anchor_tree_vine', 'no-drop', 'setDropItself(false) and upstream has no table', 'BlockAnchorTreeVine'),
    ('betternether', r'common_.*|black_quartz_stained_glass|quartz_stained_glass_pane|nether_brick_tile_slab_double'
                     r'|stalactite|stalagnate_(middle|seed_bottom)|stripped_wood_mushroom_fir',
     'not-registered', 'no lang entry, no registration, no upstream table', None),
    ('betternether', r'.*', 'code-drop', 'BlockBase.getDrops returns the block itself (dropItself is never cleared for it)', 'BlockBase.getDrops'),
    ('buildinggadgets2', r'.*', 'not-registered', 'no class names the id', None),
    ('chisel', r'wall_torch_\d+', 'not-registered', 'model names only; no class registers these ids', None),
    ('chronodawn', r'boss_room_boundary_marker|chrono_dawn_portal', 'no-drop', 'noLootTable', None),
    ('chronodawn', r'decorative_water', 'fluid', 'LiquidBlock', 'DecorativeWaterBlock'),
    ('chronodawn', r'temporal_particle_emitter', 'upstream-none', 'invisible air-like emitter; upstream has no table', 'TemporalParticleEmitterBlock'),
    ('chronodawn', r'boss_room_door|entropy_crypt_trapdoor|reversing_time_sandstone', 'upstream-none',
     'dungeon block with no recipe; upstream has no table', None),
    ('create', r'chocolate|honey', 'fluid', 'fluid registered by AllFluids', 'AllFluids'),
    ('create', r'crushing_wheel_controller', 'no-drop', 'noLootTable', None),
    ('create', r'copycat_(bars|base)|fake_track|minecart_anchor|pulley_magnet|rope|steam_whistle_extension|water_wheel_structure',
     'upstream-air', 'Create generates an explicit empty table', None),
    ('diaithirelevators', r'cabin_plate', 'no-drop', 'noLootTable', 'PlateBlock'),
    ('dimdoors', r'silver_ancient_fabric', 'not-registered', 'no dye colour is called silver', None),
    ('dimdoors', r'.*ancient_fabric', 'unbreakable', 'strength -1', 'AncientFabricBlock'),
    ('dimdoors', r'detached_rift|dimensional_portal|limbo_air', 'no-drop', 'noLootTable', None),
    ('dimdoors', r'eternal_fluid|leak', 'fluid', 'LiquidBlock', None),
    ('dimdoors', r'(decayed|unfolded|unravelled|unwarped)_block', 'upstream-none', 'decay result with no item; upstream has no table', 'UnravelledFabricBlock'),
    ('dimdoors', r'stone_player', 'no-item', 'statue block without an item', None),
    ('dimdoors', r'silver_fabric|chaos_dimensional_door|dungeon_door|wood_dimensional_trapdoor', 'not-registered', 'no class names the id', None),
    ('easy_npc', r'.*_spawner', 'upstream-none', 'admin spawner, like the vanilla spawner; upstream has no table', 'EasyNPCSpawnerBlock'),
    ('enderio', r'cold_fire', 'no-drop', 'fire, noLootTable', 'ColdFireBlock'),
    ('enderio', r'conduit', 'code-drop', 'noLootTable; conduits are popped by code', 'ConduitBundleBlock.onDestroyedByPlayer'),
    ('enderio', r'wall_enderman_head', 'reuses-loot', 'overrideLootTable of the floor head', 'WallEnderSkullBlock'),
    ('enderio', r'.*', 'fluid', 'fluid registered by EIOFluids', 'EIOFluids'),
    ('endrem', r'ancient_portal_frame', 'no-drop', 'noLootTable', 'AncientPortalFrame'),
    ('energizedpower', r'creative_.*', 'no-drop', 'noLootTable', None),
    ('energizedpower', r'dirty_water|liquid_xp', 'fluid', 'LiquidBlock', 'EPFluids'),
    ('epitaphs', r'grave', 'code-drop', 'returns its own contents', 'GraveBlock.getDrops'),
    ('eternal_starlight', r'.*_wall_fan', 'reuses-loot', 'overrideLootTable of the floor fan', 'CoralWallFanBlock'),
    ('eternal_starlight', r'ether', 'fluid', 'LiquidBlock', None),
    ('evilcraft', r'blood|poison', 'fluid', 'LiquidBlock', 'BlockFluidBlood'),
    ('evilcraft', r'blood_stain|invisible_redstone|spirit_portal', 'upstream-none', 'stain, air-like signal and portal; upstream has no table', 'BlockBloodStain'),
    ('extendedae', r'ex_emc_interface', 'not-registered', 'no class names the id', None),
    ('farmersdelight', r'.*wall_.*sign', 'reuses-loot', 'overrideLootTable of the standing sign', 'WallCanvasSignBlock'),
    ('golemdungeons', r'golem_spawner', 'no-drop', 'noLootTable', None),
    ('graveyard', r'altar(_center|_corner|_side)?', 'no-drop', 'noLootTable', 'AltarParticleBlock'),
    ('graveyard', r'lore_book', 'code-drop', 'returns its diary page', 'LoreBookBlock.getDrops'),
    ('graveyard', r'tg_.*', 'reuses-loot', 'overrideLootTable of the vanilla block', 'TGStoneBlock'),
    ('homeostatic', r'purified_water_fluid', 'fluid', 'water block', 'HomeostaticBlocks'),
    ('horsepowered', r'creative_battery', 'no-drop', 'noLootTable', 'BlockCreativeBattery'),
    ('horsepowered', r'filler', 'code-drop', 'second cell of a machine; breaking it breaks the machine block', 'BlockFiller.playerWillDestroy'),
    ('horsepowered', r'seed_oil', 'fluid', 'LiquidBlock', 'FlammableLiquidBlock'),
    ('integratedcrafting', r'part_.*', 'not-registered', 'a cable part, not a block', None),
    ('integrateddynamics', r'part_.*', 'not-registered', 'a cable part, not a block', None),
    ('integratedterminals', r'part_.*', 'not-registered', 'a cable part, not a block', None),
    ('integratedtunnels', r'part_.*', 'not-registered', 'a cable part, not a block', None),
    ('integrateddynamics', r'cable', 'code-drop', 'the cable and parts are popped by code', 'BlockCable.onDestroyedByPlayer'),
    ('integrateddynamics', r'invisible_light', 'upstream-none', 'light made by a part; upstream has no table', 'BlockInvisibleLight'),
    ('integrateddynamics', r'block_.*', 'fluid', 'LiquidBlock', 'BlockFluidMenrilResin'),
    ('justdirethings', r'.*_fluid_block', 'fluid', 'LiquidBlock, noLootTable', 'XPFluidBlock'),
    ('laserbridges', r'laser_(block|fence)_powered', 'no-item', 'the beam made by an emitter', 'LaserBridgeBlock'),
    ('lootr', r'inventory|item_frame(_open)?', 'not-registered', 'render models; no class registers these blocks', None),
    ('mca', r'infernal_flame', 'no-drop', 'ofFullCopy of soul fire, which copies its empty loot', 'InfernalFlameBlock'),
    ('mcjtylib', r'multipart', 'not-registered', 'no class registers this block', None),
    ('mcwdoors', r'cherry_waffle_door', 'not-registered', 'BlockInit has no cherry waffle door', None),
    ('mcwdoors', r'garage_.*|.*portcullis', 'code-drop', 'breaking the top part pops the item; the parts below are made free by closing the door',
     'GarageDoor.playerWillDestroy'),
    ('mekanism', r'bounding_block', 'code-drop', 'part of a large machine; breaking it breaks the main block', 'BlockBounding.onDestroyedByPlayer'),
    ('mekanism', r'advanced_bounding_block', 'not-registered', 'no class names the id', None),
    ('mekanism', r'.*', 'fluid', 'fluid block of MekanismFluids', 'MekanismFluids'),
    ('mekanismgenerators', r'superheating_element', 'not-registered', 'the block is mekanism:superheating_element, which has its table', None),
    ('mekanismgenerators', r'.*', 'fluid', 'fluid block of GeneratorsFluids', 'GeneratorsFluids'),
    ('millager', r'fake_(iron_block|carved_pumpkin)', 'no-item', 'trap disguise without an item; upstream has no table', None),
    ('millager', r'(illager|villager)_wall_head', 'reuses-loot', 'overrideLootTable of the floor head', None),
    ('millager', r'timed_fire', 'no-item', 'fire block', 'TimedFireBlock'),
    ('morered', r'airfoil', 'no-drop', 'noLootTable', 'AirFoilBlock'),
    ('morered', r'osmosis_slime', 'no-item', 'slime made by the osmosis filter', 'OsmosisSlimeBlock'),
    ('mutantmonsters', r'.*_wall_skull', 'reuses-loot', 'overrideLootTable of the floor skull', 'WallSkullWithItemComponentsBlock'),
    ('mysticalagradditions', r'molten_.*', 'fluid', 'LiquidBlock', 'BaseLiquidBlock'),
    ('mysticalagriculture', r'mystical_(flower|mob|resource)_crop', 'not-registered', 'model parents of the crops', None),
    ('mysticalagriculture', r'inferium_crop', 'code-drop', 'own getDrops, no table read', 'InferiumCropBlock.getDrops'),
    ('mysticalagriculture', r'.*_crop', 'code-drop', 'own getDrops, no table read; a table would add nothing', 'MysticalCropBlock.getDrops'),
    ('occultism', r'chalk_glyph_.*', 'no-drop', 'registered with LootTableType.EMPTY', 'ChalkGlyphBlock'),
    ('occultism', r'otherglass', 'no-item', 'glass block without an item', None),
    ('occultism', r'lighted_air|spirit_fire', 'no-drop', 'noLootTable', None),
    ('occultism', r'.*_wall(_hanging)?_sign', 'reuses-loot', 'overrideLootTable of the standing sign', 'OtherWallSignBlock'),
    ('paradise_lost', r'blue_portal', 'no-drop', 'portal', 'ParadiseLostPortalBlock'),
    ('paradise_lost', r'cherine_wall_torch', 'reuses-loot', 'overrideLootTable of the floor torch', 'CherineWallTorchBlock'),
    ('paradise_lost', r'palace_door(_extension)?', 'no-drop', 'ofFullCopy of bedrock, which copies its empty loot', 'PalaceDoorBlock'),
    ('paradise_lost', r'surtrum_air', 'no-item', 'smoke puff that stands in air', 'PoofBlock'),
    ('paradise_lost', r'suspicious_dirt', 'upstream-none', 'brushable block, like suspicious sand; upstream has no table', 'BrushableBlock'),
    ('pneumaticcraft', r'drone_redstone_emitter|kerosene_lamp_light', 'no-item', 'invisible signal and light blocks', 'KeroseneLampLightBlock'),
    ('pneumaticcraft', r'electric_compressor|pneumatic_generator|fake_ice', 'not-registered', 'no class names the id', None),
    ('pneumaticcraft', r'.*', 'fluid', 'LiquidBlock, noLootTable', 'FluidEtchingAcidBlock'),
    ('storagedrawers', r'meta_.*', 'no-item', 'air block that only holds a texture', 'BlockMeta'),
    ('storagedrawers', r'keybutton_personel', 'not-registered', 'no class names the id', None),
    ('storagedrawers', r'.*drawers_\d', 'code-drop', 'returns itself with its contents', 'BlockDrawers.getDrops'),
    ('storagedrawers', r'framed_controller', 'code-drop', 'returns itself with its frame materials', 'BlockFramedController.getDrops'),
    ('storagedrawers', r'framed_controller_io', 'code-drop', 'returns itself with its frame materials', 'BlockFramedControllerIO.getDrops'),
    ('storagedrawers', r'framed_trim', 'code-drop', 'returns itself with its frame materials', 'BlockFramedTrim.getDrops'),
    ('strainers', r'.*_water', 'fluid', 'fluid block of StrainersFluids', 'StrainersFluids'),
    ('structurize', r'caliper|multiblock|sceptergold|sceptersteel', 'not-registered', 'an item, not a block', None),
    ('structurize', r'blockbarreldeco_(onside|standing)', 'not-registered', 'no class of this mod names the id', None),
    ('theaurorian', r'aurorian_portal', 'no-drop', 'noLootTable', 'AurorianPortalBlock'),
    ('theaurorian', r'moon_temple_(bars|stairs)|fog_wall', 'unbreakable', 'copies runestone, which realms data marks unbreakable', 'DiaithirAurorian'),
    ('theaurorian', r'boss_spawner', 'upstream-none', 'dungeon spawner; upstream has no table', 'BossSpawnerBlock'),
    ('theurgy', r'sal_ammoniac', 'fluid', 'LiquidBlock, noLootTable', None),
    ('tinypipes', r'pipe_block', 'code-drop', 'the pipes are popped by code; the holder has no item', 'PipeBlock.playerWillDestroy'),
    ('titanium', r'.*', 'not-registered', 'old 1.12 blockstates; no class registers these blocks', None),
    ('tropicraft', r'bamboo_item_frame', 'not-registered', 'an entity, not a block', None),
    ('tropicraft', r'portal_water|teleport_water', 'fluid', 'LiquidBlock', 'PortalWaterBlock'),
    ('tropicraft', r'volcano', 'no-drop', 'noLootTable', 'VolcanoBlock'),
    ('twilightforest', r'.*_wall_(hanging_sign|sign|trophy|skull_candle)', 'reuses-loot', 'overrideLootTable of the standing block', 'TrophyWallBlock'),
    ('twilightforest', r'.*', 'no-drop', 'noLootTable', None),
    ('untamedwilds', r'trap_cage', 'code-drop', 'pops itself with the caged mob', 'CageBlock.playerWillDestroy'),
    ('untamedwilds', r'block_burrow|egg_spitter|nest_reptile|flora_bush_creosote|flora_pampas_grass', 'upstream-none',
     'animal home or wild plant with no recipe; upstream registers it with no table', None),
    ('valkyrienskies', r'test_.*', 'no-item', 'developer test blocks', None),
    ('vs_eureka', r'ship_helm_wheel', 'not-registered', 'render model of the helm', None),
]


def missing(jarset, kubejs):
    return {ns: [i.split(':', 1)[1] for i in r['no_loot']]
            for ns, r in partb_scan.scan(jarset, kubejs).items() if ns not in OTHERS and r['no_loot']}


def table_kind(ns, path):
    for space, pattern, kind in TABLE:
        m = space == ns and re.fullmatch(pattern, path)
        if m:
            return m.expand(kind)


def drop(name, **extra):
    return {'type': 'minecraft:item', 'name': name, **extra}


def pool(entry, condition):
    return {'bonus_rolls': 0.0, 'conditions': [condition], 'entries': [entry], 'rolls': 1.0}


def table(ns, path, kind):
    survives = {'condition': 'minecraft:survives_explosion'}
    silk = {'condition': 'minecraft:match_tool', 'predicate': {'predicates': {'minecraft:enchantments': [
        {'enchantments': 'minecraft:silk_touch', 'levels': {'min': 1}}]}}}
    name = f'{ns}:{path}'
    if kind == 'self':
        pools = [pool(drop(name), survives)]
    elif kind == 'silk':
        pools = [pool(drop(name), silk)]
    elif kind.startswith('keep:'):
        copy = {'function': 'minecraft:copy_components', 'include': [kind[5:]], 'source': 'block_entity'}
        pools = [pool(drop(name, functions=[copy]), survives)]
    else:
        pools = [pool(drop('minecraft:flower_pot'), survives), pool(drop(kind[4:]), survives)]
    return json.dumps({'type': 'minecraft:block', 'pools': pools, 'random_sequence': f'{ns}:blocks/{path}'}, indent=2) + '\n'


def gen(jarset, kubejs, createfly, betternether):
    made = collections.Counter()
    for ns, paths in missing(jarset, kubejs).items():
        for path in paths:
            kind = table_kind(ns, path)
            if ns == 'create' and os.path.exists(f'{createfly}/{CREATE_TABLES}/{path}.json'):
                kind = 'upstream'
            if not kind:
                continue
            if kind == 'upstream':
                source = f'{createfly}/{CREATE_TABLES}' if ns == 'create' else f'{betternether}/{BN_TABLES}'
                with open(f'{source}/{path}.json', 'rb') as h:
                    data = h.read().replace(b'\r\n', b'\n')
            else:
                data = table(ns, path, kind).encode()
            out = os.path.join(kubejs, 'data', ns, 'loot_table', 'blocks', path + '.json')
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, 'wb') as h:
                h.write(data)
            made[ns] += 1
    for ns, n in sorted(made.items()):
        print(f'{ns:24}{n:>5}')
    print(f'{"written":24}{sum(made.values()):>5}')


def cited(jarset, names):
    """({simple class name: methods of every class of that name}, {item ids}) in our jars and vanilla"""
    found, items = {}, set()
    for jar, path in json.load(open(jarset))['jars'].items():
        if not (jar.startswith('diaithir') or jar == 'vanilla'):
            continue
        for _, z in measure.zips(path):
            for n in z.namelist():
                simple = n.rsplit('/', 1)[-1][:-6]
                p = n.split('/')
                if n.endswith('.class') and simple in names:
                    found.setdefault(simple, set()).update(m for m, _ in blockprops.Class(z.read(n)).methods)
                elif len(p) > 3 and p[0] == 'assets' and p[2] == 'items' and n.endswith('.json'):
                    items.add(p[1] + ':' + '/'.join(p[3:])[:-5])
    return found, items


def audit(jarset, kubejs):
    found, items = cited(jarset, {row[4].split('.')[0] for row in NONE if row[4]})
    bad = [f'cited {row[4]} is not in the jars' for row in NONE
           if row[4] and (row[4].split('.')[0] not in found
                          or ('.' in row[4] and row[4].split('.')[1] not in found[row[4].split('.')[0]]))]
    count, classes = collections.defaultdict(collections.Counter), collections.Counter()
    for ns, paths in sorted(missing(jarset, kubejs).items()):
        for path in paths:
            name = f'{ns}:{path}'
            row = next((r for r in NONE if r[0] == ns and re.fullmatch(r[1], path)), None)
            if name in UNDECIDED:
                count[ns]['named'] += 1
                print(f'{name}\tundecided-named\t{UNDECIDED[name]}')
            elif table_kind(ns, path) or not row or (row[2] == 'no-item' and name in items):
                count[ns]['undecided'] += 1
                why = 'table not written' if table_kind(ns, path) else 'it has an item' if row else 'no rule'
                print(f'{name}\tUNDECIDED\t{why}')
            else:
                count[ns]['none'] += 1
                classes[row[2]] += 1
                print(f'{name}\t{row[2]}\t{row[3]}' + (f' [{row[4]}]' if row[4] else ''))
    print(f'\n{"namespace":24}{"no table needed":>16}{"named":>7}{"undecided":>10}')
    total = collections.Counter()
    for ns, c in sorted(count.items()):
        total.update(c)
        print(f'{ns:24}{c["none"]:>16}{c["named"]:>7}{c["undecided"]:>10}')
    print(f'{"total":24}{total["none"]:>16}{total["named"]:>7}{total["undecided"]:>10}')
    print('by class: ' + ', '.join(f'{k} {v}' for k, v in classes.most_common()))
    for line in bad:
        print(line)
    print(f'undecided outside the named list: {total["undecided"]}')
    return 1 if total['undecided'] or bad else 0


if __name__ == '__main__':
    if sys.argv[1] == 'gen':
        gen(*sys.argv[2:6])
    else:
        sys.exit(audit(*sys.argv[2:4]))
