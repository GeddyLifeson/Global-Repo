# gen.py: give every strict orphan either a proof that it is already used, or one vanilla-type recipe.
# python gen.py jarset.json <pack>/kubejs <plans dir>
# Writes <pack>/kubejs/data/diaithir_roles/recipe/** and <plans>/ITEM_ROLES_CLOSE.csv. Safe to rerun.
import collections, colorsys, csv, io, json, os, re, shutil, sys, zlib
from PIL import Image
import classify, javarefs, measure
from common import Ages, Grid, ANCHOR, mentioned_in_world

JARSET, KUBEJS, PLANS = sys.argv[1:4]
OUT = os.path.join(KUBEJS, 'data', 'diaithir_roles')
shutil.rmtree(OUT, ignore_errors=True)
# boss trophies no table gave out: item -> the boss whose loot table now drops it
TROPHIES = {'aerialhell:chained_god_trophy': 'chained_god', 'aerialhell:lilith_trophy': 'lilith',
            'aerialhell:lunar_priest_trophy': 'lunatic_priest', 'aerialhell:mud_cycle_mage_trophy': 'mud_cycle_mage',
            'stellaris:heart_of_luna_trophy': 'heart_of_luna', 'stellaris:star_crawler_boss_trophy': 'star_crawler_boss'}
table_path = lambda i: os.path.join(KUBEJS, 'data', i.split(':')[0], 'loot_table', 'entities', TROPHIES[i] + '.json')
for t in TROPHIES:
    if os.path.exists(table_path(t)):
        os.remove(table_path(t))
jarset = json.load(open(JARSET))['jars']
items, blocks, lang, modids, parsed, use = measure.measure(jarset, KUBEJS)
strict = sorted(i for i in items if not any(k in use[i] for k in measure.STRICT_EXCLUDES))
m = {'items': items, 'lang': lang, 'use': use, 'strict': strict}
ages, jars, grid = Ages(os.path.dirname(os.path.abspath(PLANS)), KUBEJS), classify.Jars(jarset), Grid(parsed)
natural = mentioned_in_world(jarset, KUBEJS, set(strict))

BOSS = 'diaithirbosses:'
boss_ids = {i for i in items if i.startswith(BOSS)}
java = javarefs.evidence(list(jarset.values()), set(strict))
explained = classify.classify(m, java, jarset, parsed, keep_open=boss_ids)
# checked by hand; the text ends with the class that does the job
MANUAL = [
    (r'^ae2:(fe|fluid|item|light|redstone)_p2p_tunnel$', 'java', 'made by attuning a P2P tunnel: appeng.api.features.P2PTunnelAttunement'),
    (r'^ae2:(crafting|processing|smithing_table|stonecutting)_pattern$', 'java', 'written by the Pattern Encoding Terminal: appeng.crafting.pattern.EncodedPatternItem'),
    (r'^ae2:facade$', 'java', 'made from a cable anchor and a block by a special recipe: appeng.items.parts.FacadeItem'),
    (r'^ae2:(wrapped_generic_stack|matrix_frame|paint)$', 'technical', 'wrapper or in-world block the mod places itself: appeng'),
    (r'^securitycraft:reinforced_', 'java', 'made with the Universal Block Reinforcer: securitycraft.items.UniversalBlockReinforcerItem'),
    (r'^aether_ii:irradiated_\w+_result$', 'technical', 'placeholder for a random irradiation result: aetherii.recipe.recipes.block.IrradiationRecipe'),
    (r'^neovitae:array_', 'technical', 'recipe viewer icon of an alchemy array: neovitae.compat.jei.array.AlchemyArrayEffectCategory'),
    (r'^iceandfire:dragonegg_', 'java', 'laid by female dragons: iceandfire.registry.IafDragonColors'),
    (r'^graveyard:tg_', 'technical', 'structure stand-in block: graveyard.blocks.TGStoneBlock family'),
    (r'^easy_npc:', 'creative', 'NPC authoring item: de.markusbordihn.easynpc.item.ModItems'),
    (r'^structurize:(shapetool|sceptertag|blocktagsubstitution)$', 'creative', 'builder tool: com.ldtteam.structurize.items.ItemShapeTool family'),
    (r'^ftbquests:(detector|lootcrate)$', 'creative', 'set up by the quest author: dev.ftb.mods.ftbquests.item.LootCrateItem, block.DetectorBlock'),
    (r'^neovitae:dungeon_tester$', 'technical', 'developer tool: com.breakinblocks.neovitae.common.item.dungeon.ItemDungeonTester'),
    (r'^untamedwilds:logo$', 'technical', 'mod logo item'),
    (r'^rftoolsbase:tablet_filled$', 'variant', 'filled state of the tablet model'),
    (r'^aerialhell:(intangible_temporary_block|dimension_shatterer_projectile)$', 'technical',
     'helper block and projectile: data/diaithir_overworld_biomes/realms/aerialhell.json'),
    (r'^iceandfire:pixie_house_', 'java', 'formed around a captured pixie: com.iafenvoy.iceandfire.item.block.PixieHouseBlock'),
    (r'^iceandfire:pixie_jar_', 'java', 'a jar holding a caught pixie: com.iafenvoy.iceandfire.item.block.JarBlock'),
    (r'^iceandfire:hippogryph_egg$', 'java', 'laid by hippogryphs: com.iafenvoy.iceandfire.entity.HippogryphEggEntity'),
    (r'^iceandfire:dragonforge_\w+_core$', 'java', 'formed inside an assembled dragonforge: com.iafenvoy.iceandfire.item.block.DragonForgeCoreBlock'),
    (r'^alexscaves:(\w+_inventory|cave_map_(filled|loading))$|^iceandfire:tide_trident_inventory$', 'variant',
     'held or inventory model swapped in by the renderer: alexscaves.client.render.item.ACItemstackRenderer and its like'),
    (r'^untamedwilds:egg_(arowana|catfish|football_fish|giant_clam|giant_salamander|king_crab|monitor|newt|snake|spadefish|'
     r'sunfish|tarantula|tortoise|trevally|triggerfish)$', 'java', 'laid by the animal: the untamedwilds.entity class that names this egg'),
    (r'^copperhopper:(exposed|weathered|oxidized)_copper_hopper$', 'java',
     'a placed copper hopper weathers into it: net.pcal.copperhopper.common.CohoMod'),
    (r'^create:brass_encased_shaft$', 'java', 'brass casing used on a shaft: create.content.decoration.encasing.EncasingRegistry'),
    (r'^reliquary:xp_bucket$', 'filled', 'bucket of experience fluid: reliquary.init.ModFluids'),
    (r'^sophisticatedcore:xp_bucket$', 'filled', 'bucket of experience fluid: net.p3pp3rf1y.sophisticatedcore.init.ModFluids'),
]
for i in strict:
    for pat, cls, why in MANUAL:
        if i not in explained and re.search(pat, i):
            explained[i] = (cls, why)
    if i not in explained and i not in lang and i not in boss_ids:
        explained[i] = ('technical', 'no English name in its mod: render model or internal id')
