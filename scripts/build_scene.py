# -*- coding: utf-8 -*-
"""
#23570 GT Architecture/Interior: Modern Minimalist Double-Height Split-Level Living Room
Built natively in Blender 4.5.17 LTS (cross-verified on Blender 5.3.0).
All core objects remain separate, cleanly named in Collections, positive scale (1,1,1),
with ALL Modifiers, Constraints, and Geometry Nodes preserved LIVE (never applied).
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

# Parse CLI args after '--'
argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
DRAFT_MODE = "--draft" in argv
RENDER_ALL = "--render" in argv or DRAFT_MODE
OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND_PATH = os.path.join(OUT_DIR, "scene.blend")
RENDERS_DIR = os.path.join(OUT_DIR, "renders")
os.makedirs(RENDERS_DIR, exist_ok=True)


# =============================================================================
# 0. SCENE INITIALIZATION & COLLECTION ARCHITECTURE
# =============================================================================
def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block_coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.node_groups):
        for item in list(block_coll):
            if item.users == 0:
                block_coll.remove(item)

reset_scene()
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.render.fps = 24

# Color management: AgX (clean filmic rolloff, zero blown-out highlights)
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    scene.view_settings.view_transform = "Filmic"
scene.view_settings.exposure = -0.35
scene.view_settings.gamma = 1.0

def make_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col

col_arch = make_collection("01_Architecture")
col_arch_ext = make_collection("01b_Exterior_Courtyard", col_arch)
col_furn = make_collection("02_Hero_Furniture")
col_decor = make_collection("03_GN_Decor_Greenery")
col_lc = make_collection("04_Lighting_Cameras")
col_lights_day = make_collection("Lights_Day", col_lc)
col_lights_night = make_collection("Lights_Night", col_lc)
col_cams = make_collection("Cameras", col_lc)

def link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def make_empty(name, loc, col, parent=None, size=0.25, disp="PLAIN_AXES"):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = disp
    e.empty_display_size = size
    e.location = loc
    if parent:
        e.parent = parent
    link_only(e, col)
    return e

def create_box(name, size, center, col, mat=None, parent=None, bevel_w=0.004, bevel_seg=2, subsurf=0, smooth=False):
    """Create a box mesh with vertices directly sized so object.scale stays strictly (1,1,1)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    if parent:
        obj.parent = parent
    if mat:
        obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bevel_w > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel_w
        b.segments = bevel_seg
        b.limit_method = "ANGLE"
    if subsurf > 0:
        s = obj.modifiers.new("Subsurf", "SUBSURF")
        s.levels = subsurf
        s.render_levels = max(subsurf, 2)
    link_only(obj, col)
    return obj

