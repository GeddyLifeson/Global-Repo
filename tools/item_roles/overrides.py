# overrides.py: items judged one by one. gen.py applies these before its general rules.
# A recipe line is "item = ingredients" (shapeless) or "item [ABA|CDC] A=x ... " (shaped); "*n" sets the output count,
# "item < input" smelts it, "item | input" cuts it. A bare name means the item's own mod, else vanilla.
import re

DYES = ['white', 'orange', 'magenta', 'light_blue', 'yellow', 'lime', 'pink', 'gray', 'light_gray', 'cyan', 'purple', 'blue',
        'brown', 'green', 'red', 'black']

# (ids, class, why no recipe). An id the world generates is filed as worldgen instead.
NO_RECIPE = [
    (r'aerialhell:(\w+_(dungeon_core|glyph_block|mimic)|trapped_\w+_(bricks|stone)|ghost_(azurite|fluorite|gold|ruby)_block|'
     r'ghost_stellar_(cobblestone|furnace))|neovitae:dungeon_tester', 'technical',
     'dungeon fixture (spawner core, glyph, trap, mimic or false block): a structure places it, nobody builds it'),
    (r'aerialhell:(broken_\w+_reactor|blue_meanie_(cap|cluster)|shadow_spider_eye|shadow_shard|venomous_snake_skin|stellar_egg|'
     r'stellar_dirt_path)', 'unported',
     'ruin, mob drop or growth of an Aerial Hell structure or creature that does not generate yet'),
    (r'aerialhell:(white|blue|green|golden|purple)_solid_ether', 'unported', 'sky block of Aerial Hell; it breaks down into fragments'),
    (r'aerialhell:(block_cracker|block_updater)', 'creative', 'developer tool'),
    (r'aether_ii:(arkenium_core|gravitite_core|eye_of_the_mimic|charge_catalyst)', 'technical', 'marked Work in Progress by the mod'),
    (r'aether_ii:(abandoned_bag|aether_dirt_path|fungal_cache|guardian_donation_box|guardian_pew|mural_item|prayer_candle|'
     r'sage_chest|tangled_branches|zephyr_husk)', 'unported', 'ruin furnishing or mob drop of an Aether structure'),
    (r'alexscaves:(effect_item|dinosaur_train|cave_map(_filled|_inventory|_loading)?|bone_worms|spelunkery_table)', 'technical',
     'effect icon, gallery toy or cave-biome fixture; the Spelunkery Table writes the cave maps'),
    (r'(vampirism:(sunscreen_beacon|velmorra_altar)|iceandfire:godly_dragon_seeker|functionalstorage:max_storage_upgrade|'
     r'modulargolems:add_(1|100)_slot|easy_npc_config_ui:easy_npc_wand|dimdoors:(dimensional_eraser|mask_wand|'
     r'rift_configuration_tool)|modonomicon:modonomicon|twilightforest:\w+_miniature_structure)', 'creative',
     'creative-mode or world-author item'),
    (r'(industrialforegoing:(tinydryrubber|machinehull)|quarryplus:soft_block|the_backwoods:null_pointeraxe|'
     r'enderio:enderface|silentgear:paint|mysticalagriculture:augment|extendedcrafting:(singularity|ultimate_singularity|'
     r'recipe_maker)|occultism:pentacle_\w+|integrateddynamics:block_(liquid_chorus|menril_resin))', 'technical',
     'icon, template, fluid block, dummy or retired item'),
    (r'iceandfire:dragon_horn_(fire|ice)', 'java', 'the Dragon Horn while it holds a fire or ice dragon'),
    (r'diaithircropgenes:\w+_crop', 'technical', 'the placed crop; it grows from its seed'),
    (r'diaithirclaims:grave', 'java', 'appears where a player dies'),
    (r'(evilcraft:(blood_stain|environmental_accumulator|display_stand)|occultism:flame_of_automation|'
     r'actuallyadditions:water_bowl|neovitae:(base_spiritus_soul_\w+|animated_spiritus|spirit_cache)|untamedwilds:egg_large_snake|'
     r'paradise_lost:warded_jar_\w+)', 'java', 'made in the world by the mod (splash, ritual, soul or egg)'),
    (r'iceandfire:troll_weapon_\w+', 'java', 'weapon a troll carries; it is taken from the troll'),
    (r'(actuallyadditions:\w+_crystal_cluster|extendedae:entro_cluster_\w+|stellaris:(astrum|casus)_vitreus_cluster|'
     r'betterarcheology:(infested_mud_bricks|evoker_trap|loot_vase\w*)|eternal_starlight:suspicious_\w+|'
     r'yungscavebiomes:suspicious_ancient_sand|paradise_lost:frozen_path|chronodawn:(entropy_crypt_trapdoor|clockwork_dial|'
     r'clock_tower_teleporter|temporal_particle_emitter)|betternether:(pig_statue_respawner|geyser)|'
     r'graveyard:altar(_side|_center|_corner)?|eternalnether:netherite_bell|pointblank:workstation)', 'unported',
     'grown crystal or structure fixture: found where it stands, never made by hand'),
    (r'(stellaris:parasite|untamedwilds:(anemone_sand|anemone_sebae|block_burrow)|biomesoplenty:flesh_tendons_strand|'
     r'regions_unexplored:(bladed_tall_grass|cobalt_webbing)|yungscavebiomes:(ice_sheet|icicle|marble|prickly_peach|rare_ice|'
     r'travertine))', 'unported', 'cave or nest growth that only its own biome makes'),
]