# a bucket of a registered fluid is filled from that fluid; a crafting recipe would hand the fluid out for free
for i in strict:
    ns, p = i.split(':', 1)
    if p.endswith('_bucket') and i not in explained:
        raw = jars.read(items[i], f'assets/{ns}/lang/en_us.json')
        rx = rf'(fluid|fluid_type|block)\.{ns}\.(flowing_)?{p[:-7]}(_fluid|_type)?'
        key = next((k for k in json.loads(raw) if re.fullmatch(rx, k)), None) if raw else None
        if key:
            explained[i] = ('filled', f'bucket of the fluid {key}: filled from the fluid itself')
todo = [i for i in strict if i not in explained and i not in boss_ids and i not in TROPHIES]

DYES = ['white', 'orange', 'magenta', 'light_blue', 'yellow', 'lime', 'pink', 'gray', 'light_gray', 'cyan', 'purple', 'blue',
        'brown', 'green', 'red', 'black']
RGB = dict(zip(DYES, [(249, 255, 254), (249, 128, 29), (199, 78, 189), (58, 179, 218), (254, 216, 61), (128, 199, 31),
                      (243, 139, 170), (71, 79, 82), (157, 157, 151), (22, 156, 156), (137, 50, 184), (60, 68, 170),
                      (131, 84, 50), (94, 124, 22), (176, 46, 38), (29, 29, 33)]))
mc = lambda p: 'minecraft:' + p
colors = {}


def color(i):
    """Nearest dye to the average of the item's own texture."""
    if i not in colors:
        colors[i] = _color(i)
    return colors[i]


def _color(i):
    ns, p = i.split(':', 1)
    named = next((d for d in sorted(DYES, key=len, reverse=True) if re.search(rf'(^|_){d}(_|$)', p)), None)
    if named:
        return named
    for folder in ('block', 'item', 'blocks', 'items'):
        for name in (p, p + '_top', p + '_0', p + '_stage0'):
            raw = jars.read(items[i], f'assets/{ns}/textures/{folder}/{name}.png')
            if raw:
                try:
                    im = Image.open(io.BytesIO(raw)).convert('RGBA')
                except (OSError, ValueError):
                    continue
                px = [c for c in im.get_flattened_data() if c[3] > 127]
                if px:
                    avg = [sum(c[k] for c in px) / len(px) for k in range(3)]
                    s = colorsys.rgb_to_hls(*[v / 255 for v in avg])[2]
                    pool = ['white', 'light_gray', 'gray', 'black'] if s < 0.12 else DYES[1:7] + DYES[9:15]
                    return min(pool, key=lambda d: sum((a - b) ** 2 for a, b in zip(avg, RGB[d])))
    return DYES[zlib.crc32(i.encode()) % 16]