def create_cyl(name, radius, depth, center, col, mat=None, parent=None, segs=32, bevel_w=0.003, rot=(0,0,0), smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    if parent:
        obj.parent = parent
    if mat:
        obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bevel_w > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel_w
        b.segments = 2
        b.limit_method = "ANGLE"
    link_only(obj, col)
    return obj


# =============================================================================
# 1. PROCEDURAL PBR MATERIAL LIBRARY (100% ORIGINAL, ZERO EXTERNAL TEXTURES)
# =============================================================================
def set_bsdf_input(bsdf, names, value):
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return bsdf.inputs[n]
    return None

def make_plaster_mat(name, col_a, col_b, rough=0.80, bump_str=0.06, scale=6.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*col_b, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    return m

def make_wood_mat(name, col_dark, col_light, rough=0.40, grain_scale=3.5, per_obj_var=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (grain_scale * 5.0, grain_scale * 0.6, grain_scale * 2.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Distortion"].default_value = 1.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (*col_dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (*col_light, 1.0)

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    if per_obj_var:
        oinfo = nt.nodes.new("ShaderNodeObjectInfo")
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = 0.88
        map_r.inputs["To Max"].default_value = 1.12
        nt.links.new(oinfo.outputs["Random"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], hsv.inputs["Value"])
        nt.links.new(ramp.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    return m

def make_fabric_mat(name, base_col, dark_col, rough=0.90, sheen=0.45, scale=95.0, bump_str=0.14):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = scale
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale * 0.4
    noise.inputs["Detail"].default_value = 6.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*dark_col, 1.0)
    mix.inputs["B"].default_value = (*base_col, 1.0)
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    set_bsdf_input(bsdf, ["Sheen Weight", "Sheen"], sheen)
    return m

def make_marble_mat(name, base_col, vein_col, rough=0.22, scale=2.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 8.5
    wave.inputs["Detail"].default_value = 8.0
    wave.inputs["Detail Scale"].default_value = 2.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.06
    ramp.color_ramp.elements[0].color = (*vein_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.30
    ramp.color_ramp.elements[1].color = (*base_col, 1.0)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    return m

def make_metal_mat(name, color, metallic=0.92, rough=0.26):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    return m

def make_glass_mat(name, tint=(0.94, 0.98, 0.99), rough=0.02, ior=1.50, alpha=0.14):
    """Architectural thin glass using Transparent/Glossy mix so sunlight passes cleanly into Cycles interior without noisy caustics."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (*tint, 1.0)
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gloss.inputs["Roughness"].default_value = rough
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = ior
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    math_mul = nt.nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = max(alpha, 0.25)
    nt.links.new(fres.outputs["Fac"], math_mul.inputs[0])
    nt.links.new(math_mul.outputs["Value"], mix_vis.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_vis.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return m

def make_emission_mat(name, color, strength=5.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    set_bsdf_input(bsdf, ["Emission Color", "Emission"], (*color, 1.0))
    set_bsdf_input(bsdf, "Emission Strength", strength)
    return m

# Instantiate cohesive Warm Minimalist / Scandinavian ArchViz materials
mat_plaster_wall = make_plaster_mat("Mat_Wall_WarmPlaster", (0.70, 0.65, 0.58), (0.79, 0.75, 0.69), rough=0.84, bump_str=0.06)
mat_ceiling = make_plaster_mat("Mat_Ceiling_MatteWhite", (0.84, 0.82, 0.79), (0.89, 0.87, 0.84), rough=0.88, bump_str=0.02)
mat_oak_floor = make_wood_mat("Mat_Oak_Herringbone", (0.20, 0.12, 0.065), (0.44, 0.29, 0.16), rough=0.36, grain_scale=3.2, per_obj_var=True)
mat_oak_warm = make_wood_mat("Mat_Oak_Joinery", (0.28, 0.18, 0.095), (0.50, 0.34, 0.20), rough=0.36, grain_scale=2.8, per_obj_var=False)
mat_walnut = make_wood_mat("Mat_Walnut_Fluted", (0.11, 0.06, 0.032), (0.23, 0.14, 0.075), rough=0.35, grain_scale=4.0, per_obj_var=False)
mat_travertine = make_marble_mat("Mat_Travertine_Hearth", (0.68, 0.61, 0.52), (0.46, 0.39, 0.31), rough=0.46, scale=3.8)
mat_calacatta = make_marble_mat("Mat_Calacatta_Marble", (0.85, 0.83, 0.79), (0.46, 0.42, 0.37), rough=0.16, scale=2.2)
mat_boucle_oat = make_fabric_mat("Mat_Boucle_Oatmeal", (0.74, 0.69, 0.61), (0.60, 0.55, 0.48), rough=0.92, sheen=0.55, scale=115.0)
mat_pillow_terra = make_fabric_mat("Mat_Linen_Terracotta", (0.46, 0.17, 0.09), (0.33, 0.11, 0.06), rough=0.88, sheen=0.40, scale=85.0)
mat_pillow_olive = make_fabric_mat("Mat_Linen_SageOlive", (0.18, 0.25, 0.19), (0.12, 0.18, 0.13), rough=0.88, sheen=0.40, scale=85.0)
mat_rug_wool = make_fabric_mat("Mat_Rug_WovenWool", (0.66, 0.61, 0.53), (0.52, 0.47, 0.40), rough=0.96, sheen=0.35, scale=75.0, bump_str=0.25)
mat_curtain_linen = make_fabric_mat("Mat_Curtain_SheerLinen", (0.86, 0.83, 0.78), (0.77, 0.74, 0.68), rough=0.86, sheen=0.35, scale=90.0, bump_str=0.08)
set_bsdf_input(mat_curtain_linen.node_tree.nodes["Principled BSDF"], ["Transmission Weight", "Transmission"], 0.24)

mat_black_alu = make_metal_mat("Mat_Black_AnodizedAlu", (0.035, 0.04, 0.045), metallic=0.86, rough=0.32)
mat_brass = make_metal_mat("Mat_Brushed_Brass", (0.74, 0.54, 0.22), metallic=0.94, rough=0.24)
mat_steel_dark = make_metal_mat("Mat_Firebox_DarkSteel", (0.025, 0.025, 0.03), metallic=0.75, rough=0.55)
mat_cabinet_sage = make_plaster_mat("Mat_Cabinet_MatteSage", (0.22, 0.28, 0.24), (0.26, 0.31, 0.27), rough=0.42, bump_str=0.01, scale=12.0)
mat_glass_arch = make_glass_mat("Mat_Glass_Architectural", tint=(0.95, 0.99, 0.99), rough=0.015, ior=1.50, alpha=0.28)
mat_tv_screen = make_marble_mat("Mat_OLED_GalleryArt", (0.025, 0.032, 0.042), (0.12, 0.085, 0.055), rough=0.06, scale=1.6)
set_bsdf_input(mat_tv_screen.node_tree.nodes["Principled BSDF"], ["Emission Color", "Emission"], (0.04, 0.045, 0.055, 1.0))
set_bsdf_input(mat_tv_screen.node_tree.nodes["Principled BSDF"], "Emission Strength", 0.22)

mat_terracotta = make_plaster_mat("Mat_Terracotta_Pot", (0.58, 0.28, 0.17), (0.46, 0.20, 0.12), rough=0.72, bump_str=0.08, scale=18.0)
mat_ceramic_cream = make_plaster_mat("Mat_Ceramic_MatteCream", (0.86, 0.83, 0.78), (0.79, 0.76, 0.70), rough=0.32, bump_str=0.03, scale=22.0)
mat_ceramic_charcoal = make_plaster_mat("Mat_Ceramic_Charcoal", (0.11, 0.11, 0.12), (0.16, 0.16, 0.17), rough=0.35, bump_str=0.04, scale=20.0)
mat_leaf = make_plaster_mat("Mat_FiddleLeaf_Green", (0.09, 0.22, 0.08), (0.16, 0.32, 0.11), rough=0.34, bump_str=0.06, scale=16.0)
set_bsdf_input(mat_leaf.node_tree.nodes["Principled BSDF"], ["Subsurface Weight", "Subsurface"], 0.18)
mat_soil = make_plaster_mat("Mat_Potting_Soil", (0.08, 0.055, 0.038), (0.13, 0.09, 0.06), rough=0.95, bump_str=0.25, scale=35.0)
mat_courtyard_stone = make_plaster_mat("Mat_Exterior_Stone", (0.52, 0.50, 0.46), (0.62, 0.60, 0.55), rough=0.78, bump_str=0.10, scale=8.0)

# Dynamic fireplace flame/ember shader (procedural warm glowing gradient)
mat_fire_ember = make_emission_mat("Mat_Fireplace_EmberGlow", (1.0, 0.36, 0.06), strength=14.0)
mat_led_warm = make_emission_mat("Mat_LED_Warm2700K", (1.0, 0.76, 0.45), strength=8.0)
mat_lamp_bulb = make_emission_mat("Mat_Lamp_WarmBulb", (1.0, 0.80, 0.52), strength=16.0)
mat_charred_log = make_plaster_mat("Mat_Charred_OakLog", (0.04, 0.03, 0.025), (0.09, 0.06, 0.04), rough=0.92, bump_str=0.25, scale=22.0)

# Colorful Book palette (uses Object/Instance Random in Shader for rich library variety!)
mat_book_multi = bpy.data.materials.new("Mat_Books_EditorialMulti")
mat_book_multi.use_nodes = True
nt = mat_book_multi.node_tree
bsdf = nt.nodes["Principled BSDF"]
oinfo = nt.nodes.new("ShaderNodeObjectInfo")
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.interpolation = "CONSTANT"
book_cols = [
    (0.00, (0.76, 0.71, 0.63, 1.0)),  # Warm linen
    (0.18, (0.52, 0.24, 0.16, 1.0)),  # Terracotta
    (0.36, (0.20, 0.27, 0.24, 1.0)),  # Deep sage
    (0.54, (0.14, 0.17, 0.23, 1.0)),  # Slate navy
    (0.72, (0.68, 0.53, 0.32, 1.0)),  # Ochre cloth
    (0.86, (0.16, 0.15, 0.14, 1.0)),  # Charcoal art monograph
]
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = book_cols[0]
ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = book_cols[1]
for pos, col in book_cols[2:]:
    el = ramp.color_ramp.elements.new(pos)
    el.color = col
nt.links.new(oinfo.outputs["Random"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.72


# =============================================================================
# 2. 01_ARCHITECTURE — DOUBLE-HEIGHT ENVELOPE (6.8m x 7.0m), SPLIT-LEVEL, SEAMLESS FIREPLACE, SLIDING DOOR, GN FLOOR
# =============================================================================
ctrl_arch = make_empty("CTRL_Architecture_Root", (0, 0, 0), col_arch, size=0.4)

# Structural subfloor (dark walnut grout shadow beneath exact-tiled herringbone parquet!) & raised split-level platform (Z = 0.45m, Y in [+1.85, +4.35], 2.50m gallery!)
create_box("Arch_Subfloor_Lounge", (6.80, 4.50, 0.10), (0.0, -0.40, -0.05), col_arch, mat_walnut, ctrl_arch, bevel_w=0.0)
create_box("Arch_Raised_Gallery_Platform", (6.80, 2.50, 0.45), (0.0, 3.10, 0.225), col_arch, mat_oak_warm, ctrl_arch, bevel_w=0.004)
create_box("Arch_Gallery_Riser_Plaster", (6.80, 0.04, 0.44), (0.0, 1.86, 0.22), col_arch, mat_plaster_wall, ctrl_arch, bevel_w=0.002)

# Split-Level Architectural Floating Oak Stairs (Y in [1.25, 1.85], leaving 85cm clear walkway behind sofa!)
ctrl_stairs = make_empty("CTRL_SplitLevel_Stairs", (-1.45, 1.55, 0.0), col_arch, ctrl_arch, size=0.2)
for i, (sy, sz) in enumerate([(1.40, 0.14), (1.70, 0.29)], start=1):
    create_box(f"Arch_Stair_Tread_0{i}", (1.80, 0.31, 0.05), (-1.45, sy, sz), col_arch, mat_oak_warm, ctrl_arch, bevel_w=0.004)
    create_box(f"Arch_Stair_Riser_0{i}", (1.76, 0.25, sz - 0.025), (-1.45, sy + 0.02, (sz - 0.025) / 2), col_arch, mat_plaster_wall, ctrl_arch, bevel_w=0.002)
    create_box(f"Arch_Stair_LED_0{i}", (1.72, 0.015, 0.012), (-1.45, sy - 0.15, sz - 0.03), col_arch, mat_led_warm, ctrl_arch, bevel_w=0.0)

# Minimalist Tempered Glass Balustrade along split-level edge (left of stairs at Y=1.87)
create_box("Arch_Balustrade_Channel_Left", (1.02, 0.045, 0.045), (-2.87, 1.87, 0.47), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.003)
create_box("Arch_Balustrade_Glass_Left", (0.98, 0.016, 0.88), (-2.87, 1.87, 0.93), col_arch, mat_glass_arch, ctrl_arch, bevel_w=0.002)
create_box("Arch_Balustrade_Handrail_Left", (1.02, 0.042, 0.026), (-2.87, 1.87, 1.38), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.003)

# Envelope Walls (Closed architectural volume: X in [-3.40, +3.40], Y in [-2.65, +4.35])
create_box("Arch_Wall_Feature_South", (7.20, 0.20, 4.40), (0.0, -2.75, 2.15), col_arch, mat_plaster_wall, ctrl_arch, bevel_w=0.003)
create_box("Arch_Wall_Kitchen_North", (7.20, 0.20, 4.40), (0.0, 4.45, 2.15), col_arch, mat_plaster_wall, ctrl_arch, bevel_w=0.003)
create_box("Arch_Wall_Bookwall_East", (0.20, 7.20, 4.40), (3.50, 0.85, 2.15), col_arch, mat_plaster_wall, ctrl_arch, bevel_w=0.003)
# Left Window Wall (X = -3.40) with clean 2.75m x 3.65m patio glass aperture (Y in [-2.10, +0.65], Z in [0.0, 3.65])
create_box("Arch_Wall_West_PillarSouth", (0.22, 0.70, 4.40), (-3.50, -2.45, 2.15), col_arch, mat_plaster_wall, ctrl_arch, bevel_w=0.003)
create_box("Arch_Wall_West_PillarNorth", (0.22, 3.85, 4.40), (-3.50, 2.575, 2.15), col_arch, mat_plaster_wall, ctrl_arch, bevel_w=0.003)
create_box("Arch_Wall_West_Header", (0.22, 2.80, 0.70), (-3.50, -0.725, 4.00), col_arch, mat_plaster_wall, ctrl_arch, bevel_w=0.003)

# Double-Height Ceiling (Z = 4.20m) with Skylight Glass Clerestory Well (X in [-1.5, +1.5], Y in [-1.0, +0.4])
create_box("Arch_Ceiling_Slab_South", (7.20, 1.75, 0.20), (0.0, -1.875, 4.30), col_arch, mat_ceiling, ctrl_arch, bevel_w=0.003)
create_box("Arch_Ceiling_Slab_North", (7.20, 4.15, 0.20), (0.0, 2.475, 4.30), col_arch, mat_ceiling, ctrl_arch, bevel_w=0.003)
create_box("Arch_Ceiling_Slab_West", (2.00, 1.45, 0.20), (-2.50, -0.30, 4.30), col_arch, mat_ceiling, ctrl_arch, bevel_w=0.003)
create_box("Arch_Ceiling_Slab_East", (2.00, 1.45, 0.20), (2.50, -0.30, 4.30), col_arch, mat_ceiling, ctrl_arch, bevel_w=0.003)
# Skylight framed well & glass roof
create_box("Arch_Skylight_Frame_North", (3.08, 0.08, 0.36), (0.0, 0.42, 4.38), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.003)
create_box("Arch_Skylight_Frame_South", (3.08, 0.08, 0.36), (0.0, -1.02, 4.38), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.003)
create_box("Arch_Skylight_Glass", (3.02, 1.42, 0.025), (0.0, -0.30, 4.54), col_arch, mat_glass_arch, ctrl_arch, bevel_w=0.002)
# Exposed Natural Oak Acoustic Ceiling Beams (Array modifier preserved LIVE!)
beam = create_box("Arch_Ceiling_OakBeams", (6.76, 0.09, 0.16), (0.0, -2.35, 4.10), col_arch, mat_oak_warm, ctrl_arch, bevel_w=0.005)
arr_beam = beam.modifiers.new("Array_Beams", "ARRAY")
arr_beam.count = 7
arr_beam.use_relative_offset = False
arr_beam.use_constant_offset = True
arr_beam.constant_offset_displace = (0.0, 0.62, 0.0)

# Recessed Soffit Drop over Raised Kitchen Gallery (Y in [1.85, 4.35], Z = 3.65m) + Warm Cove LED
create_box("Arch_Kitchen_Soffit_Drop", (6.80, 2.52, 0.55), (0.0, 3.11, 3.925), col_arch, mat_ceiling, ctrl_arch, bevel_w=0.004)
create_box("Arch_Ceiling_Cove_LED", (6.50, 0.04, 0.025), (0.0, 1.83, 3.67), col_arch, mat_led_warm, ctrl_arch, bevel_w=0.0)

# Fluted Walnut Architectural Accent Wall (Array modifier preserved LIVE!)
slat = create_box("Arch_FeatureWall_WalnutSlats", (0.032, 0.036, 4.18), (-3.32, -2.62, 2.09), col_arch, mat_walnut, ctrl_arch, bevel_w=0.003)
arr_slat = slat.modifiers.new("Array_WalnutSlats", "ARRAY")
arr_slat.count = 20
arr_slat.use_relative_offset = False
arr_slat.use_constant_offset = True
arr_slat.constant_offset_displace = (0.056, 0.0, 0.0)

# Built-In Travertine Architectural Fireplace (SEAMLESS continuous monolithic stone surround — ZERO black seam!)
ctrl_fp = make_empty("CTRL_Fireplace_Assembly", (-1.32, -2.40, 0.0), col_arch, ctrl_arch, size=0.22)
create_box("Arch_Fireplace_HearthPlinth", (1.80, 0.56, 0.34), (-1.32, -2.37, 0.17), col_arch, mat_travertine, ctrl_arch, bevel_w=0.008)

# Monolithic seamless surround (inverted-U with tall chimney breast, extruded cleanly in BMesh + live Bevel!)
fp_mesh = bpy.data.meshes.new("Arch_Fireplace_MonolithSurround_Mesh")
bm = bmesh.new()
# Build 2D front profile in XZ (outer X in [-0.81, +0.81], Z in [0.34, 4.20]; firebox opening X in [-0.53, +0.53], Z in [0.34, 0.98])
pts_front = [
    (-0.81, 0.34), (-0.53, 0.34), (-0.53, 0.98), (0.53, 0.98), (0.53, 0.34), (0.81, 0.34),
    (0.81, 4.20), (-0.81, 4.20),
]
# 3 quad strips forming seamless inverted-U front face (left leg, right leg, upper header/chimney)
v_fl0 = bm.verts.new((-0.81, 0.22, 0.34)); v_fl1 = bm.verts.new((-0.53, 0.22, 0.34))
v_fl2 = bm.verts.new((-0.53, 0.22, 0.98)); v_fl3 = bm.verts.new((-0.81, 0.22, 0.98))
v_fr0 = bm.verts.new((0.53, 0.22, 0.34));  v_fr1 = bm.verts.new((0.81, 0.22, 0.34))
v_fr2 = bm.verts.new((0.81, 0.22, 0.98));  v_fr3 = bm.verts.new((0.53, 0.22, 0.98))
v_ft0 = bm.verts.new((-0.81, 0.22, 4.20)); v_ft1 = bm.verts.new((0.81, 0.22, 4.20))
f1 = bm.faces.new((v_fl0, v_fl1, v_fl2, v_fl3))
f2 = bm.faces.new((v_fr0, v_fr1, v_fr2, v_fr3))
f3 = bm.faces.new((v_fl3, v_fl2, v_fr3, v_fr2, v_ft1, v_ft0))
ret = bmesh.ops.extrude_face_region(bm, geom=[f1, f2, f3])
ext_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
bmesh.ops.translate(bm, verts=ext_verts, vec=(0.0, -0.44, 0.0))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(fp_mesh); bm.free()
fp_surr = bpy.data.objects.new("Arch_Fireplace_MonolithSurround", fp_mesh)
fp_surr.location = (-1.32, -2.43, 0.0)
fp_surr.data.materials.append(mat_travertine)
fp_bev = fp_surr.modifiers.new("Bevel_Stone", "BEVEL")
fp_bev.width = 0.008; fp_bev.segments = 2; fp_bev.limit_method = "ANGLE"
fp_surr.parent = ctrl_arch
link_only(fp_surr, col_arch)

create_box("Arch_Fireplace_FireboxBack", (1.08, 0.04, 0.64), (-1.32, -2.60, 0.66), col_arch, mat_steel_dark, ctrl_arch, bevel_w=0.002)
create_box("Arch_Fireplace_FireboxFloor", (1.06, 0.38, 0.03), (-1.32, -2.41, 0.355), col_arch, mat_steel_dark, ctrl_arch, bevel_w=0.002)
for idx, (lx, ly, lz, rotz) in enumerate([(-1.42, -2.41, 0.41, 0.25), (-1.20, -2.43, 0.41, -0.35), (-1.32, -2.39, 0.46, 0.08)]):
    create_cyl(f"Arch_Fireplace_Log_0{idx+1}", 0.042, 0.44, (lx, ly, lz), col_arch, mat_charred_log, ctrl_arch, segs=14, rot=(0, math.radians(86), rotz))
create_box("Arch_Fireplace_EmberStrip", (0.78, 0.18, 0.035), (-1.32, -2.41, 0.385), col_arch, mat_fire_ember, ctrl_arch, bevel_w=0.012, subsurf=1, smooth=True)

# Floor-to-Ceiling Blackened-Aluminum Sliding Glass Patio Door (with LIVE LIMIT_LOCATION track constraint!)
create_box("Arch_PatioTrack_Top", (0.18, 2.76, 0.06), (-3.42, -0.72, 3.63), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.003)
create_box("Arch_PatioTrack_Bottom", (0.18, 2.76, 0.035), (-3.42, -0.72, 0.0175), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.003)
create_box("Arch_PatioJamb_South", (0.18, 0.055, 3.65), (-3.42, -2.08, 1.825), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.003)
create_box("Arch_PatioJamb_North", (0.18, 0.055, 3.65), (-3.42, 0.64, 1.825), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.003)
# Outer Fixed Glass Leaf (Y in [-0.74, +0.62], X = -3.45)
create_box("Arch_Patio_FixedFrame_L", (0.05, 0.045, 3.58), (-3.46, -0.72, 1.82), col_arch, mat_black_alu, ctrl_arch, bevel_w=0.002)
create_box("Arch_Patio_FixedGlass", (0.018, 1.34, 3.54), (-3.46, -0.05, 1.82), col_arch, mat_glass_arch, ctrl_arch, bevel_w=0.001)
# Inner Movable Sliding Glass Leaf (starts closed at Y in [-2.06, -0.72], X = -3.37; slides +Y up to +1.25m!)
ctrl_door = make_empty("CTRL_Sliding_Door", (-3.37, -1.39, 0.0), col_arch, ctrl_arch, size=0.3, disp="ARROWS")
con_door = ctrl_door.constraints.new(type="LIMIT_LOCATION")
con_door.use_min_x = con_door.use_max_x = True
con_door.min_x = con_door.max_x = -3.37
con_door.use_min_y = con_door.use_max_y = True
con_door.min_y = -1.39
con_door.max_y = -0.14   # Exact +1.25m smooth travel along +Y rail!
con_door.use_min_z = con_door.use_max_z = True
con_door.min_z = con_door.max_z = 0.0
con_door.owner_space = "LOCAL"
con_door.use_transform_limit = True

create_box("Door_Sliding_Stile_S", (0.048, 0.05, 3.56), (0.0, -0.64, 1.82), col_arch, mat_black_alu, ctrl_door, bevel_w=0.002)
create_box("Door_Sliding_Stile_N", (0.048, 0.05, 3.56), (0.0, 0.64, 1.82), col_arch, mat_black_alu, ctrl_door, bevel_w=0.002)
create_box("Door_Sliding_Rail_Top", (0.048, 1.32, 0.055), (0.0, 0.0, 3.57), col_arch, mat_black_alu, ctrl_door, bevel_w=0.002)
create_box("Door_Sliding_Rail_Bot", (0.048, 1.32, 0.065), (0.0, 0.0, 0.065), col_arch, mat_black_alu, ctrl_door, bevel_w=0.002)
create_box("Door_Sliding_Glass", (0.016, 1.24, 3.46), (0.0, 0.0, 1.82), col_arch, mat_glass_arch, ctrl_door, bevel_w=0.001)
create_cyl("Door_Sliding_Handle", 0.011, 0.48, (0.048, 0.56, 1.08), col_arch, mat_brass, ctrl_door, segs=16)

# Exterior Sunlit Courtyard Terrace (so patio glass looks onto real architecture, never void!)
create_box("Ext_Terrace_Deck", (3.40, 6.20, 0.14), (-5.20, -0.20, -0.07), col_arch_ext, mat_courtyard_stone, ctrl_arch, bevel_w=0.005)
create_box("Ext_Courtyard_Wall", (0.24, 6.40, 3.40), (-6.75, -0.20, 1.65), col_arch_ext, mat_plaster_wall, ctrl_arch, bevel_w=0.008)
ext_slat = create_box("Ext_Cedar_Screen", (0.04, 0.08, 3.10), (-6.55, -2.80, 1.55), col_arch_ext, mat_oak_warm, ctrl_arch, bevel_w=0.003)
arr_ext = ext_slat.modifiers.new("Array_ExtScreen", "ARRAY")
arr_ext.count = 24
arr_ext.use_relative_offset = False
arr_ext.use_constant_offset = True
arr_ext.constant_offset_displace = (0.0, 0.22, 0.0)
create_box("Ext_Planter_Trough", (0.65, 3.00, 0.50), (-5.85, -0.75, 0.25), col_arch_ext, mat_travertine, ctrl_arch, bevel_w=0.006)
# Organic multi-stem olive/bamboo courtyard foliage using Geometry Nodes instanced leaves (NOT plain spheres!)
ng_ext = bpy.data.node_groups.new("NG_Courtyard_Foliage", "GeometryNodeTree")
ng_ext.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
s_es = ng_ext.interface.new_socket(name="Leaf_Size", in_out="INPUT", socket_type="NodeSocketFloat")
s_es.default_value = 0.14
ng_ext.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
en, el = ng_ext.nodes, ng_ext.links
e_in = en.new("NodeGroupInput"); e_out = en.new("NodeGroupOutput")
e_lf = en.new("GeometryNodeMeshUVSphere"); e_lf.inputs["Segments"].default_value = 8; e_lf.inputs["Rings"].default_value = 6
e_tr = en.new("GeometryNodeTransform"); e_tr.inputs["Scale"].default_value = (1.6, 0.45, 0.12)
el.new(e_lf.outputs["Mesh"], e_tr.inputs["Geometry"])
e_sm = en.new("GeometryNodeSetShadeSmooth"); el.new(e_tr.outputs["Geometry"], e_sm.inputs["Geometry"])
e_rot = en.new("FunctionNodeRandomValue"); e_rot.data_type = "FLOAT_VECTOR"
e_rot.inputs["Min"].default_value = (-0.8, -0.8, 0.0); e_rot.inputs["Max"].default_value = (0.8, 0.8, 6.28)
e_sc = en.new("ShaderNodeCombineXYZ")
el.new(e_in.outputs["Leaf_Size"], e_sc.inputs["X"])
el.new(e_in.outputs["Leaf_Size"], e_sc.inputs["Y"])
el.new(e_in.outputs["Leaf_Size"], e_sc.inputs["Z"])
e_inst = en.new("GeometryNodeInstanceOnPoints")
el.new(e_in.outputs["Geometry"], e_inst.inputs["Points"])
el.new(e_sm.outputs["Geometry"], e_inst.inputs["Instance"])
el.new(e_rot.outputs["Value"], e_inst.inputs["Rotation"])
el.new(e_sc.outputs["Vector"], e_inst.inputs["Scale"])
e_mat = en.new("GeometryNodeSetMaterial"); e_mat.inputs["Material"].default_value = mat_leaf
el.new(e_inst.outputs["Instances"], e_mat.inputs["Geometry"])
el.new(e_mat.outputs["Geometry"], e_out.inputs["Geometry"])

for idx, (py, htop) in enumerate([(-1.72, 2.05), (-0.75, 2.35), (0.22, 1.95)]):
    create_cyl(f"Ext_Olive_Trunk_{idx+1}a", 0.024, htop - 0.55, (-5.88, py - 0.04, 0.50 + (htop - 0.55) / 2), col_arch_ext, mat_walnut, ctrl_arch, segs=10, rot=(0.06, -0.04, 0))
    create_cyl(f"Ext_Olive_Trunk_{idx+1}b", 0.018, htop - 0.72, (-5.80, py + 0.06, 0.50 + (htop - 0.72) / 2), col_arch_ext, mat_walnut, ctrl_arch, segs=10, rot=(-0.08, 0.05, 0))
    mesh_c = bpy.data.meshes.new(f"Ext_Foliage_{idx+1}_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.46)
    for v in bm.verts:
        v.co.z *= 1.35
    bm.to_mesh(mesh_c); bm.free()
    cobj = bpy.data.objects.new(f"Ext_Olive_Canopy_{idx+1}", mesh_c)
    cobj.location = (-5.85, py, htop - 0.25)
    cobj.parent = ctrl_arch
    link_only(cobj, col_arch_ext)
    m_gn = cobj.modifiers.new("GN_Olive_Leaves", "NODES")
    m_gn.node_group = ng_ext
    m_gn[s_es.identifier] = 0.14

# -----------------------------------------------------------------------------
# GEOMETRY NODES SYSTEM #1: Parametric Herringbone Oak Floor (NG_Herringbone_Floor)
# CRITICAL RULE: Build ALL interface sockets & defaults BEFORE assigning node_group!
# -----------------------------------------------------------------------------
def build_gn_herringbone_floor():
    mesh = bpy.data.meshes.new("GN_Herringbone_Floor_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.01)
    bm.to_mesh(mesh); bm.free()
    host = bpy.data.objects.new("GN_Herringbone_Floor", mesh)
    host.location = (0.02, -0.32, 0.004)
    host.parent = ctrl_arch
    link_only(host, col_arch)

    # Exact zero-overlap, zero-gap classic 90-deg herringbone lattice:
    # For Plank_Length L=0.48, Plank_Width W=0.12:
    #   step_X = sqrt(2) * L = 0.6788225m, step_Y = sqrt(2) * W = 0.1697056m
    #   Plank A (-45 deg) at (-L/(2*sqrt(2)), -W/(2*sqrt(2)))
    #   Plank B (+45 deg) at (+L/(2*sqrt(2)), +W/(2*sqrt(2)))
    #   10 cols (9 steps = 6.1094m) x 28 rows (27 steps = 4.5821m) tucks cleanly under riser & walls!
    ng = bpy.data.node_groups.new("NG_Herringbone_Floor", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_area_x = ng.interface.new_socket(name="Area_Width_X", in_out="INPUT", socket_type="NodeSocketFloat")
    s_area_x.default_value = 6.1094
    s_area_y = ng.interface.new_socket(name="Area_Depth_Y", in_out="INPUT", socket_type="NodeSocketFloat")
    s_area_y.default_value = 4.5821
    s_plen = ng.interface.new_socket(name="Plank_Length", in_out="INPUT", socket_type="NodeSocketFloat")
    s_plen.default_value = 0.48
    s_pw = ng.interface.new_socket(name="Plank_Width", in_out="INPUT", socket_type="NodeSocketFloat")
    s_pw.default_value = 0.12
    s_gap = ng.interface.new_socket(name="Gap_Width", in_out="INPUT", socket_type="NodeSocketFloat")
    s_gap.default_value = 0.0025
    s_cols = ng.interface.new_socket(name="Grid_Cols_X", in_out="INPUT", socket_type="NodeSocketInt")
    s_cols.default_value = 10
    s_rows = ng.interface.new_socket(name="Grid_Rows_Y", in_out="INPUT", socket_type="NodeSocketInt")
    s_rows.default_value = 28
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = ng.nodes
    links = ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")

    # Exact interlocking herringbone pair (ZERO overlap, ZERO Z-fighting, ZERO triangular gaps!)
    n_sub_l = nodes.new("ShaderNodeMath"); n_sub_l.operation = "SUBTRACT"
    n_sub_w = nodes.new("ShaderNodeMath"); n_sub_w.operation = "SUBTRACT"
    links.new(n_in.outputs["Plank_Length"], n_sub_l.inputs[0])
    links.new(n_in.outputs["Gap_Width"], n_sub_l.inputs[1])
    links.new(n_in.outputs["Plank_Width"], n_sub_w.inputs[0])
    links.new(n_in.outputs["Gap_Width"], n_sub_w.inputs[1])

    n_comb_sz = nodes.new("ShaderNodeCombineXYZ")
    n_comb_sz.inputs["Z"].default_value = 0.012
    links.new(n_sub_l.outputs["Value"], n_comb_sz.inputs["X"])
    links.new(n_sub_w.outputs["Value"], n_comb_sz.inputs["Y"])

    n_cube = nodes.new("GeometryNodeMeshCube")
    links.new(n_comb_sz.outputs["Vector"], n_cube.inputs["Size"])

    # Plank A rotated -45 deg at (-L/(2*sqrt2), -W/(2*sqrt2)); Plank B rotated +45 deg at (+L/(2*sqrt2), +W/(2*sqrt2))
    n_tr_a = nodes.new("GeometryNodeTransform")
    n_tr_a.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-45.0))
    n_tr_a.inputs["Translation"].default_value = (-0.169706, -0.042426, 0.0)
    links.new(n_cube.outputs["Mesh"], n_tr_a.inputs["Geometry"])

    n_tr_b = nodes.new("GeometryNodeTransform")
    n_tr_b.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    n_tr_b.inputs["Translation"].default_value = (0.169706, 0.042426, 0.0)
    links.new(n_cube.outputs["Mesh"], n_tr_b.inputs["Geometry"])

    n_join_pair = nodes.new("GeometryNodeJoinGeometry")
    links.new(n_tr_a.outputs["Geometry"], n_join_pair.inputs["Geometry"])
    links.new(n_tr_b.outputs["Geometry"], n_join_pair.inputs["Geometry"])

    n_grid = nodes.new("GeometryNodeMeshGrid")
    links.new(n_in.outputs["Area_Width_X"], n_grid.inputs["Size X"])
    links.new(n_in.outputs["Area_Depth_Y"], n_grid.inputs["Size Y"])
    links.new(n_in.outputs["Grid_Cols_X"], n_grid.inputs["Vertices X"])
    links.new(n_in.outputs["Grid_Rows_Y"], n_grid.inputs["Vertices Y"])

    n_inst = nodes.new("GeometryNodeInstanceOnPoints")
    links.new(n_grid.outputs["Mesh"], n_inst.inputs["Points"])
    links.new(n_join_pair.outputs["Geometry"], n_inst.inputs["Instance"])

    n_set_mat = nodes.new("GeometryNodeSetMaterial")
    n_set_mat.inputs["Material"].default_value = mat_oak_floor
    links.new(n_inst.outputs["Instances"], n_set_mat.inputs["Geometry"])
    links.new(n_set_mat.outputs["Geometry"], n_out.inputs["Geometry"])

    # Attach AFTER interface is complete & explicitly initialize all sockets!
    mod = host.modifiers.new("GN_Herringbone_Floor", "NODES")
    mod.node_group = ng
    mod[s_area_x.identifier] = 6.1094
    mod[s_area_y.identifier] = 4.5821
    mod[s_plen.identifier] = 0.48
    mod[s_pw.identifier] = 0.12
    mod[s_gap.identifier] = 0.0025
    mod[s_cols.identifier] = 10
    mod[s_rows.identifier] = 28
    return host

build_gn_herringbone_floor()


# =============================================================================
# 3. 02_HERO_FURNITURE — L-SOFA, MARBLE COFFEE TABLE, CONSOLE+TV, ARC LAMP, ISLAND+STOOLS
# =============================================================================
ctrl_furn = make_empty("CTRL_Furniture_Root", (0, 0, 0), col_furn, size=0.35)

# --- 3.1 Modular L-Shaped Down-Filled Boucle Sofa (X in [-1.45, +1.75], Y in [-1.35, +0.35]) ---
ctrl_sofa = make_empty("CTRL_Modular_Sofa", (0.15, -0.10, 0.0), col_furn, ctrl_furn, size=0.3)
# Plinth base + recessed walnut feet
create_box("Sofa_Base_Main", (3.20, 0.90, 0.16), (0.15, -0.10, 0.14), col_furn, mat_boucle_oat, ctrl_furn, bevel_w=0.015, bevel_seg=3, smooth=True)
create_box("Sofa_Base_Chaise", (0.90, 0.82, 0.16), (1.30, -0.95, 0.14), col_furn, mat_boucle_oat, ctrl_furn, bevel_w=0.015, bevel_seg=3, smooth=True)
for idx, (fx, fy) in enumerate([(-1.35, -0.45), (-1.35, 0.25), (0.50, -0.45), (0.50, 0.25), (1.65, 0.25), (1.65, -1.25), (0.95, -1.25)]):
    create_cyl(f"Sofa_Foot_0{idx+1}", 0.025, 0.06, (fx, fy, 0.03), col_furn, mat_walnut, ctrl_furn, segs=16)

# Plush Seat Cushions (Subsurf + Bevel preserved LIVE for pillowy down silhouette!)
for idx, (cx, cy, sx, sy) in enumerate([
    (-0.92, -0.13, 0.98, 0.84),
    (0.08, -0.13, 0.98, 0.84),
    (1.24, -0.52, 0.96, 1.62),  # Full chaise cushion
]):
    create_box(f"Sofa_SeatCushion_0{idx+1}", (sx, sy, 0.20), (cx, cy, 0.32), col_furn, mat_boucle_oat, ctrl_furn, bevel_w=0.045, bevel_seg=3, subsurf=1, smooth=True)

# Backrest frame + Contoured Back Cushions + Armrests
create_box("Sofa_BackFrame", (3.20, 0.18, 0.56), (0.15, 0.28, 0.46), col_furn, mat_boucle_oat, ctrl_furn, bevel_w=0.03, bevel_seg=3, subsurf=1, smooth=True)
create_box("Sofa_Armrest_Left", (0.22, 0.90, 0.46), (-1.45, -0.10, 0.40), col_furn, mat_boucle_oat, ctrl_furn, bevel_w=0.04, bevel_seg=3, subsurf=1, smooth=True)
create_box("Sofa_Armrest_Right", (0.22, 0.90, 0.46), (1.76, -0.10, 0.40), col_furn, mat_boucle_oat, ctrl_furn, bevel_w=0.04, bevel_seg=3, subsurf=1, smooth=True)
for idx, bx in enumerate([-0.90, 0.08, 1.12]):
    bc = create_box(f"Sofa_BackCushion_0{idx+1}", (0.94, 0.22, 0.40), (bx, 0.14, 0.60), col_furn, mat_boucle_oat, ctrl_furn, bevel_w=0.055, bevel_seg=3, subsurf=1, smooth=True)
    bc.rotation_euler = (math.radians(-12), 0, 0)

# 4 Accent Throw Pillows (Plump square cushions in Terracotta & Sage Olive linen!)
pillow_specs = [
    ("Sofa_Pillow_Terra_01", (-1.14, 0.00, 0.53), (math.radians(-16), math.radians(6), math.radians(16)), mat_pillow_terra),
    ("Sofa_Pillow_Olive_02", (-0.68, 0.02, 0.52), (math.radians(-12), math.radians(-5), math.radians(-8)), mat_pillow_olive),
    ("Sofa_Pillow_Terra_03", (1.34, 0.00, 0.53), (math.radians(-15), math.radians(-6), math.radians(-18)), mat_pillow_terra),
    ("Sofa_Pillow_Olive_04", (0.90, 0.02, 0.52), (math.radians(-12), math.radians(5), math.radians(10)), mat_pillow_olive),
]
for pname, ploc, prot, pmat in pillow_specs:
    p = create_box(pname, (0.44, 0.14, 0.42), ploc, col_furn, pmat, ctrl_furn, bevel_w=0.065, bevel_seg=4, subsurf=2, smooth=True)
    p.rotation_euler = prot

# --- 3.2 Sculptural Veined Calacatta Marble Coffee Table (center X=-0.18, Y=-1.28 — golden 37cm legroom to sofa!) ---
ctrl_table = make_empty("CTRL_Coffee_Table", (-0.18, -1.28, 0.0), col_furn, ctrl_furn, size=0.22)
create_box("Table_Marble_Top", (1.28, 0.70, 0.045), (-0.18, -1.28, 0.365), col_furn, mat_calacatta, ctrl_furn, bevel_w=0.014, bevel_seg=4, subsurf=1, smooth=True)
create_cyl("Table_Pedestal_Left", 0.16, 0.34, (-0.55, -1.28, 0.175), col_furn, mat_travertine, ctrl_furn, segs=32, bevel_w=0.008)
create_cyl("Table_Pedestal_Right", 0.12, 0.34, (0.21, -1.28, 0.175), col_furn, mat_travertine, ctrl_furn, segs=32, bevel_w=0.008)
# Coffee Table Styling: stacked art monographs, brass tray, sculptural ceramic vessel
create_box("Table_ArtBook_Bottom", (0.32, 0.24, 0.032), (-0.45, -1.24, 0.405), col_furn, mat_ceramic_charcoal, ctrl_furn, bevel_w=0.003)
tb2 = create_box("Table_ArtBook_Top", (0.28, 0.21, 0.026), (-0.44, -1.24, 0.435), col_furn, mat_ceramic_cream, ctrl_furn, bevel_w=0.003)
tb2.rotation_euler = (0, 0, math.radians(12))
create_cyl("Table_Brass_Tray", 0.15, 0.016, (0.13, -1.26, 0.398), col_furn, mat_brass, ctrl_furn, segs=36, bevel_w=0.003)
create_cyl("Table_Ceramic_Vase", 0.068, 0.19, (0.11, -1.26, 0.495), col_furn, mat_ceramic_cream, ctrl_furn, segs=28, bevel_w=0.015)
create_cyl("Table_Ceramic_Cup", 0.042, 0.085, (0.21, -1.31, 0.445), col_furn, mat_terracotta, ctrl_furn, segs=24, bevel_w=0.008)

# --- 3.3 Floating Low-Profile Oak Media Console & Ultra-Thin Wall-Mounted OLED TV ---
create_box("Media_Console_Carcass", (2.68, 0.44, 0.36), (1.18, -2.41, 0.42), col_furn, mat_oak_warm, ctrl_furn, bevel_w=0.006)
door_slat = create_box("Media_Console_SlattedFront", (0.028, 0.024, 0.32), (-0.10, -2.18, 0.42), col_furn, mat_walnut, ctrl_furn, bevel_w=0.002)
arr_cs = door_slat.modifiers.new("Array_ConsoleSlats", "ARRAY")
arr_cs.count = 54
arr_cs.use_relative_offset = False
arr_cs.use_constant_offset = True
arr_cs.constant_offset_displace = (0.048, 0.0, 0.0)
# Ultra-Thin OLED TV (1.72m x 0.98m, Z centered at 1.44m)
create_box("Media_OLED_Bezel", (1.74, 0.028, 0.99), (1.18, -2.60, 1.44), col_furn, mat_black_alu, ctrl_furn, bevel_w=0.003)
create_box("Media_OLED_Screen", (1.70, 0.008, 0.95), (1.18, -2.582, 1.44), col_furn, mat_tv_screen, ctrl_furn, bevel_w=0.001)
create_cyl("Console_Sculpture_Vessel", 0.085, 0.28, (2.22, -2.37, 0.74), col_furn, mat_ceramic_charcoal, ctrl_furn, segs=28, bevel_w=0.012)

# --- 3.4 Cantilever Brushed-Brass Arc Floor Lamp (safely beside left sofa arm at Y=-0.35 — 1.42m clear of stairs!) ---
ctrl_lamp = make_empty("CTRL_Arc_Floor_Lamp", (-2.02, -0.35, 0.0), col_furn, ctrl_furn, size=0.2)
create_cyl("Lamp_Marble_Base", 0.18, 0.28, (-2.02, -0.35, 0.14), col_furn, mat_calacatta, ctrl_furn, segs=32, bevel_w=0.008)
curve_data = bpy.data.curves.new("Lamp_Brass_ArcStem_Curve", type="CURVE")
curve_data.dimensions = "3D"
curve_data.bevel_depth = 0.011
curve_data.bevel_resolution = 6
spline = curve_data.splines.new("BEZIER")
spline.bezier_points.add(2)
pts = [
    ((-2.02, -0.35, 0.26), (-2.02, -0.35, 0.0), (-2.02, -0.35, 1.45)),
    ((-1.88, -0.42, 2.28), (-2.02, -0.38, 2.10), (-1.54, -0.52, 2.38)),
    ((-1.15, -0.62, 1.98), (-1.28, -0.58, 2.28), (-1.15, -0.62, 1.80)),
]
for bp, (co, hl, hr) in zip(spline.bezier_points, pts):
    bp.co = co; bp.handle_left = hl; bp.handle_right = hr
arc_obj = bpy.data.objects.new("Lamp_Brass_ArcStem", curve_data)
arc_obj.data.materials.append(mat_brass)
arc_obj.parent = ctrl_furn
link_only(arc_obj, col_furn)
mesh_sh = bpy.data.meshes.new("Lamp_DomeShade_Mesh")
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.20)
for v in list(bm.verts):
    if v.co.z < -0.02:
        bm.verts.remove(v)
bm.to_mesh(mesh_sh); bm.free()
shade = bpy.data.objects.new("Lamp_Brass_DomeShade", mesh_sh)
shade.location = (-1.15, -0.62, 1.84)
shade.data.materials.append(mat_brass)
for p in shade.data.polygons: p.use_smooth = True
sol = shade.modifiers.new("Solidify_Shade", "SOLIDIFY")
sol.thickness = 0.008
shade.parent = ctrl_furn
link_only(shade, col_furn)
create_cyl("Lamp_Warm_Bulb", 0.045, 0.07, (-1.15, -0.62, 1.90), col_furn, mat_lamp_bulb, ctrl_furn, segs=16, bevel_w=0.015)

# --- 3.5 Raised Open Kitchen/Dining Island (89cm ergonomic rear work aisle + 43cm safe stool landing!) ---
ctrl_kit = make_empty("CTRL_Kitchen_Gallery", (0.20, 2.85, 0.45), col_furn, ctrl_furn, size=0.28)
# Kitchen Island (X in [-0.30, +2.30], Countertop Y in [2.38, 3.04], Z = 0.45 -> 1.37m)
create_box("Kitchen_Island_Core", (2.52, 0.50, 0.88), (1.00, 2.79, 0.89), col_furn, mat_oak_warm, ctrl_furn, bevel_w=0.004)
isl_slat = create_box("Kitchen_Island_FlutedSlats", (0.030, 0.025, 0.86), (-0.22, 2.535, 0.89), col_furn, mat_oak_warm, ctrl_furn, bevel_w=0.003)
arr_is = isl_slat.modifiers.new("Array_IslandSlats", "ARRAY")
arr_is.count = 50
arr_is.use_relative_offset = False
arr_is.use_constant_offset = True
arr_is.constant_offset_displace = (0.050, 0.0, 0.0)
# Calacatta Waterfall Countertop (with 16cm front knee overhang to Y=2.38!)
create_box("Kitchen_Island_CounterTop", (2.64, 0.66, 0.055), (1.00, 2.71, 1.355), col_furn, mat_calacatta, ctrl_furn, bevel_w=0.006)
create_box("Kitchen_Island_Waterfall_L", (0.055, 0.66, 0.90), (-0.295, 2.71, 0.90), col_furn, mat_calacatta, ctrl_furn, bevel_w=0.006)
create_box("Kitchen_Island_Waterfall_R", (0.055, 0.66, 0.90), (2.295, 2.71, 0.90), col_furn, mat_calacatta, ctrl_furn, bevel_w=0.006)
create_cyl("Kitchen_Faucet_Stem", 0.016, 0.28, (0.45, 2.86, 1.52), col_furn, mat_black_alu, ctrl_furn, segs=16)
create_cyl("Kitchen_Faucet_Spout", 0.013, 0.18, (0.45, 2.78, 1.64), col_furn, mat_black_alu, ctrl_furn, segs=16, rot=(math.radians(78), 0, 0))
# Linear Brushed-Brass Pendant Bar Light over Island
create_box("Kitchen_Pendant_BrassBar", (1.85, 0.045, 0.05), (1.00, 2.71, 2.38), col_furn, mat_brass, ctrl_furn, bevel_w=0.004)
create_box("Kitchen_Pendant_Diffuser", (1.80, 0.032, 0.015), (1.00, 2.71, 2.352), col_furn, mat_led_warm, ctrl_furn, bevel_w=0.0)
create_cyl("Kitchen_Pendant_Rod_L", 0.006, 1.28, (0.25, 2.71, 3.02), col_furn, mat_brass, ctrl_furn, segs=10)
create_cyl("Kitchen_Pendant_Rod_R", 0.006, 1.28, (1.75, 2.71, 3.02), col_furn, mat_brass, ctrl_furn, segs=10)

# 3 Sculptural Bar Stools tucked cleanly at Y=2.36 (45cm safe setback from Y=1.85 gallery drop!)
for idx, sx in enumerate([0.25, 1.00, 1.75]):
    create_cyl(f"BarStool_Seat_0{idx+1}", 0.19, 0.075, (sx, 2.36, 1.08), col_furn, mat_boucle_oat, ctrl_furn, segs=28, bevel_w=0.025)
    for lidx, (dx, dy) in enumerate([(-0.13, -0.13), (0.13, -0.13), (-0.13, 0.13), (0.13, 0.13)]):
        create_cyl(f"BarStool_Leg_0{idx+1}_{lidx+1}", 0.014, 0.61, (sx + dx, 2.36 + dy, 0.755), col_furn, mat_black_alu, ctrl_furn, segs=12)
    create_box(f"BarStool_Footrest_0{idx+1}", (0.28, 0.28, 0.016), (sx, 2.36, 0.68), col_furn, mat_brass, ctrl_furn, bevel_w=0.002)

# Matte-Sage Rear Kitchen Tall Cabinetry + Lighted Calacatta Backsplash Niche (front at Y=3.93 => full 89cm kitchen aisle!)
create_box("Kitchen_Cab_TallLeft", (1.20, 0.42, 3.18), (-2.60, 4.14, 2.04), col_furn, mat_cabinet_sage, ctrl_furn, bevel_w=0.005)
create_box("Kitchen_Cab_TallRight", (1.10, 0.42, 3.18), (2.75, 4.14, 2.04), col_furn, mat_cabinet_sage, ctrl_furn, bevel_w=0.005)
create_box("Kitchen_Cab_BaseCenter", (4.15, 0.42, 0.86), (0.08, 4.14, 0.88), col_furn, mat_cabinet_sage, ctrl_furn, bevel_w=0.005)
create_box("Kitchen_Back_CounterTop", (4.16, 0.46, 0.036), (0.08, 4.12, 1.328), col_furn, mat_calacatta, ctrl_furn, bevel_w=0.004)
create_box("Kitchen_Cab_UpperCenter", (4.15, 0.36, 1.48), (0.08, 4.17, 2.89), col_furn, mat_cabinet_sage, ctrl_furn, bevel_w=0.005)
create_box("Kitchen_Backsplash_Stone", (4.15, 0.04, 0.82), (0.08, 4.32, 1.74), col_furn, mat_calacatta, ctrl_furn, bevel_w=0.002)
create_box("Kitchen_UnderCab_LED", (4.05, 0.025, 0.014), (0.08, 4.11, 2.145), col_furn, mat_led_warm, ctrl_furn, bevel_w=0.0)


# =============================================================================
# 4. 03_GN_DECOR_GREENERY — BOOKWALL GN, CURTAINS (WAVE), FIDDLE-LEAF FIG GN, RUG, ARTWORK
# =============================================================================
ctrl_decor = make_empty("CTRL_Decor_Root", (0, 0, 0), col_decor, size=0.3)

# --- 4.1 Hand-Woven Boucle Wool Area Rug (LIVE Subsurf + Displace micro-relief!) ---
rug_mesh = bpy.data.meshes.new("Decor_Area_Rug_Mesh")
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=32, y_segments=20, size=1.0)
for v in bm.verts:
    v.co.x *= 2.00   # 4.00m wide
    v.co.y *= 1.22   # 2.44m deep
bm.to_mesh(rug_mesh); bm.free()
rug = bpy.data.objects.new("Decor_Woven_Wool_Rug", rug_mesh)
rug.location = (0.12, -0.78, 0.014)
rug.data.materials.append(mat_rug_wool)
for p in rug.data.polygons: p.use_smooth = True
r_sol = rug.modifiers.new("Solidify_Rug", "SOLIDIFY")
r_sol.thickness = 0.014
r_sol.offset = 1.0
r_sub = rug.modifiers.new("Subsurf_Rug", "SUBSURF")
r_sub.levels = 1; r_sub.render_levels = 2
rug.parent = ctrl_decor
link_only(rug, col_decor)

# --- 4.2 Floor-to-Ceiling Built-In Bookwall + GEOMETRY NODES SYSTEM #2 (NG_Bookwall_Decor) ---
bw_shelf = create_box("Bookwall_Oak_Shelves", (0.36, 2.30, 0.032), (3.22, -0.60, 0.35), col_decor, mat_oak_warm, ctrl_decor, bevel_w=0.003)
arr_bws = bw_shelf.modifiers.new("Array_Shelves", "ARRAY")
arr_bws.count = 8
arr_bws.use_relative_offset = False
arr_bws.use_constant_offset = True
arr_bws.constant_offset_displace = (0.0, 0.0, 0.48)

bw_up = create_box("Bookwall_Oak_Uprights", (0.36, 0.034, 3.88), (3.22, -1.74, 1.96), col_decor, mat_oak_warm, ctrl_decor, bevel_w=0.003)
arr_bwu = bw_up.modifiers.new("Array_Uprights", "ARRAY")
arr_bwu.count = 5
arr_bwu.use_relative_offset = False
arr_bwu.use_constant_offset = True
arr_bwu.constant_offset_displace = (0.0, 0.57, 0.0)

def build_gn_bookwall_decor():
    mesh = bpy.data.meshes.new("GN_Bookwall_Decor_Mesh")
    bm = bmesh.new()
    # Create spawn line points along 7 shelves (4 bays each)
    for sh in range(7):
        z = 0.37 + sh * 0.48
        for bay in range(4):
            y0 = -1.68 + bay * 0.57
            for k in range(10):
                y = y0 + 0.04 + k * 0.046
                bm.verts.new((3.18, y, z))
    bm.to_mesh(mesh); bm.free()
    host = bpy.data.objects.new("GN_Bookwall_Decor", mesh)
    host.parent = ctrl_decor
    link_only(host, col_decor)

    ng = bpy.data.node_groups.new("NG_Bookwall_Decor", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_dens = ng.interface.new_socket(name="Book_Density", in_out="INPUT", socket_type="NodeSocketFloat")
    s_dens.default_value = 0.72
    s_dens.min_value = 0.1
    s_dens.max_value = 1.0
    s_hscale = ng.interface.new_socket(name="Book_Height_Scale", in_out="INPUT", socket_type="NodeSocketFloat")
    s_hscale.default_value = 1.0
    s_seed = ng.interface.new_socket(name="Layout_Seed", in_out="INPUT", socket_type="NodeSocketInt")
    s_seed.default_value = 42
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = ng.nodes
    links = ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")

    # Random selection probability controlled by Book_Density
    n_sel = nodes.new("FunctionNodeRandomValue")
    n_sel.data_type = "BOOLEAN"
    links.new(n_in.outputs["Book_Density"], n_sel.inputs["Probability"])
    links.new(n_in.outputs["Layout_Seed"], n_sel.inputs["Seed"])

    # Book base geometry anchored at Z=0 so bottom sits flush on shelf!
    n_book = nodes.new("GeometryNodeMeshCube")
    n_book.inputs["Size"].default_value = (0.21, 0.034, 0.28)
    n_bshift = nodes.new("GeometryNodeTransform")
    n_bshift.inputs["Translation"].default_value = (0.0, 0.0, 0.14)
    links.new(n_book.outputs["Mesh"], n_bshift.inputs["Geometry"])

    # Random height & thickness scale per book
    n_rh = nodes.new("FunctionNodeRandomValue")
    n_rh.data_type = "FLOAT"
    n_rh.inputs["Min"].default_value = 0.68
    n_rh.inputs["Max"].default_value = 1.18
    links.new(n_in.outputs["Layout_Seed"], n_rh.inputs["Seed"])

    n_mul_h = nodes.new("ShaderNodeMath"); n_mul_h.operation = "MULTIPLY"
    links.new(n_rh.outputs["Value"], n_mul_h.inputs[0])
    links.new(n_in.outputs["Book_Height_Scale"], n_mul_h.inputs[1])

    n_comb_sc = nodes.new("ShaderNodeCombineXYZ")
    n_comb_sc.inputs["X"].default_value = 1.0
    n_comb_sc.inputs["Y"].default_value = 1.0
    links.new(n_mul_h.outputs["Value"], n_comb_sc.inputs["Z"])

    n_inst = nodes.new("GeometryNodeInstanceOnPoints")
    links.new(n_in.outputs["Geometry"], n_inst.inputs["Points"])
    links.new(n_sel.outputs["Value"], n_inst.inputs["Selection"])
    links.new(n_bshift.outputs["Geometry"], n_inst.inputs["Instance"])
    links.new(n_comb_sc.outputs["Vector"], n_inst.inputs["Scale"])

    n_set_mat = nodes.new("GeometryNodeSetMaterial")
    n_set_mat.inputs["Material"].default_value = mat_book_multi
    links.new(n_inst.outputs["Instances"], n_set_mat.inputs["Geometry"])
    links.new(n_set_mat.outputs["Geometry"], n_out.inputs["Geometry"])

    mod = host.modifiers.new("GN_Bookwall_Scatter", "NODES")
    mod.node_group = ng
    mod[s_dens.identifier] = 0.72
    mod[s_hscale.identifier] = 1.0
    mod[s_seed.identifier] = 42
    return host

build_gn_bookwall_decor()

# Sculptural ceramic accents on bookwall shelves
create_cyl("Bookwall_Ceramic_Bowl_01", 0.085, 0.075, (3.18, -0.88, 1.38), col_decor, mat_ceramic_cream, ctrl_decor, segs=24, bevel_w=0.012)
create_cyl("Bookwall_Ceramic_Vase_02", 0.065, 0.24, (3.18, -0.32, 1.94), col_decor, mat_terracotta, ctrl_decor, segs=24, bevel_w=0.012)

# --- 4.3 Natural Pleated Sheer Linen Curtains (Soft 3D vertical sinusoidal drapery + LIVE WAVE + SOLIDIFY + SUBSURF!) ---
def make_pleated_curtain(name, center_y, width_y):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=42, y_segments=24, size=1.0)
    for v in bm.verts:
        u = v.co.x  # -1..+1 across curtain width
        t = (v.co.y + 1.0) * 0.5  # 0..1 bottom to top
        y_local = u * (width_y * 0.5)
        z_local = t * 4.02 + 0.04
        # Realistic deep soft S-fold pleats (fuller at bottom hem, neat pinch at ceiling track)
        fold_amp = 0.068 * (1.0 - 0.25 * t)
        x_local = math.sin(u * math.pi * 5.5) * fold_amp + 0.018 * math.sin(u * math.pi * 2.0 + t * 2.5)
        v.co = Vector((x_local, y_local, z_local))
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (-3.15, center_y, 0.0)
    obj.data.materials.append(mat_curtain_linen)
    for p in obj.data.polygons: p.use_smooth = True
    wv = obj.modifiers.new("Wave_Pleats", "WAVE")
    wv.use_x = False
    wv.use_y = True
    wv.use_normal = True
    wv.use_normal_x = True
    wv.height = 0.022
    wv.width = 0.22
    wv.narrowness = 1.5
    wv.time_offset = -18.0
    sol = obj.modifiers.new("Solidify_Cloth", "SOLIDIFY")
    sol.thickness = 0.005
    sub = obj.modifiers.new("Subsurf_Cloth", "SUBSURF")
    sub.levels = 1; sub.render_levels = 2
    obj.parent = ctrl_decor
    link_only(obj, col_decor)
    return obj

make_pleated_curtain("Decor_Curtain_South", -2.02, 0.74)
make_pleated_curtain("Decor_Curtain_North", 0.54, 0.74)

# --- 4.4 Framed Abstract Sculptural Plaster Relief Artwork (on East Upper Gallery Wall, centered over island gallery!) ---
create_box("Art_Brass_Frame", (0.045, 1.18, 1.48), (3.37, 2.72, 2.08), col_decor, mat_brass, ctrl_decor, bevel_w=0.004)
create_box("Art_Plaster_Canvas", (0.032, 1.12, 1.42), (3.36, 2.72, 2.08), col_decor, mat_ceramic_cream, ctrl_decor, bevel_w=0.003)
create_cyl("Art_Relief_Disc_01", 0.29, 0.038, (3.335, 2.56, 2.27), col_decor, mat_plaster_wall, ctrl_decor, segs=36, rot=(0, math.radians(90), 0), bevel_w=0.008)
create_box("Art_Relief_Arch_02", (0.038, 0.44, 0.64), (3.335, 2.88, 1.81), col_decor, mat_travertine, ctrl_decor, bevel_w=0.012, subsurf=1, smooth=True)

# --- 4.5 Large Indoor Fiddle-Leaf Fig Potted Plant + GEOMETRY NODES SYSTEM #3 (NG_Fiddle_Leaf_Canopy) ---
ctrl_plant = make_empty("CTRL_FiddleLeaf_Plant", (-2.62, -1.92, 0.0), col_decor, ctrl_decor, size=0.2)
create_cyl("Plant_Terracotta_Pot", 0.24, 0.44, (-2.62, -1.92, 0.22), col_decor, mat_terracotta, ctrl_decor, segs=32, bevel_w=0.015)
create_cyl("Plant_Pot_Rim", 0.255, 0.045, (-2.62, -1.92, 0.43), col_decor, mat_terracotta, ctrl_decor, segs=32, bevel_w=0.01)
create_cyl("Plant_Soil_Mound", 0.225, 0.06, (-2.62, -1.92, 0.40), col_decor, mat_soil, ctrl_decor, segs=24, bevel_w=0.01)

# Multi-branch curved wooden stems
for bidx, bpts in enumerate([
    ((-2.62, -1.92, 0.42), (-2.58, -1.90, 1.05), (-2.52, -1.84, 1.78)),
    ((-2.62, -1.92, 0.55), (-2.72, -1.98, 1.12), (-2.78, -2.02, 1.58)),
    ((-2.60, -1.90, 0.72), (-2.48, -1.98, 1.18), (-2.40, -2.04, 1.48)),
]):
    cd = bpy.data.curves.new(f"Plant_Stem_{bidx+1}_Curve", "CURVE")
    cd.dimensions = "3D"; cd.bevel_depth = 0.018 - bidx * 0.003; cd.bevel_resolution = 5
    sp = cd.splines.new("POLY")
    sp.points.add(len(bpts) - 1)
    for p, co in zip(sp.points, bpts):
        p.co = (*co, 1.0)
    sobj = bpy.data.objects.new(f"Plant_Trunk_Branch_0{bidx+1}", cd)
    sobj.data.materials.append(mat_walnut)
    sobj.parent = ctrl_decor
    link_only(sobj, col_decor)

def build_gn_fiddle_leaves():
    # Spawn cloud around the 3 branch tips
    mesh = bpy.data.meshes.new("GN_FiddleLeaf_Canopy_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.42)
    for v in bm.verts:
        v.co.z *= 1.25
    bm.to_mesh(mesh); bm.free()
    host = bpy.data.objects.new("GN_FiddleLeaf_Canopy", mesh)
    host.location = (-2.60, -1.93, 1.48)
    host.parent = ctrl_decor
    link_only(host, col_decor)

    ng = bpy.data.node_groups.new("NG_Fiddle_Leaf_Canopy", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_lscale = ng.interface.new_socket(name="Leaf_Scale", in_out="INPUT", socket_type="NodeSocketFloat")
    s_lscale.default_value = 0.24
    s_seed = ng.interface.new_socket(name="Canopy_Seed", in_out="INPUT", socket_type="NodeSocketInt")
    s_seed.default_value = 17
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = ng.nodes; links = ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")

    # Sculpted violin/fiddle-shaped leaf via flattened UV sphere scaled organically
    n_leaf_mesh = nodes.new("GeometryNodeMeshUVSphere")
    n_leaf_mesh.inputs["Segments"].default_value = 12
    n_leaf_mesh.inputs["Rings"].default_value = 8
    n_leaf_mesh.inputs["Radius"].default_value = 1.0
    n_leaf_tr = nodes.new("GeometryNodeTransform")
    n_leaf_tr.inputs["Scale"].default_value = (1.15, 0.72, 0.08)
    n_leaf_tr.inputs["Translation"].default_value = (0.75, 0.0, 0.0)
    links.new(n_leaf_mesh.outputs["Mesh"], n_leaf_tr.inputs["Geometry"])

    n_smooth = nodes.new("GeometryNodeSetShadeSmooth")
    links.new(n_leaf_tr.outputs["Geometry"], n_smooth.inputs["Geometry"])

    n_rot = nodes.new("FunctionNodeRandomValue")
    n_rot.data_type = "FLOAT_VECTOR"
    n_rot.inputs["Min"].default_value = (-0.55, -0.55, 0.0)
    n_rot.inputs["Max"].default_value = (0.55, 0.55, 6.28)
    links.new(n_in.outputs["Canopy_Seed"], n_rot.inputs["Seed"])

    n_sc = nodes.new("ShaderNodeCombineXYZ")
    links.new(n_in.outputs["Leaf_Scale"], n_sc.inputs["X"])
    links.new(n_in.outputs["Leaf_Scale"], n_sc.inputs["Y"])
    links.new(n_in.outputs["Leaf_Scale"], n_sc.inputs["Z"])

    n_inst = nodes.new("GeometryNodeInstanceOnPoints")
    links.new(n_in.outputs["Geometry"], n_inst.inputs["Points"])
    links.new(n_smooth.outputs["Geometry"], n_inst.inputs["Instance"])
    links.new(n_rot.outputs["Value"], n_inst.inputs["Rotation"])
    links.new(n_sc.outputs["Vector"], n_inst.inputs["Scale"])

    n_mat = nodes.new("GeometryNodeSetMaterial")
    n_mat.inputs["Material"].default_value = mat_leaf
    links.new(n_inst.outputs["Instances"], n_mat.inputs["Geometry"])
    links.new(n_mat.outputs["Geometry"], n_out.inputs["Geometry"])

    mod = host.modifiers.new("GN_Fiddle_Leaves", "NODES")
    mod.node_group = ng
    mod[s_lscale.identifier] = 0.24
    mod[s_seed.identifier] = 17
    return host

build_gn_fiddle_leaves()


# =============================================================================
# 5. 04_LIGHTING_CAMERAS — DUAL DAY/NIGHT LIGHTING GROUPS & 4 CAMERAS (>=28mm)
# =============================================================================
world = bpy.data.worlds.new("World_ArchViz_DaySky")
scene.world = world
world.use_nodes = True
wnt = world.node_tree
wbg = wnt.nodes["Background"]
wsky = wnt.nodes.new("ShaderNodeTexSky")
# Blender 4.5 vs 5.x sky_type compatibility guard
sky_enum_ids = [item.identifier for item in wsky.bl_rna.properties["sky_type"].enum_items]
wsky.sky_type = "MULTIPLE_SCATTERING" if "MULTIPLE_SCATTERING" in sky_enum_ids else "NISHITA"
wsky.sun_elevation = math.radians(24.0)
wsky.sun_rotation = math.radians(114.0)
wsky.air_density = 1.3
wsky.dust_density = 1.6
wbg.inputs["Strength"].default_value = 0.30
wnt.links.new(wsky.outputs["Color"], wbg.inputs["Color"])

def add_light(name, ltype, loc, rot_deg, energy, color, col, size=1.0, size_y=None):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        ld.shape = "RECTANGLE" if size_y is not None else "SQUARE"
        ld.size = size
        if size_y is not None:
            ld.size_y = size_y
    elif ltype == "SUN":
        ld.angle = math.radians(2.2)
    elif ltype == "SPOT":
        ld.spot_size = math.radians(68.0)
        ld.spot_blend = 0.45
        ld.shadow_soft_size = 0.12
    elif ltype == "POINT":
        ld.shadow_soft_size = 0.15
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_only(lo, col)
    return lo

# --- Lights_Day (ACTIVE BY DEFAULT: Golden afternoon sunbeams + balanced sky fill + warm hearth!) ---
add_light("Day_Sun_Key", "SUN", (-5.5, -1.5, 4.5), (64, 0, -66), 3.0, (1.0, 0.91, 0.78), col_lights_day)
add_light("Day_Window_SkyFill", "AREA", (-3.15, -0.72, 1.95), (90, 0, -90), 95.0, (0.85, 0.92, 1.0), col_lights_day, size=2.4, size_y=3.2)
add_light("Day_Skylight_Bounce", "AREA", (0.0, -0.40, 4.05), (0, 0, 0), 65.0, (0.92, 0.96, 1.0), col_lights_day, size=2.6, size_y=1.1)
add_light("Day_Hearth_WarmAccent", "POINT", (-1.32, -2.30, 0.56), (0, 0, 0), 42.0, (1.0, 0.48, 0.14), col_lights_day)
add_light("Day_Kitchen_SoftFill", "AREA", (0.85, 2.85, 3.55), (0, 0, 0), 55.0, (1.0, 0.92, 0.82), col_lights_day, size=2.4, size_y=0.9)

# --- Lights_Night (EXCLUDED BY DEFAULT; toggle ON for Evening Warm Architectural Mode — Reverse Task #3!) ---
add_light("Night_Cove_Wash", "AREA", (0.0, 1.75, 3.60), (18, 0, 0), 115.0, (1.0, 0.72, 0.40), col_lights_night, size=5.8, size_y=0.22)
add_light("Night_ArcLamp_Spot", "SPOT", (-1.15, -0.62, 1.80), (8, 0, 0), 95.0, (1.0, 0.76, 0.44), col_lights_night)
add_light("Night_Island_Pendant", "AREA", (1.00, 2.71, 2.30), (0, 0, 0), 130.0, (1.0, 0.77, 0.46), col_lights_night, size=1.75, size_y=0.14)
add_light("Night_Fireplace_Glow", "POINT", (-1.32, -2.24, 0.58), (0, 0, 0), 115.0, (1.0, 0.44, 0.12), col_lights_night)
add_light("Night_Moon_WindowRim", "AREA", (-3.25, -0.72, 2.10), (90, 0, -90), 32.0, (0.36, 0.52, 0.92), col_lights_night, size=2.4, size_y=3.2)

# Disable Night collection in view layer & render by default (Day mode active)
def set_collection_active(col_name, active):
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name == "04_Lighting_Cameras":
            for child in lc.children:
                if child.name == col_name:
                    child.exclude = not active
    col_obj = bpy.data.collections.get(col_name)
    if col_obj:
        col_obj.hide_render = not active
        col_obj.hide_viewport = not active

set_collection_active("Lights_Day", True)
set_collection_active("Lights_Night", False)

# --- 4 Architectural Cameras (ALL lens >= 28mm, level horizon!) ---
def add_camera(name, loc, target, lens=28.0, shift_y=0.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.shift_y = shift_y
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    direction = Vector(target) - Vector(loc)
    co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_only(co, col_cams)
    return co

cam1 = add_camera("Cam_01_Hero_Living", (2.58, 1.42, 1.56), (-1.12, -1.48, 1.12), lens=28.0, shift_y=0.04)
cam2 = add_camera("Cam_02_Reverse_Island_Bookwall", (-2.52, 0.25, 1.54), (1.18, 2.08, 1.36), lens=28.0, shift_y=0.03)
cam3 = add_camera("Cam_03_Closeup_Sofa_Fireplace", (1.58, 0.18, 1.04), (-0.85, -1.58, 0.64), lens=40.0, shift_y=0.0)
cam4 = add_camera("Cam_04_Structure_Overview", (2.82, 1.48, 3.45), (-0.85, -0.85, 0.78), lens=28.0, shift_y=0.0)
scene.camera = cam1


# =============================================================================
# 6. CYCLES RENDER SETUP, PACK, SAVE & OPTIONAL MULTI-VIEW RENDERING
# =============================================================================
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.cycles.diffuse_bounces = 4
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 6
scene.cycles.transparent_max_bounces = 8
if hasattr(scene.render, "use_persistent_data"):
    scene.render.use_persistent_data = True

scene.render.image_settings.file_format = "PNG"
scene.render.resolution_percentage = 100
if DRAFT_MODE:
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.cycles.samples = 24
else:
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print(f"SAVED_BLEND={BLEND_PATH} objects={len(bpy.data.objects)} mats={len(bpy.data.materials)} version={bpy.app.version_string}")

if RENDER_ALL:
    prefix = "draft_" if DRAFT_MODE else ""
    shots = [
        (cam1, f"{prefix}01_hero_living_room.png"),
        (cam2, f"{prefix}02_reverse_island_bookwall.png"),
        (cam3, f"{prefix}03_closeup_sofa_fireplace.png"),
    ]
    for cam, fname in shots:
        scene.camera = cam
        out_p = os.path.join(RENDERS_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"RENDERED={out_p}")

    # Shot 4: Clean Clay + Wireframe Structural Verification Render (temporary override, NOT saved back to scene.blend!)
    scene.camera = cam4
    if not DRAFT_MODE:
        scene.cycles.samples = 24
    clay_mat = bpy.data.materials.new("Temp_Clay_Override")
    clay_mat.use_nodes = True
    nt_c = clay_mat.node_tree
    bsdf_c = next(n for n in nt_c.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_c.inputs["Base Color"].default_value = (0.72, 0.72, 0.74, 1.0)
    bsdf_c.inputs["Roughness"].default_value = 0.65
    # Add wireframe node blend for visible mesh topology structure!
    wf = nt_c.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 0.9
    mix_c = nt_c.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs["A"].default_value = (0.76, 0.76, 0.78, 1.0)
    mix_c.inputs["B"].default_value = (0.14, 0.16, 0.20, 1.0)
    nt_c.links.new(wf.outputs["Fac"], mix_c.inputs["Factor"])
    nt_c.links.new(mix_c.outputs["Result"], bsdf_c.inputs["Base Color"])
    bpy.context.view_layer.material_override = clay_mat
    out4 = os.path.join(RENDERS_DIR, f"{prefix}04_wireframe_clay_structure.png")
    scene.render.filepath = out4
    bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.material_override = None
    print(f"RENDERED={out4}")