_RECIPES = r'''
# Aerial Hell: its own wood, stone, gems and metals
aerialhell:sky_stick [P.|.P] P=aerial_tree_planks *4
aerialhell:slippery_sand | slippery_sand_stone
aerialhell:slippery_sand_glass < slippery_sand
aerialhell:slippery_sand_glass_pane [###|###] #=slippery_sand_glass *16
aerialhell:crystal = crystal_bricks *2
diaithirworldsys:jewelry_tanzanite = jewelry_deepslate_gem_vein ender_pearl
aerialhell:mud_bone = bone stellar_dirt
aerialhell:mud_bone_block [##|##] #=mud_bone
aerialhell:mud_bone_pile_block [###] #=mud_bone
aerialhell:azurite_copper_pine_cone = copper_pine_cone azurite_crystal
aerialhell:copper_pine_cone = copper_pine_leaves copper_pine_leaves
aerialhell:crystallized_fire = blaze_powder crystal
aerialhell:liquid_of_the_gods = golden_solid_ether_fragment gold_block
aerialhell:white_solid_ether_fragment = white_solid_ether *4
aerialhell:blue_solid_ether_fragment = blue_solid_ether *4
aerialhell:green_solid_ether_fragment = green_solid_ether *4
aerialhell:golden_solid_ether_fragment = golden_solid_ether *4
aerialhell:purple_solid_ether_fragment = purple_solid_ether *4
aerialhell:overheated_ruby < ruby
aerialhell:overheated_volucite < volucite_shard
aerialhell:volucite_vibrant = volucite_shard glowstone_dust
aerialhell:ruby_resonator [R.R|.R.|.S.] R=ruby S=sky_stick
aerialhell:volucite_resonator [V.V|.V.|.S.] V=volucite_shard S=sky_stick
aerialhell:vine_blossom = vine blue_flower
aerialhell:phoenix_feather = feather magmatic_gel
aerialhell:rotten_leather = leather rotten_flesh stellar_dirt
aerialhell:cortinarius_violaceus_piece = brown_mushroom stellar_dirt
aerialhell:aerial_hell_guide_book = book aerial_tree_leaves
aerialhell:aerial_hell_painting = painting aerial_tree_planks
aerialhell:thorny_cobweb = cobweb stellar_grass_ball
aerialhell:stellar_clay = clay_ball stellar_dirt
aerialhell:stellar_coarse_dirt [DG|GD] D=stellar_dirt G=gravel *4
aerialhell:stellar_podzol = stellar_dirt stellar_fern
aerialhell:stellar_crystal_podzol = stellar_dirt crystal
aerialhell:stellar_sugar_cane = sugar_cane stellar_dirt
aerialhell:stellar_wheat = wheat stellar_dirt
# gear and power
aerialhell:stellar_furnace [###|#.#|###] #=stellar_cobblestone
aerialhell:freezer [SIS|IFI|SIS] S=stellar_stone_bricks I=packed_ice F=stellar_furnace
aerialhell:oscillator [VRV|SFS|SSS] V=volucite_shard R=ruby F=stellar_furnace S=stellar_stone_bricks
aerialhell:weak_light_reactor [SRS|RCR|SRS] S=stellar_stone_bricks R=ruby C=fluorite
aerialhell:weak_shadow_reactor [SRS|RCR|SRS] S=light_shadow_catacombs_bricks R=ruby C=shadow_crystal
aerialhell:high_power_light_reactor [VLV|LRL|VLV] V=volucite_shard L=lunatic_crystal R=weak_light_reactor
aerialhell:high_power_shadow_reactor [VCV|CRC|VCV] V=volucite_shard C=shadow_crystal R=weak_shadow_reactor
aerialhell:stellar_lighter = stellar_stone_crystal iron_ingot
aerialhell:stellar_stone_breaker [CCC|CSC|.S.] C=stellar_stone_crystal S=sky_stick
aerialhell:iron_shuriken [.M.|MSM|.M.] M=iron_ingot S=sky_stick *4
aerialhell:gold_shuriken [.M.|MSM|.M.] M=gold_ingot S=sky_stick *4
aerialhell:diamond_shuriken [.M.|MSM|.M.] M=diamond S=sky_stick *4
aerialhell:lightning_shuriken [.M.|MSM|.M.] M=copper_ingot S=sky_stick *4
aerialhell:azurite_shuriken [.M.|MSM|.M.] M=azurite_crystal S=sky_stick *4
aerialhell:absolute_zero_sword = volucite_sword blue_ice
aerialhell:antidote_sword = ruby_sword fermented_spider_eye
aerialhell:disloyal_sword = ruby_sword rotten_flesh
aerialhell:glass_canon_sword = ruby_sword glass
aerialhell:glouton_sword = ruby_sword bread
aerialhell:ninja_sword = ruby_sword string
aerialhell:ninja_master_sword = volucite_sword string
aerialhell:random_sword = ruby_sword emerald
aerialhell:sword_of_light = volucite_sword glowstone
aerialhell:axe_of_light = volucite_axe glowstone
aerialhell:god_sword = lunatic_sword gold_block
aerialhell:health_boost_sword = volucite_sword golden_apple
aerialhell:health_boost_spear = volucite_spear golden_apple
aerialhell:heavy_sword = volucite_sword iron_block
aerialhell:heavy_axe = volucite_axe iron_block
aerialhell:berserk_axe = volucite_axe blaze_powder
aerialhell:netherian_king_sword = magmatic_gel_sword netherite_ingot
aerialhell:forgotten_battle_trident = trident volucite_shard
aerialhell:reaper_scythe = lunatic_hoe wither_skeleton_skull
aerialhell:magma_cube_pickaxe = magmatic_gel_pickaxe magma_block
aerialhell:magma_cube_shovel = magmatic_gel_shovel magma_block
aerialhell:agility_totem = totem_of_undying rabbit_foot fluorite
aerialhell:head_in_the_clouds_totem = totem_of_undying feather fluorite
aerialhell:hero_totem = totem_of_undying emerald fluorite
aerialhell:night_vision_totem = totem_of_undying golden_carrot fluorite
aerialhell:regeneration_totem = totem_of_undying golden_apple fluorite
aerialhell:speed_totem = totem_of_undying sugar fluorite
aerialhell:speed_ii_totem = speed_totem redstone_block fluorite
aerialhell:cursed_totem = totem_of_undying cursed_crystal
aerialhell:shadow_totem = totem_of_undying shadow_crystal
aerialhell:god_totem = totem_of_undying gold_block lunatic_crystal
# storage blocks
aerialhell:azurite_block [###|###|###] #=azurite_crystal
aerialhell:fluorite_block [###|###|###] #=fluorite
aerialhell:ruby_block [###|###|###] #=ruby
aerialhell:volucite_block [###|###|###] #=volucite_shard
aerialhell:lunatic_crystal_block [###|###|###] #=lunatic_crystal
aerialhell:crystal_block [###|###|###] #=crystal
aerialhell:cursed_crystal_block [###|###|###] #=cursed_crystal
aerialhell:shadow_crystal_block [###|###|###] #=shadow_crystal
aerialhell:stellar_stone_crystal_block [###|###|###] #=stellar_stone_crystal
aerialhell:raw_ruby_block [###|###|###] #=raw_ruby
aerialhell:raw_volucite_block [###|###|###] #=raw_volucite
aerialhell:raw_azurite_crystal_block [###|###|###] #=raw_azurite_crystal
# trees and building blocks
aerialhell:shadow_aerial_tree_log = aerial_tree_log ink_sac
aerialhell:shadow_copper_pine_log = copper_pine_log ink_sac
aerialhell:shadow_golden_beech_log = golden_beech_log ink_sac
aerialhell:shadow_lapis_robinia_log = lapis_robinia_log ink_sac
aerialhell:shadow_stellar_jungle_tree_log = stellar_jungle_tree_log ink_sac
aerialhell:eye_shadow_pine_log = shadow_pine_log spider_eye
aerialhell:hollow_shadow_pine_log | shadow_pine_log
aerialhell:dead_stellar_jungle_tree_log = stellar_jungle_tree_log dead_bush
aerialhell:enchanted_lapis_robinia_log = lapis_robinia_log lapis_lazuli
aerialhell:petrified_aerial_tree_log = aerial_tree_log stellar_stone
aerialhell:light_mud_bricks = mud_bricks glowstone_dust
aerialhell:light_volucite_stone = volucite_stone glowstone_dust
aerialhell:roof_light_lunatic_stone | light_lunatic_stone
aerialhell:bone_shadow_catacombs_bricks = light_shadow_catacombs_bricks bone
aerialhell:golden_nether_bookshelf = bookshelf golden_nether_bricks
aerialhell:golden_nether_chest = chest golden_nether_bricks
aerialhell:lunatic_bookshelf = bookshelf light_lunatic_stone
aerialhell:lunatic_chest = chest light_lunatic_stone
aerialhell:mud_bookshelf = bookshelf mud_bricks
aerialhell:mud_chest = chest mud_bricks
aerialhell:shadow_catacombs_bookshelf = bookshelf light_shadow_catacombs_bricks
aerialhell:shadow_catacombs_chest = chest light_shadow_catacombs_bricks
aerialhell:lunatic_chain = iron_chain lunatic_crystal
aerialhell:shadow_chain = iron_chain shadow_crystal
aerialhell:volucite_chain = iron_chain volucite_shard
aerialhell:ruby_chain = iron_chain ruby
# Ender IO, AE2, Extended AE
enderio:block_detector [III|IOI|III] I=redstone_alloy_ingot O=observer
enderio:confusing_powder = soularium_ingot fermented_spider_eye
ae2:name_press [I|L|I] I=iron_ingot L=logic_processor
extendedae:ex_emc_interface_part = ex_emc_interface
extendedae:ex_emc_interface [ALA|PEP|ALA] A=equivox:dark_matter L=ae2:logic_processor P=ae2:interface E=equivox:condenser_mk1
extendedae:ex_emc_export_bus_part = ae2:export_bus equivox:dark_matter ae2:logic_processor
extendedae:ex_emc_import_bus_part = ae2:import_bus equivox:dark_matter ae2:logic_processor
extendedae:emc_interface_upgrade [.D.|DLD|.D.] D=equivox:dark_matter L=ae2:logic_processor
extendedae:emc_io_bus_upgrade [D.D|.L.|D.D] D=equivox:dark_matter L=ae2:logic_processor
# Industrial Foregoing: black hole storage climbs common, pity, simple, advanced, supreme
industrialforegoing:common_black_hole_unit [.E.|CMC|.C.] E=ender_eye C=chest M=machine_frame_pity
industrialforegoing:pity_black_hole_unit [IEI|IUI|III] I=iron_ingot E=ender_eye U=common_black_hole_unit
industrialforegoing:simple_black_hole_unit [GEG|GUG|GGG] G=gold_gear E=ender_eye U=pity_black_hole_unit
industrialforegoing:advanced_black_hole_unit [DED|DUD|DDD] D=diamond_gear E=ender_eye U=simple_black_hole_unit
industrialforegoing:supreme_black_hole_unit [DND|DUD|DDD] D=diamond_gear N=nether_star U=advanced_black_hole_unit
industrialforegoing:common_black_hole_tank [.E.|BMB|.B.] E=ender_eye B=bucket M=machine_frame_pity
industrialforegoing:pity_black_hole_tank [IEI|IUI|III] I=iron_ingot E=ender_eye U=common_black_hole_tank
industrialforegoing:simple_black_hole_tank [GEG|GUG|GGG] G=gold_gear E=ender_eye U=pity_black_hole_tank
industrialforegoing:black_hole_controller [IEI|CMC|IEI] I=iron_gear E=ender_eye C=chest M=machine_frame_pity
industrialforegoing:energy_field_addon [.R.|GCG|.R.] R=redstone_block G=gold_gear C=energizedpower:basic_circuit
industrialforegoing:fortune_addon [.E.|GCG|.E.] E=emerald G=gold_gear C=energizedpower:basic_circuit
industrialforegoing:leaf_shearing [.S.|ICI|...] S=shears I=iron_gear C=energizedpower:basic_circuit
industrialforegoing:redstone_inverted [.T.|ICI|...] T=redstone_torch I=iron_gear C=energizedpower:basic_circuit
industrialforegoing:book_manual = book iron_gear
industrialforegoing:artificial_dye = red_dye green_dye blue_dye iron_gear
# RFTools: one machine base under every machine
rftoolsbase:machine_base [NNN|NCN|SSS] N=gold_nugget C=energizedpower:basic_circuit S=smooth_stone
rftoolsbase:machine_infuser [ISI|RMR|III] I=iron_ingot S=dimensionalshard R=redstone M=machine_base
rftoolsbase:infused_enderpearl [.S.|RPR|.C.] S=dimensionalshard R=redstone P=ender_pearl C=energizedpower:basic_circuit
rftoolsbase:crafting_card [.T.|ICI|.R.] T=crafting_table I=iron_ingot C=energizedpower:basic_circuit R=redstone
rftoolsbase:filter_module [.H.|ICI|.R.] H=hopper I=iron_ingot C=energizedpower:basic_circuit R=redstone
rftoolsbase:tablet [.G.|ICI|.R.] G=glass_pane I=iron_ingot C=energizedpower:basic_circuit R=redstone
rftoolsbuilder:composer [.N.|RMR|III] N=note_block R=redstone M=rftoolsbase:machine_base I=iron_ingot
rftoolsbuilder:scanner [.S.|RMR|III] S=spyglass R=redstone M=rftoolsbase:machine_base I=iron_ingot
rftoolspower:power_core1 [RSR|SCS|RSR] R=redstone S=rftoolsbase:dimensionalshard C=energizedpower:basic_circuit
rftoolspower:power_core2 [.R.|RPR|.R.] R=redstone_block P=power_core1
rftoolspower:power_core3 [.D.|RPR|.D.] R=redstone_block D=diamond P=power_core2
rftoolspower:power_level [.R.|ICI|.R.] R=redstone I=iron_ingot C=energizedpower:basic_circuit
rftoolspower:pearl_injector [.P.|HMH|III] P=ender_pearl H=hopper M=rftoolsbase:machine_base I=iron_ingot
rftoolspower:blazing_infuser [BSB|RMR|III] B=blaze_rod S=rftoolsbase:dimensionalshard R=redstone M=rftoolsbase:machine_base I=iron_ingot
rftoolspower:blazing_agitator [BRB|RMR|III] B=blaze_rod R=redstone M=rftoolsbase:machine_base I=iron_ingot
rftoolsutility:charged_porter [PPP|RMR|III] P=ender_pearl R=redstone M=rftoolsbase:machine_base I=iron_ingot
rftoolsutility:advanced_charged_porter [DED|RPR|DDD] D=diamond E=ender_eye R=redstone_block P=charged_porter
rftoolsutility:screen_link = glass_pane ender_pearl energizedpower:basic_circuit
# Stellaris: moon and mars rock, desh and titanium
stellaris:astrum_vitreus_block [MA|AM] M=moon_stone A=amethyst_shard
stellaris:casus_astrum_dirt = dirt casus_astrum_stone
stellaris:dark_infected_dirt = lunar_dirt rotten_flesh
stellaris:lunar_dirt = dirt moon_stone
stellaris:lunar_stoned_wood_log = lunar_log moon_stone
stellaris:iced_magma_block = magma_block mars_stone blue_ice
stellaris:mars_ice = ice mars_stone
stellaris:mars_regolith = gravel mars_stone
stellaris:mars_sand = sand mars_stone
stellaris:moon_deepslate = deepslate moon_stone
stellaris:moon_polished_stone_brick_stairs [#..|##.|###] #=polished_moon_stone *4
stellaris:packed_ice_pillar = packed_ice packed_ice moon_stone
stellaris:polished_packed_ice = packed_ice moon_stone
stellaris:rusted_iron = iron_ingot iron_ingot mars_stone
stellaris:earth_globe [.M.|.D.|TTT] M=map D=blue_dye T=titanium_ingot
stellaris:moon_globe [.S.|SMS|TTT] S=moon_stone M=map T=titanium_ingot
stellaris:space_suit_diesel_tank_module_tier_2 [D.D|DTD|DDD] D=desh_ingot T=space_suit_diesel_tank_module_tier_1
stellaris:space_suit_hydrogen_tank_module_tier_2 [D.D|DTD|DDD] D=desh_ingot T=space_suit_hydrogen_tank_module_tier_1
# Forbidden Arcanus
forbidden_arcanus:asterite_block [###|###|###] #=asterite_ingot
forbidden_arcanus:aureal_wardstone [.A.|SDS|SSS] A=arcane_crystal S=stone D=deorum_ingot
forbidden_arcanus:corrupted_arcane_crystal_obelisk [C|C|S] C=corrupted_arcane_crystal S=polished_darkstone
forbidden_arcanus:draco_arcanus_scepter [..S|.D.|A..] S=dragon_scale D=deorum_ingot A=blaze_rod
forbidden_arcanus:draco_arcanus_staff [.SA|.DS|D..] S=dragon_scale D=deorum_ingot A=arcane_crystal
forbidden_arcanus:ectoplasm_bottle = glass_bottle corrupt_soul
forbidden_arcanus:edelwood_branch = edelwood_log edelwood_log
forbidden_arcanus:encapsulated_black_hole [OAO|ANA|OAO] O=obsidian A=arcane_crystal N=nether_star
forbidden_arcanus:mortar [D.D|SDS|.S.] D=deorum_nugget S=stone
# Dimensional Doors: its own thread and fabric
dimdoors:creepy_record = music_disc_13 world_thread ink_sac
dimdoors:they_stare_back_record = music_disc_13 world_thread ender_eye
dimdoors:white_void_record = music_disc_13 world_thread bone_meal
dimdoors:rift_key [.GG|.TG|T..] G=gold_ingot T=world_thread
dimdoors:rust = unravelled_fabric iron_nugget
# jewelry and utility blocks
diaithirworldsys:jewelry_jewelers_kit [.D.|GIG|PPP] D=diamond G=gold_ingot I=iron_ingot P=oak_planks
diaithirworldsys:jewelry_socket_mount [G.G|.D.] G=gold_ingot D=diamond
diaithirworldsys:simplemagnets_basic_demagnetization_coil [RCR|I.I] R=redstone C=comparator I=iron_ingot
diaithirworldsys:simplemagnets_advanced_demagnetization_coil [GRG|RBR|GRG] G=gold_ingot R=redstone_block B=simplemagnets_basic_demagnetization_coil
diaithirworldsys:utilitarian_magnet [R.L|ICI|III] R=redstone L=lapis_lazuli I=iron_ingot C=comparator
diaithirworldsys:utilitarian_tps_meter = clock comparator
diaithirworldsys:utilitarian_snad = sand sand brick
diaithirworldsys:utilitarian_red_snad = red_sand red_sand brick
diaithirworldsys:utilitarian_soul_snad = soul_sand soul_sand brick
diaithirworldsys:utilitarian_grrass = grass_block bone_meal brick
diaithirworldsys:utilitarian_cursed_grrass = utilitarian_grrass rotten_flesh
diaithirworldsys:utilitarian_drit = dirt bone_meal brick
diaithirworldsys:utilitarian_lapis_lamp = redstone_lamp lapis_lazuli brick
diaithirworldsys:utilitarian_inverted_lapis_lamp = redstone_lamp lapis_lazuli redstone_torch brick
diaithirworldsys:utilitarian_inverted_redstone_lamp = redstone_lamp redstone_torch brick
diaithirworldsys:utilitarian_no_raider_block = emerald cobblestone brick
diaithirworldsys:utilitarian_no_soliciting_banner = white_banner stick brick
diaithirworldsys:utilitarian_restraining_order = ink_sac feather brick
diaithirworldsys:utilitarian_slime_bucket = bowl slime_ball brick
diaithirworldsys:utilitarian_sound_muffler [WWW|WBW|WWW] W=white_wool B=brick
diaithirworldsys:utilitarian_tiny_charcoal = charcoal brick *8
diaithirworldsys:utilitarian_tiny_coal = coal brick *8
diaithirworldsys:utilitarian_trowel [BBB|.S.] B=brick S=stick
diaithirworldsys:utilitarian_unname_tag = string ink_sac brick
diaithirworldsys:utilitarian_well_behaved_dropper [BBB|B.B|BRB] B=brick R=redstone
diaithir_ages:leabhar_siubhail = leather feather
# guns, tools and gear of single mods
pointblank:fn40 [MMM|GCM|..M] M=gunmetal_ingot G=guninternals C=energizedpower:basic_circuit
pointblank:grenade [.M.|MGM|.C.] M=gunmetal_nugget G=gunpowder C=energizedpower:basic_circuit
pointblank:l96a1_hyperbeast = gunmetal_mesh lime_dye purple_dye energizedpower:basic_circuit
pointblank:m4a1_asiimov = gunmetal_mesh white_dye orange_dye energizedpower:basic_circuit
pointblank:m4sopmodii_bartender = gunmetal_mesh brown_dye red_dye energizedpower:basic_circuit
pointblank:p30l_compensator [MMM|.C.] M=gunmetal_nugget C=energizedpower:basic_circuit
pointblank:railriser [M.M|MCM] M=gunmetal_nugget C=energizedpower:basic_circuit
pointblank:stubbygrip [MCM|.M.|.M.] M=gunmetal_nugget C=energizedpower:basic_circuit
securitycraft:taser_powered = taser redstone_block energizedpower:basic_circuit
sfm:buffer [ICI|CRC|ICI] I=iron_ingot C=cable R=energizedpower:basic_circuit
laserbridges:laser_source_fullblock = laser_source_block iron_block
laserbridges:laser_fence_source_fullblock = laser_fence_source_block iron_block
powah:binding_card_dim = binding_card ender_eye
oritech:tainted_refinery [SPS|SRS|SSS] S=steel_ingot P=processing_unit R=refinery
diaithirbridges:amarlionna [C.C|CBC|CCC] C=copper_ingot B=energizedpower:basic_circuit
diaithirbridges:claochladairanalach [III|ICI|IBI] I=iron_ingot C=copper_block B=energizedpower:basic_circuit
diaithirbridges:claochladairdealain [ICI|CBC|ICI] I=iron_ingot C=copper_block B=energizedpower:basic_circuit
evilcraft:broom [..D|.P.|P..] D=dark_gem_crushed P=broom_part
evilcraft:redstone_grenade = dark_gem_crushed redstone gunpowder
relics_artifacts:ashen_idol [.G.|GSG|.I.] G=gold_ingot S=soul_sand I=iron_ingot
relics_artifacts:charged_core [IRI|RCR|IRI] I=iron_ingot R=redstone C=copper_block
illagerinvasion:magical_fire_charge = blaze_powder amethyst_shard iron_ingot
iceandfire:dread_knight_sword = dread_sword dread_shard
iceandfire:dread_queen_sword = dread_knight_sword dread_shard dread_shard
iceandfire:dread_queen_staff [..D|.S.|S..] D=dread_shard S=stick
iceandfire:fishing_spear = iron_spear fishing_rod diamond
theaurorian:keepers_amulet [.S.|S.S|.M.] S=string M=moonstone_ingot
theaurorian:knight_helmet = cerulean_helmet moonstone_ingot
theaurorian:knight_chestplate = cerulean_chestplate moonstone_ingot
theaurorian:knight_leggings = cerulean_leggings moonstone_ingot
theaurorian:knight_boots = cerulean_boots moonstone_ingot
theaurorian:moon_temple_stairs = stone_brick_stairs moonstone_ingot
tropicraft:exploding_coconut = coconut blaze_powder brick
twilightforest:four_leaf_clover = clover_patch clover_patch iron_ingot
twilightforest:magic_painting = painting liveroot iron_ingot
aerialhell:ruby_shard = ruby *4
chronodawn:reversing_time_sandstone = temporal_sandstone clock
codedefinedgui:attribute_filter = leather string flint
betterarcheology:music_disc_swings = music_disc_13 brown_dye iron_ingot
betterarcheology:radiance_totem = totem_of_undying emerald iron_ingot
ribbits:maraca = bamboo wheat_seeds brick
structurize:blockbarreldeco_standing = barrel brick
structurize:blockbarreldeco_onside = barrel brick stick
tropicraft:music_disc_buried_treasure = music_disc_13 brown_dye brick
tropicraft:music_disc_low_tide = music_disc_13 green_dye brick
tropicraft:music_disc_summering = music_disc_13 cyan_dye brick
tropicraft:music_disc_the_tribe = music_disc_cat green_dye brick
tropicraft:fire_helmet = copper_helmet blaze_powder
tropicraft:fire_chestplate = copper_chestplate blaze_powder
tropicraft:fire_leggings = copper_leggings blaze_powder
tropicraft:fire_boots = copper_boots blaze_powder
neovitae:explosive_powder = gunpowder hellforged_dust
neovitae:primitive_explosive_cell = tnt explosive_powder
neovitae:hellforged_explosive_cell = primitive_explosive_cell ingot_hellforged
neovitae:deus_explosive_cell = hellforged_explosive_cell demonite_fragment
neovitae:mimic [DDD|DCD|DDD] D=dungeon_stone C=chest
wu:ancient_leather_shield [LBL|LLL|.L.] L=leather B=bone
wu:ancient_stone_knive = stone_sword flint
wu:atrils_arid_rune = stone sand
wu:atrils_frozen_rune = stone ice
wu:atrils_slime_rune = stone slime_ball
kattersstructures:the_beast_within [.N.|.N.|.R.] N=nether_star R=blaze_rod
kattersstructures:the_soul_siphon [E.E|.T.|.R.] E=echo_shard T=totem_of_undying R=blaze_rod
kattersstructures:the_staff_of_ages [.H.|.N.|.R.] H=heart_of_the_sea N=nether_star R=blaze_rod
kattersstructures:weather_shaper [.H.|HNH|.R.] H=heart_of_the_sea N=nether_star R=blaze_rod
aquaculture:quartz_hook [.M.|MSM|.M.] M=quartz S=string
aquaculture:glowstone_hook [.M.|MSM|.M.] M=glowstone_dust S=string
aquaculture:soul_sand_hook [.M.|MSM|.M.] M=soul_sand S=string
aquaculture:obsidian_hook [.M.|MSM|.M.] M=obsidian S=string
aquaculture:double_obsidian_hook = obsidian_hook obsidian_hook
aquaculture:obsidian_note_hook = obsidian_hook note_block
aquaculture:worm = dirt rotten_flesh
mca:letter = feather brick
framedblocks:framing_saw_pattern = framed_cube flint
natures_spirit:olive_branch = olive_leaves stick
betternether:rubeus_cone = rubeus_leaves rubeus_leaves
apothic_enchanting:infused_endshelf = infused_hellshelf infused_seashelf
netherex:glowing_obsidian = obsidian glowstone iron_ingot
eternal_starlight:blazing_starcore_block = starcore_block blaze_powder
eternal_starlight:golden_grass_block = fantasy_grass_block golden_grass
mysticalagriculture:infusion_crystal [P.P|.D.|P.P] P=prosperity_shard D=diamond
'''