def dye(i):
    return mc(color(i) + '_dye')


recipes, roles = {}, {}


def put(target, role, recipe):
    ns, p = target.split(':', 1)
    recipes[f'{ns}/{p}'] = recipe
    roles[target] = role


def shapeless(ins, out, n=1):
    return {'type': 'minecraft:crafting_shapeless', 'category': 'misc', 'ingredients': ins,
            'result': {'id': out, 'count': n} if n > 1 else {'id': out}}


def src(i, *sets, note='crafted'):
    """A recipe that makes i from one of the ingredient sets, at exactly i's Age."""
    want = ages.of(i)
    for extra in [None] + [mc(d + '_dye') for d in DYES] + [mc('flint'), mc('stick'), mc('string'), mc('paper')]:
        for s in sets:
            ins = list(s) + ([extra] if extra else [])
            if not all(x in items for x in ins) or i in ins:
                continue
            top = max(ages.of(x) for x in ins)
            if top < want and ANCHOR.get(want) in items:
                ins.append(ANCHOR[want])
                top = ages.of(ANCHOR[want])
            if top != want or len(ins) > 9 or grid.clash_shapeless(ins):
                continue
            grid.add_shapeless(ins)
            put(i, f'{note}: ' + ' + '.join(x.split(':', 1)[1] for x in ins), shapeless(ins, i))
            return True
    return False


def shaped(i, pattern, key, n=1):
    """Shaped source recipe; refused when the Age is wrong or the grid is taken."""
    if not all(v in items for v in key.values()) or i in key.values():
        return False
    if max(ages.of(v) for v in key.values()) != ages.of(i) or grid.clash_shaped(pattern, key):
        return False
    grid.add_shaped(pattern, key)
    put(i, 'crafted, shaped from ' + ' + '.join(v.split(':', 1)[1] for v in key.values()),
        {'type': 'minecraft:crafting_shaped', 'category': 'building' if i in blocks else 'equipment',
         'pattern': pattern, 'key': key, 'result': {'id': i, 'count': n} if n > 1 else {'id': i}})
    return True


def cut(base, i, n=1):
    """Stonecutting, only where the stonecutter already exists."""
    if base not in items or i == base or ages.of(mc('stonecutter')) > ages.of(i) or ages.of(base) != ages.of(i):
        return False
    put(i, f'cut from {base.split(":", 1)[1]} at the stonecutter',
        {'type': 'minecraft:stonecutting', 'ingredient': base, 'result': {'id': i, 'count': n}})
    return True


def eat(i, out, n=1, count=1, why=None):
    """A recipe that consumes i."""
    if out not in items or ages.of(out) > ages.of(i):
        return False
    ins = [i] * count
    if grid.clash_shapeless(ins):
        return False
    grid.add_shapeless(ins)
    put(i, why or f'ingredient: {count} make {n} {out.split(":", 1)[1]}', shapeless(ins, out, n))
    return True


def furnace(src_id, out, category, xp=0.1):
    grid.smelted.add(src_id)
    return {'type': 'minecraft:smelting', 'category': category, 'ingredient': src_id, 'result': {'id': out},
            'experience': xp, 'cookingtime': 200}


def smelt(i, out, why=None):
    """i goes into the furnace."""
    if out not in items or out == i or i in grid.smelted or ages.of(out) > ages.of(i):
        return False
    put(i, why or f'smelts into {out.split(":", 1)[1]}', furnace(i, out, 'misc'))
    return True


def bake(raw, i, category):
    """i comes out of the furnace."""
    if not raw or raw == i or raw in grid.smelted or ages.of(raw) != ages.of(i):
        return False
    put(i, f'smelted from {raw.split(":", 1)[1]}', furnace(raw, i, category, 0.35))
    return True


def first(ns, *names):
    for n in names:
        for c in (f'{ns}:{n}', mc(n)):
            if c in items:
                return c
    return None


ORE = {'white': 'quartz', 'light_gray': 'iron_ingot', 'gray': 'iron_ingot', 'black': 'coal', 'brown': 'copper_ingot',
       'orange': 'copper_ingot', 'yellow': 'gold_ingot', 'lime': 'emerald', 'green': 'emerald', 'cyan': 'diamond',
       'light_blue': 'diamond', 'blue': 'lapis_lazuli', 'purple': 'amethyst_shard', 'magenta': 'amethyst_shard',
       'pink': 'redstone', 'red': 'redstone'}
PLANTS = (r'sapling|flower|bloom|rose|lily|orchid|tulip|orbflora|plant|bush|grass|fern|vine|moss|coral|kelp|seagrass|reed|'
          r'sprout|shroom|mushroom|fungus|toadstool|herb|cactus|root|clover|crop|blossom|polyp|duckweed|shamrock|nettle|sprig|'
          r'flax|boletus|agaric|violaceus|starlight|fantabud|gloreed|circulush|marimold|shadegrieve|glowlis|luminis|brambles|'
          r'dustbloom|eyebulb|violet|hippophae|salix|betula|artemisia|empetrum|ephedra|dryas|saxifraga|barnacles|thornstalk|'
          r'wild_(barley|chickpea|einkorn|emmer|lentil|pea)|morning_glory|butterfly_pea')
FOOD = (r'meat|_berry$|berries$|steak|bread|soup|fruit$|_nut$|bunch|pickle|chicken|mutton|phantom|turtle|cactus_fiber|'
        r'pancake|pear|aardvark_cucumber|_oil$')
WEAPON_THEME = [('lightning', 'copper_ingot'), ('speed', 'sugar'), ('night_vision', 'golden_carrot'), ('health', 'golden_apple'),
                ('regenerat', 'golden_apple'), ('agility', 'rabbit_foot'), ('hero', 'emerald'), ('god', 'gold_block'),
                ('curse', 'spider_eye'), ('antidote', 'spider_eye'), ('arsonist', 'blaze_powder'), ('light', 'glowstone_dust'),
                ('head_in', 'feather'), ('ninja', 'string'), ('heavy', 'iron_block'), ('berserk', 'blaze_powder'),
                ('netherite', 'netherite_scrap'), ('nether', 'blaze_powder'), ('frost', 'snowball'), ('ice', 'snowball'),
                ('fire', 'blaze_powder'), ('flame', 'blaze_powder'), ('ender', 'ender_pearl'), ('shadow', 'ink_sac'),
                ('lunatic', 'amethyst_shard'), ('dread', 'bone'), ('troll', 'leather'), ('random', 'emerald'),
                ('gold', 'gold_ingot'), ('iron', 'iron_ingot'), ('diamond', 'diamond'), ('forgotten', 'prismarine_shard'),
                ('disloyal', 'rotten_flesh'), ('glouton', 'bread'), ('glass', 'glass'), ('arid', 'sand'), ('slime', 'slime_ball'),
                ('reaper', 'bone'), ('fishing', 'string'), ('stone', 'flint'), ('bone', 'bone'), ('wither', 'bone')]


def theme(p, default='flint'):
    return mc(next((v for k, v in WEAPON_THEME if k in p), default))


GEAR = [  # name ending, vanilla base, shaped pattern (M material, S stick)
    ('sword', 'iron_sword', ['M', 'M', 'S']), ('pickaxe', 'iron_pickaxe', ['MMM', ' S ', ' S ']),
    ('axe', 'iron_axe', ['MM', 'MS', ' S']), ('shovel', 'iron_shovel', ['M', 'S', 'S']), ('hoe', 'iron_hoe', ['MM', ' S', ' S']),
    ('spear', 'iron_spear', ['  M', ' S ', 'S  ']), ('helmet', 'iron_helmet', ['MMM', 'M M']),
    ('chestplate', 'iron_chestplate', ['M M', 'MMM', 'MMM']), ('leggings', 'iron_leggings', ['MMM', 'M M', 'M M']),
    ('boots', 'iron_boots', ['M M', 'M M']), ('shinguard', 'iron_leggings', None), ('scythe', 'iron_hoe', None),
    ('pointaxe', 'iron_pickaxe', None), ('knive', 'iron_sword', None), ('excavator', 'iron_shovel', None),
    ('hammer', 'iron_pickaxe', None), ('shield', 'shield', None), ('scepter', 'blaze_rod', None), ('staff', 'stick', None),
    ('trident', 'trident', None), ('blowpipe', 'stick', ['M', 'M', 'M']), ('shuriken', 'flint', [' M ', 'M M', ' M '])]


def blocks_from_base(i, ns, p):
    for suf, pattern, n in (('_slab', ['###'], 6), ('_stairs', ['#  ', '## ', '###'], 4), ('_wall', ['###', '###'], 6),
                            ('_fence_gate', ['S#S', 'S#S'], 1), ('_fence', ['#S#', '#S#'], 3)):
        if not p.endswith(suf):
            continue
        stem = p[:-len(suf)]
        if stem.startswith('vertical_'):
            flat = first(ns, stem[9:] + suf)
            if flat and src(i, [flat], note='turned from the flat slab'):
                return True
            stem = stem[9:]
        base = first(ns, stem, stem + 's', stem + '_block', stem + '_planks')
        if base:
            key = {'#': base, 'S': mc('stick')} if 'S' in ''.join(pattern) else {'#': base}
            return cut(base, i, 2 if suf == '_slab' else 1) or shaped(i, pattern, key, n) or src(i, [base, mc('stick')])
    return False