# ids smelted or broken down into something useful instead of being crafted
CONSUME = {
    'aerialhell:ruby_ore': ('smelt', 'aerialhell:ruby'),
    'aerialhell:volucite_ore': ('smelt', 'aerialhell:volucite_shard'),
    'aerialhell:fluorite_ore': ('smelt', 'aerialhell:fluorite'),
    'aerialhell:smoky_quartz_ore': ('smelt', 'aerialhell:smoky_quartz'),
    'aerialhell:magmatic_gel_ore': ('smelt', 'aerialhell:magmatic_gel'),
    'aerialhell:obsidian_ore': ('smelt', 'aerialhell:obsidian_shard'),
    'diaithirworldsys:jewelry_gem_vein': ('smelt', 'diaithirworldsys:jewelry_citrine'),
    'diaithirworldsys:jewelry_deepslate_gem_vein': ('smelt', 'diaithirworldsys:jewelry_citrine'),
    'neovitae:copper_fragment': ('smelt', 'minecraft:copper_nugget'),
    'neovitae:iron_fragment': ('smelt', 'minecraft:iron_nugget'),
    'neovitae:gold_fragment': ('smelt', 'minecraft:gold_nugget'),
    'neovitae:netherite_scrap_fragment': ('eat', 'minecraft:netherite_scrap', 1, 4),
    'rftoolsbase:dimensionalshard_end': ('smelt', 'rftoolsbase:dimensionalshard'),
    'rftoolsbase:dimensionalshard_nether': ('smelt', 'rftoolsbase:dimensionalshard'),
    'aerialhell:giant_ganoderma_applanatum_block': ('eat', 'aerialhell:ganoderma_applanatum_piece', 4),
}
# made by one of the CONSUME entries, so they need no recipe of their own
MADE = {v[1] for v in CONSUME.values() if not v[1].startswith('minecraft:')}