def rule(i):
    ns, p = i.split(':', 1)
    wild = i in natural
    if p.startswith('waxed_') and first(ns, p[6:]):
        return src(i, [first(ns, p[6:]), mc('honeycomb')], note='waxed')
    if p.startswith('potted_'):
        plant = first(ns, p[7:], p[7:] + '_block') or dye(i)
        return src(i, [mc('flower_pot'), plant], [mc('brick'), plant], [mc('bowl'), plant])
    if re.search(r'leaves(_pile)?$|^leaves_', p):
        return eat(i, mc('stick'), 1, 4) or eat(i, mc('stick'), 1, 2)
    if re.search(r'_ore$|_ore_deepslate$', p):
        stem = re.sub(r'^deepslate_|_ore(_deepslate)?$', '', p)
        out = first(ns, stem + '_ingot', 'raw_' + stem) if ns != 'diaithir_planets' else None
        return smelt(i, out or mc(ORE[color(i)])) or smelt(i, mc(ORE[color(i)])) or eat(i, mc('flint'))
    if ns == 'diaithir_planets' and p.endswith('_log'):
        return smelt(i, mc('charcoal'))
    if blocks_from_base(i, ns, p):
        return True
    if p.startswith('vertical_'):
        base = first(ns, p[9:], re.sub('_slab$', '', p[9:]), re.sub('_plating_slab$', '_block', p[9:]))
        return src(i, *([[base]] if base else []), [mc('iron_ingot'), dye(i)], [mc('stone'), dye(i)])
    if p.startswith(('chiseled_', 'cracked_', 'polished_', 'smooth_', 'stripped_')):
        kind, stem = p.split('_', 1)
        base = first(ns, stem, stem + 's', stem + '_block')
        if base:
            if kind == 'cracked' and bake(base, i, 'blocks'):
                return True
            if kind == 'stripped':
                return src(i, [base, mc('flint')])
            return cut(base, i) or shaped(i, ['##', '##'], {'#': base}, 4) or src(i, [base, mc('flint')])
    if re.search(r'_pillar(_side|_end|_top)?$', p):
        stem = re.sub(r'_(stone_)?pillar(_side|_end|_top)?$', '', p)
        base = first(ns, stem + '_block', stem + '_stone', stem, stem + '_ingot', 'polished_' + stem)
        if base:
            return cut(base, i) or src(i, [base, base], [base, mc('stick')])
    # tree furniture: the vanilla piece finished in the tree's own planks
    for suf, base in (('chest', 'chest'), ('barrel', 'barrel'), ('composter', 'composter'), ('bookshelf', 'bookshelf'),
                      ('crafting_table', 'crafting_table'), ('vine_rope_spool', 'string'), ('wool', 'white_wool')):
        if p.endswith('_' + suf):
            stem = p[:-len(suf) - 1]
            planks = first(ns, stem + '_planks', stem + '_block', stem)
            if planks and planks != i:
                return src(i, [mc(base), planks])
    if p.endswith('_mimic') or p == 'mimic':
        return src(i, [mc('chest'), mc('spider_eye')])
    if p.endswith(('_door', '_trapdoor')):
        stem = re.sub(r'_(trap)?door$', '', p)
        base = first(ns, stem + '_ingot', stem, stem + '_planks', stem + '_block')
        door = mc('iron_trapdoor' if p.endswith('trapdoor') else 'iron_door')
        return src(i, *([[door, base]] if base else []), [door, dye(i)])
    hue = next((d for d in sorted(DYES, key=len, reverse=True) if re.search(rf'(^|_){d}_', p)), None)
    if 'soliciting_carpet' in p:
        carpet = mc(f'{hue}_carpet')
        return src(i, [carpet, mc('tripwire_hook' if 'trapped' in p else 'paper')], [carpet, mc('flint' if 'trapped' in p else 'string')])
    if p.endswith('_can'):
        small = first(ns, p.replace('big_', '', 1))
        if p.startswith('big_') and small and small != i:
            return src(i, [small] * 4)
        return src(i, [mc('iron_nugget'), dye(i)], [mc('iron_ingot'), dye(i)])
    if p.startswith(('spell_book/', 'spell_scroll/')):
        t = {'archer': 'arrow', 'arcane': 'amethyst_shard', 'fire': 'blaze_powder', 'frost': 'snowball', 'paladin': 'gold_ingot',
             'priest': 'glowstone_dust', 'rogue': 'leather', 'warrior': 'flint'}[p.split('/')[1]]
        return src(i, [mc('book' if 'book' in p else 'paper'), mc(t)], [mc('leather' if 'book' in p else 'string'), mc(t)])
    if p.endswith('_wand') and p != 'mask_wand':
        wood = first(ns, p[:-5] + '_planks', p[:-5] + '_branch')
        return src(i, *([[mc('stick'), wood]] if wood else []), [mc('stick'), theme(p)])
    if 'music_disc' in p or p.endswith('_record'):
        return src(i, [mc('music_disc_13'), dye(i)], [mc('music_disc_cat'), dye(i)])
    if 'totem' in p:
        return src(i, [mc('totem_of_undying'), theme(p, 'emerald')], [mc('totem_of_undying'), dye(i)])
    if p.startswith('jewelry_unique_'):
        school, slot = p.split('_')[2:4]
        t = {'arcane': 'amethyst_shard', 'archer': 'arrow', 'attack': 'flint', 'crit': 'diamond', 'dex': 'feather',
             'fire': 'blaze_powder', 'frost': 'snowball', 'healing': 'glistering_melon_slice', 'spell': 'lapis_lazuli',
             'tank': 'iron_block'}[school]
        base = first('jewelry', f'gold_{slot}', f'iron_{slot}', f'copper_{slot}') or mc('gold_ingot')
        return src(i, [base, mc(t)], [mc('gold_ingot'), mc(t), mc('string')])
    # cooked, thawed, golden and vibrant forms of a food
    if p.startswith('cooked_') and bake(first(ns, p[7:], 'raw_' + p[7:], p[7:] + '_meat'), i, 'food'):
        return True
    if p.startswith('frozen_'):
        warm = first(ns, p[7:], p[7:] + '_meat')
        if warm and smelt(i, warm, f'thaws into {warm.split(":", 1)[1]} in a furnace'):
            return True
    if p.startswith('raw_') and p.endswith(('_crystal', '_ruby', '_volucite')):
        out = first(ns, p[4:], p[4:] + '_shard', p[4:] + '_vibrant')
        return (out is not None and smelt(i, out)) or eat(i, mc('quartz'))
    if p.startswith(('golden_', 'vibrant_', 'gods_', 'roasted_')):
        raw = first(ns, p.split('_', 1)[1])
        if raw:
            t = (first(ns, 'volucite_shard') if p.startswith('vibrant_') else mc('blaze_powder') if p.startswith('roasted_') else mc('gold_nugget'))
            return src(i, [raw, t], [raw, mc('gold_ingot')])
    if ns == 'neovitae':
        if 'gravel' in p:
            return eat(i, mc('gravel'), why='sifted back to gravel')
        if p.endswith('_fragment') or p.startswith('fragment_'):
            metal = 'netherite_scrap' if 'netherite' in p else 'raw_' + p.split('_')[0]
            return src(i, [mc(metal), mc('flint')])
        if p.endswith('explosive_cell'):
            return src(i, [mc('tnt'), dye(i)])
    for end, base, pattern in GEAR:
        if p == end or p.endswith('_' + end) or p.endswith(end + '_of_light'):
            stem = p[:-len(end) - 1] if p.endswith('_' + end) else ''
            mat = first(ns, stem + '_shard', stem + '_vibrant', stem + '_ingot', stem + '_planks', stem) if stem else None
            if stem == 'sky_wood':
                mat = first(ns, 'aerial_tree_planks')
            if mat == i:
                mat = None
            if mat and pattern:
                key = {'M': mat}
                if 'S' in ''.join(pattern):
                    key['S'] = first(ns, 'sky_stick', 'stick')
                if shaped(i, pattern, key, 4 if end == 'shuriken' else 1):
                    return True
            cheaper = [mc(base), mc(base.replace('iron_', 'copper_')), mc(base.replace('iron_', 'leather_' if base.split('_')[-1] in
                       ('helmet', 'chestplate', 'leggings', 'boots') else 'stone_'))]
            return src(i, *([[b, mat] for b in cheaper] if mat else []), *[[b, theme(p)] for b in cheaper], [mc(base), dye(i)])
    if re.search(r'_sword$|sword_of|blade', p):
        return src(i, [mc('iron_sword'), theme(p)])
    if p.endswith('_arrow'):
        mat = first(ns, p.split('_')[0] + '_shard', p.split('_')[0] + '_vibrant')
        return src(i, *([[mc('arrow'), mat]] if mat else []), [mc('arrow'), theme(p)])
    if ns.startswith('rftools'):
        t = next((v for k, v in [('clock', 'clock'), ('counter', 'comparator'), ('computer', 'comparator'), ('fluid', 'bucket'),
                                 ('inventory', 'chest'), ('energy', 'redstone_block'), ('redstone', 'redstone_torch'),
                                 ('button', 'stone_button'), ('machine', 'observer'), ('screen', 'glass_pane'),
                                 ('charged', 'ender_pearl'), ('pearl', 'ender_pearl'), ('blazing', 'blaze_powder'),
                                 ('core', 'redstone_block'), ('filter', 'hopper'), ('crafting', 'crafting_table'),
                                 ('composer', 'note_block'), ('scanner', 'spyglass'), ('dimensional', 'ender_eye'),
                                 ('tablet', 'map')] if k in p), 'redstone')
        return src(i, [mc('iron_nugget'), mc(t), mc('redstone')], [mc('iron_ingot'), mc(t)], [mc('paper'), mc(t)], [mc(t), dye(i)])
    if re.search(r'upgrade|_addon|module|_coil|_slot$|augment|_hook$', p):
        core = {'emc': 'ender_pearl', 'demagnet': 'redstone_torch', 'energy': 'redstone_block', 'fortune': 'emerald',
                'storage': 'chest', '_hook': 'tripwire_hook', 'slot': 'chest', 'jet': 'blaze_powder', 'augment': 'gold_ingot'}
        t = mc(next((v for k, v in core.items() if k in p), 'redstone'))
        return src(i, [t, dye(i)], [t, mc('iron_ingot')], [mc('string'), theme(p)], [mc('stick'), theme(p)])
    # plants: whatever grows becomes dye, seed becomes bone meal
    if p.endswith(('_seeds', 'spores', '_seed')):
        return eat(i, mc('bone_meal'), why='compost: makes bone meal') or eat(i, mc('bone_meal'), 1, 2)
    if re.search(FOOD, p):
        return eat(i, mc('bone_meal'), why='compost: makes bone meal') or eat(i, mc('bone_meal'), 1, 2)
    if re.search(PLANTS, p) and (wild or i in blocks):
        return (eat(i, dye(i), why=f'dye source: makes {color(i)} dye') or eat(i, mc('bone_meal'), 1, 2)
                or eat(i, mc('stick'), 1, 2) or smelt(i, dye(i)))
    if i in blocks and wild:
        for pat, out in ((r'log$|wood$|stem$|branch', 'charcoal'), (r'sand|dust|regolith|ash', 'glass'),
                         (r'stone|rock|deepslate|andesite|diorite|granite|tuff|marble|travertine|cobble', 'stone')):
            if re.search(pat, p) and smelt(i, mc(out)):
                return True
        for pat, out in ((r'dirt|soil|podzol|mud|path|clay|burrow|grass_block', 'dirt'), (r'web|silk|strand|hair', 'string'),
                         (r'crystal|cluster|bud|shard|icicle|quartz', 'amethyst_shard'), (r'ice', 'ice'), (r'glow', 'glowstone_dust')):
            if re.search(pat, p) and (eat(i, mc(out)) or eat(i, mc(out), 1, 2)):
                return True
        return (eat(i, dye(i), why=f'dye source: makes {color(i)} dye') or eat(i, dye(i), 1, 2) or eat(i, dye(i), 1, 4)
                or smelt(i, dye(i)))
    # anything left is made by hand from a plain base block or part, coloured to match
    if i in blocks:
        near = next((mc(v) for k, v in [('stone', 'stone'), ('rock', 'stone'), ('iron', 'iron_ingot'), ('glass', 'glass'),
                    ('wool', 'white_wool'), ('log', 'oak_log'), ('planks', 'oak_planks'), ('moon', 'stone'), ('mars', 'red_sand'),
                    ('ice', 'ice'), ('brick', 'bricks'), ('lamp', 'redstone_lamp'), ('chain', 'iron_chain'),
                    ('banner', 'white_banner'), ('dirt', 'dirt'), ('sand', 'sand')] if k in p), mc('cobblestone'))
        return src(i, [near, dye(i)], [near, theme(p)], [mc('cobblestone'), dye(i)], [mc('stick'), dye(i)])
    part = next((mc(v) for k, v in [('book', 'book'), ('key', 'gold_nugget'), ('coin', 'gold_nugget'), ('map', 'map'),
                 ('card', 'paper'), ('letter', 'paper'), ('tablet', 'map'), ('seeker', 'compass'), ('tool', 'iron_ingot'),
                 ('cell', 'iron_ingot'), ('tank', 'bucket'), ('unit', 'chest'), ('jar', 'glass_bottle'), ('bottle', 'glass_bottle'),
                 ('bowl', 'bowl'), ('egg', 'egg'), ('core', 'iron_ingot'), ('dye', 'bone_meal'), ('rune', 'stone'),
                 ('amulet', 'string')] if k in p), None)
    return src(i, *([[part, dye(i)]] if part else []), [theme(p), dye(i)], [mc('iron_nugget'), dye(i)], [mc('paper'), dye(i)],
               [mc('stick'), dye(i)])


# bosses first: trophy rematch eggs, then the parts that build the altars and the Gate
TIER = {'antlered_hollow': 'boss_catalyst', 'cauldron_heart': 'boss_catalyst', 'tide_reaver': 'boss_catalyst',
        'ash_seraph': 'boss_catalyst_t2', 'foundry_sovereign': 'boss_catalyst_t2', 'mist_weaver': 'boss_catalyst_t2',
        'dusk_wyrm': 'boss_hollow_core', 'last_wheel': 'boss_hollow_core', 'rootbreaker': 'boss_hollow_core'}
token = BOSS + 'champion_token'
for trophy in sorted(i for i in boss_ids if i.endswith('_trophy')):
    boss = trophy[len(BOSS):-len('_trophy')]
    egg = f'{BOSS}{boss}_spawn_egg'
    ins = [trophy, token] + ([BOSS + TIER[boss]] if boss in TIER else [])
    grid.add_shapeless(ins)
    put(egg, 'rematch egg: ' + ' + '.join(x.split(':')[1] for x in ins), shapeless(ins, egg))
    roles[trophy] = f'boss drop (BossController); makes the {boss} rematch egg'
roles.update({BOSS + p: 'boss loot (boss profile); ingredient of an Ascendant rematch egg'
              for p in ('boss_catalyst', 'boss_catalyst_t2', 'boss_hollow_core')})