def _lines():
    for line in _RECIPES.strip().splitlines():
        if not line.startswith('#'):
            yield line
    for wood in ('acacia', 'bamboo', 'birch', 'cherry', 'crimson', 'dark_oak', 'jungle', 'mangrove', 'pale_oak', 'spruce',
                 'warped', 'aurum', 'edelwood'):
        yield (f'forbidden_arcanus:{wood}_wand [..E|.D.|A..] E=arcane_crystal D=deorum_ingot A={wood}_planks')
    for dye in ('black', 'blue', 'green', 'red'):
        yield f'aerialhell:{dye}_slippery_sand_glass [###|#D#|###] #=slippery_sand_glass D={dye}_dye *8'
        yield f'aerialhell:{dye}_slippery_sand_glass_pane [###|###] #={dye}_slippery_sand_glass *16'
    for dye in DYES:
        if dye not in ('yellow', 'purple', 'blue', 'brown', 'green', 'red'):   # the mod ships these six
            yield f'stellaris:{dye}_can [N|D|N] N=titanium_nugget D={dye}_dye'
    for hue in DYES:
        for kind, extra in (('', 'string'), ('trapped_', 'flint')):
            yield f'diaithirworldsys:utilitarian_{hue}_{kind}soliciting_carpet = {hue}_carpet {extra} brick'
    for school, theme in (('arcane', 'amethyst_shard'), ('archer', 'arrow'), ('attack', 'flint'), ('crit', 'emerald'),
                          ('dex', 'feather'), ('fire', 'blaze_powder'), ('frost', 'snowball'),
                          ('healing', 'glistering_melon_slice'), ('spell', 'lapis_lazuli'), ('tank', 'iron_block')):
        yield f'diaithirworldsys:jewelry_unique_{school}_ring = jewelry:gold_ring {theme} diamond'
        yield f'diaithirworldsys:jewelry_unique_{school}_necklace = gold_ingot gold_ingot gold_ingot {theme} diamond'
    for tier in ('inferium', 'prudentium', 'tertium', 'imperium', 'supremium', 'awakened_supremium'):
        yield f'mysticalagriculture:{tier}_staff [..I|.S.|S..] I={tier}_ingot S=stick'
    # RFTools modules share a frame: the thing it reads, two iron, a circuit, redstone
    for name, thing in (('button', 'stone_button'), ('clock', 'clock'), ('computer', 'comparator'), ('counter', 'repeater'),
                        ('fluid', 'bucket'), ('inventory', 'chest'), ('machineinformation', 'observer'),
                        ('redstone', 'redstone_torch')):
        yield f'rftoolsutility:{name}_module [.X.|ICI|.R.] X={thing} I=iron_ingot C=energizedpower:basic_circuit R=redstone'
    yield 'rftoolsutility:redstone_information [.X.|ICI|.R.] X=redstone_torch I=gold_ingot C=energizedpower:basic_circuit R=redstone'
    for name in ('counter', 'energy', 'fluid', 'inventory'):
        base = 'redstone_block' if name == 'energy' else f'{name}_module'
        yield f'rftoolsutility:{name}plus_module = {base} diamond energizedpower:basic_circuit'


def recipes(items):
    """item -> (kind, payload, count) with every ingredient resolved to a full id."""
    def full(name, own):
        if ':' in name:
            return name
        return f'{own}:{name}' if f'{own}:{name}' in items else f'minecraft:{name}'

    out = {}
    for line in _lines():
        line, _, n = line.partition(' *')
        target, rest = line.split(' ', 1)
        own, n = target.split(':')[0], int(n or 1)
        if rest.startswith('['):
            grid, _, pairs = rest[1:].partition('] ')
            key = {k: full(v, own) for k, v in (p.split('=') for p in pairs.split())}
            out[target] = ('shaped', ([r.replace('.', ' ') for r in grid.split('|') if r.strip('.')], key), n)
        else:
            op, *ins = rest.split()
            kind = {'=': 'shapeless', '<': 'smelt', '|': 'cut'}[op]
            out[target] = (kind, [full(x, own) for x in ins], n)
    return out


def no_recipe(i):
    """(class, reason) when nobody should be able to craft i."""
    return next(((cls, why) for pat, cls, why in NO_RECIPE if re.fullmatch(pat, i)), None)