shaped(BOSS + 'boss_altar', ['CCC', 'CTC', 'CCC'], {'C': mc('chiseled_stone_bricks'), 'T': token})
shaped(BOSS + 'ascendant_altar', ['OGO', 'GAG', 'OGO'], {'O': BOSS + 'ogham_stone', 'G': mc('gold_block'), 'A': BOSS + 'boss_altar'})
shaped(BOSS + 'shardfall_gate', ['OCO', 'ASA', 'OCO'], {'O': mc('obsidian'), 'C': mc('crying_obsidian'), 'A': BOSS + 'ageshard',
                                                       'S': BOSS + 'boss_sovereign_core'})
roles[BOSS + 'ogham_stone'] = 'placed by boss structures; four make the corners of an Ascendant altar'
if BOSS + 'boss_altar' in roles:
    roles[BOSS + 'boss_altar'] += '; centre of the Ascendant altar'
roles[BOSS + 'ageshard'] = 'boss loot (The Last Wheel); ingredient of the Shardfall Gate'
roles[BOSS + 'boss_sovereign_core'] = 'boss loot (Foundry Sovereign); ingredient of the Shardfall Gate'
roles[token] = 'champion drop and rush reward; starts rites, builds the boss altar, makes rematch eggs'
laurel = [BOSS + 'rush_laurel', mc('golden_apple')]
grid.add_shapeless(laurel)
put(BOSS + 'rush_laurel', 'boss rush reward; turns a golden apple into an enchanted one', shapeless(laurel, mc('enchanted_golden_apple')))



def plain(i):
    """For an early item whose themed recipe needs a later Age: the cheapest things there are."""
    return (src(i, *[[mc(b), dye(i)] for b in ('flint', 'stick', 'string', 'dirt', 'cobblestone')])
            or any(eat(i, mc(out), 1, n) for out in ('stick', 'string', 'flint', 'dirt') for n in (2, 3, 4)))


for trophy, boss in TROPHIES.items():
    ns = trophy.split(':')[0]
    table = json.loads(json.dumps(parsed[(ns, 'loot_table', 'entities/' + boss)][1]))
    table['pools'].append({'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': trophy}]})
    os.makedirs(os.path.dirname(table_path(trophy)), exist_ok=True)
    with open(table_path(trophy), 'w', encoding='utf-8', newline='\n') as h:
        json.dump(table, h, separators=(',', ':'))
    grid.add_shapeless([trophy])
    put(trophy, f'drops from the {boss} boss (loot table); trades down into a gold block',
        shapeless([trophy], mc('gold_block')))

failed = [i for i in todo if not rule(i) and not plain(i)]

for name, r in recipes.items():
    f = os.path.join(OUT, 'recipe', name + '.json')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8', newline='\n') as h:
        json.dump(r, h, separators=(',', ':'))
with open(os.path.join(PLANS, 'ITEM_ROLES_CLOSE.csv'), 'w', encoding='utf-8', newline='') as h:
    w = csv.writer(h, lineterminator='\n')
    w.writerow(['id', 'status', 'age', 'role_or_proof'])
    for i in sorted(set(strict) | set(roles)):
        if i in roles:
            w.writerow([i, 'role', ages.name(i), roles[i]])
        elif i in explained:
            w.writerow([i, explained[i][0], ages.name(i), explained[i][1]])
        else:
            w.writerow([i, 'OPEN', ages.name(i), ''])
    with open(os.path.join(PLANS, 'ITEM_ROLES_ORPHANS.csv'), encoding='utf-8') as a:
        unread = sorted(r['id'] for r in csv.DictReader(a) if r['id'] not in items)
    for i in unread:
        w.writerow([i, 'unverified', '', 'audit orphan whose jar is not on the machine that measured: not checked'])
left = [i for i in strict if i in explained and i not in roles]
print('strict orphans', len(strict))
print('explained', len(left), dict(collections.Counter(explained[i][0] for i in left).most_common()))
print('audit orphans not checked (jar missing or id gone)', len(unread))
print('given a role', len(roles), 'recipes written', len(recipes), 'failed', len(failed))
for i in failed:
    print('  FAILED', i, ages.name(i))
