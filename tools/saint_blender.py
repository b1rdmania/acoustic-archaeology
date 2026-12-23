"""Architectural model of The Saint (1980) inside the Commodore / Fillmore East (1926), for Blender + Cycles.

Run:  Blender -b --python tools/saint_blender.py -- [--views section,street,dome,lounge,aerial] [--samples 96] [--out DIR]
Saves exports/saint-1980/saint.blend and PNG renders.

Sources (every dimension below names its source and evidence state):
  W25  Harrison G. Wiseman, Commodore Theater, Job 152 (1925), sheets 12/14/18, via Keith Mueller  (documented)
  KM   Keith Mueller, Fillmore East reconstruction: plan and long section at 1"=20' (8.775 px/ft),
       traced here; checked against the lot (290.6 ft measured vs 291 ft PLUTO)               (inferred)
  S88  Salvati 1988 survey (roof 73'-8", lobby floors)                                         (documented)
  T80  Charles Terrell, The Saint drawings 1980 (dome, levels, front elevation)                (documented/inferred)
  TES  testimony (Leslie, Metro Guys, Lederer, Houskeeper)
  ID81 George Finley, "A Star is Born", Industrial Design Jan/Feb 1981 pp. 30-34 (drawings J. Cappelletto,
       S. Walker; photos P. Jensen), scans in Tim Smith's Flickr album. Long section + dome-level plan p.34
       measured at 3.52 px/ft (dome 76 ft = 268 px)                                              (documented/inferred)
Scenery (neighbour detail, lights, people, stars) is not evidence.

Frame: metres, Z up. X = east (0 at the Second Avenue building line, building runs to -X),
Y = north (0 at the East 6th Street building line).
"""
import bpy, bmesh, json, math, sys, os
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FT = 0.3048
S = json.load(open(os.path.join(ROOT, "viewer", "saint.json")))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return args[args.index(name) + 1] if name in args else default
VIEWS = arg("--views", "section,street,dome,lounge,aerial").split(",")
SAMPLES = int(arg("--samples", "96"))
OUT = arg("--out", os.path.join(ROOT, "exports", "saint-1980"))
RES = arg("--res", "1600x900")
os.makedirs(OUT, exist_ok=True)

f = lambda ft: ft * FT                     # feet -> metres
W = lambda ft_west: -ft_west * FT          # feet west of Second Avenue -> X

# ---------------- dimensions (ft) ----------------
D = dict(
    lot_end=290.6,           # KM section, back of the dressing-room block; PLUTO lot 100 + 191.17
    stage_back=276.4,        # KM section x 255 px
    proscenium=245.2,        # KM section x 528 px; stage depth 29'-0" (W25) -> wall 2 ft
    east_wall=100.9,         # KM section x 1795 px; lobby 100 ft (PLUTO)
    lobby_front_depth=55.8,  # KM section: four-storey front block 2190-2680 px
    aud_y0=3.0, aud_y1=80.5, # KM plan: inner south wall 3 ft in from 6th St, clear width 77.5 (W25 77'-9")
    lot_y1=90.8,             # PLUTO 90.88
    lobby_y0=25.8, lobby_y1=48.5,   # KM plan: entrance lobby walls
    corner_y1=25.8,          # Lion's grocery, KM plan
    stage_floor=-3.3,        # KM section (W25 datum, 0 to -3 ft)
    orch_front=-7.1, orch_rear_x=117.4,   # KM section rake: -7.1 ft at 237 ft, 0 at 117.4 ft west of the avenue
    cornice=57.0,            # W25 +62 above stage -> ~58.7; KM ceiling line 56.4-58.5
    ceil_dome_x=172.6, ceil_dome_d=49.0, ceil_dome_crown=64.0,   # KM section + RCP
    roof=74.0,               # S88 73'-8"; KM 75.6
    roof_slope_x0=238.2, roof_slope_z0=59.6, roof_slope_x1=214.2,  # KM section
    flytower=75.6, tank=81.5,               # KM section
    dressing_h=38.5,                        # KM section
    lobby_passage_h=12.9,                   # KM section
    pros_w=38.0, pros_spring=33.2, pros_crown=39.7,   # W25: 38'-0" wide; 36.5 / 43 above stage (inferred)
    colonnade_x0=215.4, colonnade_x1=244.4, entab=31.0,  # KM section: pilasters and organ screens
    arch_x0=135.6, arch_x1=210.3, arch_spring=31.0, arch_crown=57.9,  # KM section: side-wall arch
    balc_front_x=150.4, balc_front_z=35.5, balc_back_z=55.6,  # T80 front 41 ft east of dome centre; KM slope
    booth_z0=65.0, booth_z1=75.0, booth_x0=100.9, booth_x1=110.0,     # KM projection booth
)
DOME = S["dome"]
R = DOME["radius"]
DCX, DCY = W(276.4 - 85.0), f(41.7)        # dome centre: 85 ft east of the stage back wall (Saint plan, I) on the room centre line (KM)
LOUNGE = f(-3.0)                            # ID81 p.34 section: flat lounge floor ~3 ft below the lobby floor (I)
DANCE = LOUNGE + f(21.3)                    # T80 (ID81 section measures 22 ft): dance floor ~18 ft above the street,
                                            # "raised up even with the first balcony" (Cinema Treasures); crown ~56 ft
SURROUND = DANCE - f(3.7)                   # T80
YC = f((D["aud_y0"] + D["aud_y1"]) / 2)    # section cut: the room's centre line

# ---------------- scene ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
COLL = {}
def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name); scene.collection.children.link(c); COLL[name] = c
    return COLL[name]

# ---------------- materials ----------------
def principled(name, color, rough=0.6, metal=0.0, alpha=1.0, emit=None, emit_strength=0.0, transmission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if transmission: b.inputs["Transmission Weight"].default_value = transmission
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1:
        try: m.surface_render_method = 'DITHERED'
        except Exception: pass
    return m

def brick(name, base=(0.36, 0.16, 0.11), mortar=(0.55, 0.52, 0.48), scale=6.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    geo = nt.nodes.new("ShaderNodeNewGeometry"); nsep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], nsep.inputs[0])
    absx = nt.nodes.new("ShaderNodeMath"); absx.operation = 'ABSOLUTE'; nt.links.new(nsep.outputs["X"], absx.inputs[0])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5; nt.links.new(absx.outputs[0], gt.inputs[0])
    ca = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(sep.outputs["Y"], ca.inputs["X"]); nt.links.new(sep.outputs["Z"], ca.inputs["Y"])
    cb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(sep.outputs["X"], cb.inputs["X"]); nt.links.new(sep.outputs["Z"], cb.inputs["Y"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'VECTOR'
    nt.links.new(gt.outputs[0], mix.inputs["Factor"]); nt.links.new(cb.outputs[0], mix.inputs[4]); nt.links.new(ca.outputs[0], mix.inputs[5])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (*base, 1)
    br.inputs["Color2"].default_value = (base[0] * 0.8, base[1] * 0.85, base[2] * 0.9, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.008
    br.inputs["Brick Width"].default_value = 0.20
    br.inputs["Row Height"].default_value = 0.068
    nt.links.new(mix.outputs[1], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(br.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.85
    return m

def parquet(name):
    """Black-painted parquet (Leslie: "the dancefloor had been painted black. It was parquet"), worn where danced."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    rot = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(sep.outputs["X"], rot.inputs["X"]); nt.links.new(sep.outputs["Y"], rot.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (0.030, 0.026, 0.024, 1); br.inputs["Color2"].default_value = (0.045, 0.036, 0.030, 1)
    br.inputs["Mortar"].default_value = (0.012, 0.010, 0.010, 1); br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.004; br.inputs["Brick Width"].default_value = 0.30; br.inputs["Row Height"].default_value = 0.075
    nt.links.new(rot.outputs[0], br.inputs["Vector"])
    wear = nt.nodes.new("ShaderNodeTexNoise"); wear.inputs["Scale"].default_value = 0.35; nt.links.new(rot.outputs[0], wear.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1); ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(wear.outputs["Fac"], ramp.inputs["Fac"])
    wood = nt.nodes.new("ShaderNodeMix"); wood.data_type = 'RGBA'
    nt.links.new(ramp.outputs["Color"], wood.inputs["Factor"]); nt.links.new(br.outputs["Color"], wood.inputs[6])
    wood.inputs[7].default_value = (0.11, 0.07, 0.045, 1)        # bare wood showing through the paint
    mixf = nt.nodes.new("ShaderNodeMath"); mixf.operation = 'MULTIPLY'; mixf.inputs[1].default_value = 0.35
    nt.links.new(ramp.outputs["Color"], mixf.inputs[0]); nt.links.new(mixf.outputs[0], wood.inputs["Factor"])
    nt.links.new(wood.outputs[2], b.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange"); rough.inputs["To Min"].default_value = 0.22; rough.inputs["To Max"].default_value = 0.55
    nt.links.new(ramp.outputs["Color"], rough.inputs["Value"]); nt.links.new(rough.outputs["Result"], b.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
    nt.links.new(br.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def noisy(name, color, rough=0.7, scale=3.0, amount=0.15):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*(c * (1 - amount) for c in color), 1)
    ramp.color_ramp.elements[1].color = (*(min(1, c * (1 + amount)) for c in color), 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    return m

M = dict(
    brick=brick("brick"),
    brick_dark=brick("brick_dark", base=(0.22, 0.12, 0.09), scale=5.0),
    neigh=brick("neighbour_brick", base=(0.30, 0.20, 0.16), scale=5.0),
    neigh_white=noisy("neighbour_stone", (0.42, 0.40, 0.36), 0.8, 2.0),
    terracotta=noisy("front_stone", (0.78, 0.70, 0.56), 0.7, 4.0, 0.08),
    plaster=noisy("plaster", (0.72, 0.66, 0.55), 0.8, 2.0, 0.05),
    black=principled("saint_black_paint", (0.025, 0.025, 0.03), 0.7),
    gold=principled("gilt", (0.75, 0.55, 0.25), 0.35, 1.0),
    steel=principled("steel", (0.06, 0.06, 0.07), 0.45, 0.9),
    alu=principled("dome_perforated_aluminium", (0.80, 0.82, 0.86), 0.35, 1.0, alpha=0.32, emit=(1.0, 0.10, 0.02), emit_strength=0.5),   # lit red-orange, as in most photos
    strut=principled("dome_frame", (0.12, 0.12, 0.13), 0.4, 0.8),
    dance=parquet("dance_floor_black_parquet"),
    grille=principled("speaker_grille", (0.015, 0.015, 0.018), 0.95),
    strobe=principled("strobe", (1, 1, 1), 0.3, emit=(0.9, 0.95, 1.0), emit_strength=6.0),
    acrylic=principled("formed_acrylic", (0.8, 0.85, 0.9), 0.08, alpha=0.25),
    lounge=principled("lounge_carpet", (0.16, 0.05, 0.06), 0.95),
    concrete=noisy("concrete", (0.45, 0.44, 0.42), 0.9, 6.0, 0.12),
    asphalt=noisy("asphalt", (0.06, 0.06, 0.065), 0.85, 20.0, 0.25),
    roof=noisy("roof_tar", (0.10, 0.10, 0.10), 0.95, 8.0, 0.2),
    glass=principled("glass", (0.05, 0.06, 0.07), 0.05, 0.0, transmission=0.0),
    glass_lit=principled("glass_lit", (0.5, 0.4, 0.3), 0.3, emit=(1.0, 0.72, 0.42), emit_strength=1.2),
    glass_violet=principled("glass_violet", (0.2, 0.1, 0.3), 0.2, emit=(0.45, 0.2, 0.9), emit_strength=3.0),
    window_lit=principled("neighbour_window_lit", (0.6, 0.5, 0.4), 0.4, emit=(1.0, 0.8, 0.55), emit_strength=1.5),
    window_dark=principled("neighbour_window", (0.03, 0.035, 0.04), 0.1, 0.3),
    seat=principled("balcony_risers", (0.12, 0.08, 0.07), 0.8),
    star=principled("star", (1, 1, 1), 0.5, emit=(1.0, 0.95, 0.85), emit_strength=25.0),
    lamp=principled("lamp", (1, 1, 1), 0.5, emit=(1.0, 0.45, 0.08), emit_strength=6.0),
    lamp_red=principled("lamp_red", (1, 0.2, 0.2), 0.5, emit=(1.0, 0.04, 0.02), emit_strength=6.0),
    lamp_magenta=principled("lamp_magenta", (1, 0.2, 0.6), 0.5, emit=(1.0, 0.05, 0.45), emit_strength=6.0),
    lamp_blue=principled("lamp_blue", (0.3, 0.4, 1), 0.5, emit=(0.12, 0.25, 1.0), emit_strength=6.0),
    lamp_yellow=principled("lamp_yellow", (1, 0.8, 0.3), 0.5, emit=(1.0, 0.68, 0.1), emit_strength=6.0),
    neon_red=principled("red_line", (1, 0.1, 0.1), 0.5, emit=(1.0, 0.08, 0.1), emit_strength=8.0),
    coffin=principled("coffin_cabinet", (0.03, 0.03, 0.035), 0.6),
    sidewalk=noisy("sidewalk", (0.38, 0.37, 0.35), 0.85, 4.0, 0.1),
    lounge_cube=principled("carpet_cube", (0.10, 0.04, 0.05), 0.95),
    bar=principled("bar_front", (0.04, 0.035, 0.04), 0.4, 0.3),
    bar_top=principled("bar_top_lit", (0.4, 0.2, 0.1), 0.3, emit=(1.0, 0.35, 0.15), emit_strength=2.0),
    pleat=principled("bar_wall_lit", (0.3, 0.06, 0.05), 0.6, emit=(1.0, 0.18, 0.12), emit_strength=1.2),
    coat=principled("coat_racks", (0.15, 0.13, 0.12), 0.9),
    grating=principled("steel_grating", (0.22, 0.23, 0.25), 0.45, 0.9),
    duct=principled("duct", (0.30, 0.29, 0.28), 0.55, 0.7),
    bar_stone=noisy("bar_front_stone", (0.30, 0.29, 0.28), 0.7, 9.0, 0.18),
    bar_edge=principled("bar_edge_light", (1, 0.8, 0.6), 0.4, emit=(1.0, 0.62, 0.3), emit_strength=6.0),
    bottles=principled("backbar_bottles", (0.5, 0.3, 0.1), 0.2, emit=(1.0, 0.55, 0.2), emit_strength=2.5),
    chain=principled("chain_curtain", (0.85, 0.72, 0.70), 0.32, 1.0),
    glassblock=principled("glass_block_lit", (0.9, 0.3, 0.3), 0.3, emit=(1.0, 0.22, 0.25), emit_strength=5.0),
    fairy=principled("fairy_lights", (1, 0.8, 0.5), 0.5, emit=(1.0, 0.72, 0.38), emit_strength=30.0),
    burst=principled("starburst", (1, 0.8, 0.3), 0.4, emit=(1.0, 0.75, 0.3), emit_strength=12.0),
    flowers=principled("white_flowers", (0.95, 0.95, 0.9), 0.7, emit=(1.0, 0.97, 0.9), emit_strength=0.4),
    screen_pink=principled("monitor_pink", (0.8, 0.4, 0.6), 0.3, emit=(1.0, 0.45, 0.75), emit_strength=4.0),
    screen_blue=principled("monitor_blue", (0.4, 0.5, 0.9), 0.3, emit=(0.45, 0.6, 1.0), emit_strength=4.0),
    gobo_pink=principled("gobo_pink", (0.9, 0.3, 0.6), 0.5, emit=(1.0, 0.25, 0.65), emit_strength=3.0),
    gobo_blue=principled("gobo_blue", (0.3, 0.5, 0.9), 0.5, emit=(0.35, 0.55, 1.0), emit_strength=3.0),
    cove=principled("dome_cove_pink", (1, 0.4, 0.6), 0.5, emit=(1.0, 0.12, 0.45), emit_strength=4.0),
    mast_case=principled("mast_case_acrylic", (0.6, 0.6, 0.7), 0.1, alpha=0.3),
    lounge_concrete=principled("lounge_concrete_polished", (0.12, 0.115, 0.11), 0.18, 0.0),
)

# ---------------- mesh helpers ----------------
SOUTH = []   # objects hidden for the section view

def obj_from_bm(name, bm, mat, c="building", south=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll(c).objects.link(o)
    if mat: o.data.materials.append(mat)
    if south: SOUTH.append(o)
    return o

def box(name, x0, x1, y0, y1, z0, z1, mat, c="building", south=False):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in q])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, mat, c, south)

def prism_xz(name, pts, y0, y1, mat, c="building", south=False):
    """Polygon in the X-Z plane extruded along Y."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    n = len(pts)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, mat, c, south)

def prism_yz(name, pts, x0, x1, mat, c="building", south=False):
    """Polygon in the Y-Z plane extruded along X."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in pts]
    b = [bm.verts.new((x1, y, z)) for y, z in pts]
    bm.faces.new(a); bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n):
        bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, mat, c, south)

def split_south(o, fill=True):
    """Cut an object on the section plane: the part south of YC goes to SOUTH (hidden in the section view)."""
    n = o.copy(); n.data = o.data.copy(); n.name = o.name + "_S"
    for c in o.users_collection: c.objects.link(n)
    for ob, keep_north in ((o, True), (n, False)):
        bm = bmesh.new(); bm.from_mesh(ob.data)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, YC, 0), plane_no=(0, 1, 0),
                                   clear_inner=keep_north, clear_outer=not keep_north)
        cut = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cut and fill:
            try: bmesh.ops.holes_fill(bm, edges=cut, sides=0)
            except Exception: pass
        bm.to_mesh(ob.data); bm.free()
    SOUTH.append(n)
    return o, n

def annulus(name, cx, cy, r0, r1, z0, z1, mat, c="saint", seg=96, south_split=True):
    bm = bmesh.new()
    rings = []
    for z in (z0, z1):
        for r in (r0, r1):
            rings.append([bm.verts.new((cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)])
    bi, bo, ti, to = rings
    for k in range(seg):
        n = (k + 1) % seg
        bm.faces.new((bi[k], bi[n], bo[n], bo[k]))   # bottom
        bm.faces.new((ti[k], to[k], to[n], ti[n]))   # top
        bm.faces.new((bo[k], bo[n], to[n], to[k]))   # outer
        bm.faces.new((bi[k], ti[k], ti[n], bi[n]))   # inner
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, mat, c)
    if south_split: split_south(o)
    return o

def arch_ring(name, cx, z_spring, half, crown, thick, depth, y, mat, c="building", inward=1, south=False, seg=24):
    """Flattened arch moulding (a band following a segmental arch), in the X-Z plane at y, depth along y."""
    rise = crown - z_spring
    Rr = (half * half + rise * rise) / (2 * rise); cz = crown - Rr; a0 = math.asin(half / Rr)
    outer, inner = [], []
    for k in range(seg + 1):
        a = -a0 + 2 * a0 * k / seg
        outer.append((cx + (Rr + thick) * math.sin(a), cz + (Rr + thick) * math.cos(a)))
        inner.append((cx + Rr * math.sin(a), cz + Rr * math.cos(a)))
    pts = [(cx - half - thick, z_spring - 0.01)] + outer + [(cx + half + thick, z_spring - 0.01)] + [(cx + half, z_spring)] + inner[::-1] + [(cx - half, z_spring)]
    # simple: outer arc then inner arc back
    pts = outer + inner[::-1]
    return prism_xz(name, pts, y, y + inward * depth, mat, c, south)

# ================= GROUND AND STREETS =================
box("street_asphalt_2nd", 0, 900, -900, 900, -0.3, 0.0, M["asphalt"], "site")
box("street_asphalt_6th", -900, 0, -900, 0, -0.3, 0.0, M["asphalt"], "site")
box("ground_north", -900, 0, 120 * FT, 900, -0.3, 0.0, M["asphalt"], "site")
box("ground_west", -900, -300 * FT, 0, 900, -0.3, 0.0, M["asphalt"], "site")
# earth under the block, cut on the section plane (poche)
split_south(box("earth", -300 * FT, 0, 0, 120 * FT, -9.0, -6.0, noisy("earth", (0.16, 0.12, 0.09), 0.95, 2.0, 0.2), "site"))
box("sidewalk_2nd_ave", 0, 4.6, -30, 75, 0, 0.15, M["sidewalk"], "site")
box("sidewalk_6th_st", -130, 4.6, -4.6, 0, 0, 0.15, M["sidewalk"], "site")
box("sidewalk_far_2nd", 26, 31, -30, 75, 0, 0.15, M["sidewalk"], "site")
box("sidewalk_far_6th", -130, 4.6, -22, -17.5, 0, 0.15, M["sidewalk"], "site")

# ================= THE AUDITORIUM (1926 shell, Saint state) =================
X_E, X_P, X_SB, X_END = W(D["east_wall"]), W(D["proscenium"]), W(D["stage_back"]), W(D["lot_end"])
Y0, Y1 = f(D["aud_y0"]), f(D["aud_y1"])
T = f(2.0)
ROOF, CORN = f(D["roof"]), f(D["cornice"])
# side walls (south wall on 6th St is cut away for the section)
box("aud_wall_south", X_P, X_E, Y0 - T, Y0, f(-16), ROOF, M["brick"], south=True)
box("aud_wall_north", X_P, X_E, Y1, Y1 + T, f(-16), ROOF, M["brick"])
split_south(box("aud_wall_east", X_E, X_E + T, Y0 - T, Y1 + T, f(-16), ROOF, M["brick"]))
# fire exit way to the north (open court with a low wall to the lot line)
box("north_lot_wall", X_SB, X_E, f(D["lot_y1"]), f(D["lot_y1"]) + T / 2, 0, f(14), M["brick_dark"], "site")
# roof: flat over the house, sloping down toward the proscenium (KM)
roof_pts = [(X_E + T, ROOF), (W(D["roof_slope_x1"]), ROOF), (W(D["roof_slope_x0"]), f(D["roof_slope_z0"])), (X_P, f(D["roof_slope_z0"])),
            (X_P, f(D["roof_slope_z0"]) - 0.6), (W(D["roof_slope_x0"]), f(D["roof_slope_z0"]) - 0.6), (W(D["roof_slope_x1"]), ROOF - 0.6), (X_E + T, ROOF - 0.6)]
split_south(prism_xz("aud_roof", roof_pts, Y0 - T, Y1 + T, M["roof"]))
# the Saint painted the house black ("The walls were black", Houskeeper): lining on the inside faces
box("lining_north", X_P + T / 2, X_E, Y1 - 0.06, Y1, f(-16), CORN, M["black"])
box("lining_south", X_P + T / 2, X_E, Y0, Y0 + 0.06, f(-16), CORN, M["black"], south=True)
split_south(box("lining_east", X_E - 0.06, X_E, Y0, Y1, f(-16), CORN, M["black"]))
# roof trusses (steel) under the roof, every ~18 ft
for k in range(9):
    x = X_E - f(10) - k * f(16)
    if x < W(D["roof_slope_x1"]): break
    split_south(prism_xz(f"truss_{k}", [(x - 0.12, ROOF - 0.6), (x + 0.12, ROOF - 0.6), (x + 0.12, f(D["cornice"]) + 1.0), (x - 0.12, f(D["cornice"]) + 1.0)], Y0, Y1, M["steel"]))
# plaster ceiling at the cornice, with the 1926 ceiling dome (kept in 1980: the gutting photos show it standing)
ceil = prism_xz("aud_ceiling", [(X_E, CORN + 0.3), (X_P, CORN + 0.3), (X_P, CORN), (X_E, CORN)], Y0, Y1, M["plaster"])
split_south(ceil)
cdx, cdr = W(D["ceil_dome_x"]), f(D["ceil_dome_d"]) / 2
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1.0)
for v in bm.verts: v.co = Vector((v.co.x * cdr, v.co.y * cdr, v.co.z * f(D["ceil_dome_crown"] - D["cornice"])))
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context='VERTS')
bmesh.ops.translate(bm, verts=bm.verts, vec=(cdx, YC, CORN + 0.3))
split_south(obj_from_bm("ceiling_dome_1926", bm, M["plaster"]), fill=False)
# cornice moulding along both walls
for y0, y1, s in ((Y1 - 0.5, Y1, False), (Y0, Y0 + 0.5, True)):
    box(f"cornice_{'S' if s else 'N'}", X_P, X_E, y0, y1, CORN - 0.6, CORN, M["gold"], south=s)
# side-wall arches and the colonnade by the proscenium (KM section; gilt mouldings on black walls)
for y, inward, s in ((Y1, -1, False), (Y0, 1, True)):
    ax0, ax1 = W(D["arch_x1"]), W(D["arch_x0"])
    arch_ring(f"wall_arch_{'S' if s else 'N'}", (ax0 + ax1) / 2, f(D["arch_spring"]), (ax1 - ax0) / 2, f(D["arch_crown"]), 0.7, 0.35, y, M["gold"], inward=inward, south=s)
    for xx in (ax0, ax1):
        box(f"arch_pier_{'S' if s else 'N'}_{xx:.0f}", xx - 0.5, xx + 0.5, y - 0.35 if inward < 0 else y, y if inward < 0 else y + 0.35, f(D["stage_floor"]), f(D["arch_spring"]), M["gold"], south=s)
    for k in range(6):   # pilasters of the organ screens
        x = W(D["colonnade_x1"]) + k * (W(D["colonnade_x0"]) - W(D["colonnade_x1"])) / 5
        box(f"pilaster_{'S' if s else 'N'}_{k}", x - 0.35, x + 0.35, y - 0.6 if inward < 0 else y, y if inward < 0 else y + 0.6, f(D["stage_floor"]), f(D["entab"]), M["plaster"], south=s)
    box(f"entablature_{'S' if s else 'N'}", W(D["colonnade_x1"]) - 0.5, W(D["colonnade_x0"]) + 0.5, y - 0.9 if inward < 0 else y, y if inward < 0 else y + 0.9, f(D["entab"]), f(D["entab"]) + 1.1, M["gold"], south=s)
# the organ lofts behind the screens: the Saint's amplifier room (Leslie + W25)
for y0, y1, s in ((Y1 - f(8), Y1, False), (Y0, Y0 + f(8), True)):
    box(f"organ_loft_{'S' if s else 'N'}", W(D["colonnade_x1"]), W(D["colonnade_x0"]), y0, y1, f(15), f(D["entab"]), M["black"], south=s)

# proscenium wall with the 38 ft arch (W25), kept by the Saint
pw, ps, pc = f(D["pros_w"]) / 2, f(D["pros_spring"]), f(D["pros_crown"])
rise = pc - ps; Rp = (pw * pw + rise * rise) / (2 * rise); pcz = pc - Rp; pa0 = math.asin(pw / Rp)
def pros_wall(name, ya, yb, south):
    # wall from ya to yb (Y), with the opening centred on YC
    pts_l = [(ya, f(D["stage_floor"])), (min(yb, YC - pw), f(D["stage_floor"]))]
    return pts_l
bm = bmesh.new()
# build the proscenium as a Y-Z face with the arch cut out, by assembling quads around the opening
def yz_poly(name, pts, x0, x1, mat, south=False):
    return prism_yz(name, pts, x0, x1, mat, south=south)
arc = [(YC + Rp * math.sin(a), pcz + Rp * math.cos(a)) for a in [-pa0 + 2 * pa0 * k / 24 for k in range(25)]]
left = [(Y0, f(D["stage_floor"])), (YC - pw, f(D["stage_floor"])), (YC - pw, ps)] + [p for p in arc if p[0] <= YC] + [(YC, CORN + 0.3), (Y0, CORN + 0.3)]
right = [(YC, CORN + 0.3)] + [p for p in arc if p[0] >= YC] + [(YC + pw, ps), (YC + pw, f(D["stage_floor"])), (Y1, f(D["stage_floor"])), (Y1, CORN + 0.3)]
yz_poly("proscenium_wall_S", left, X_P - T / 2, X_P + T / 2, M["black"], south=True)
yz_poly("proscenium_wall_N", right[:1] + right[1:], X_P - T / 2, X_P + T / 2, M["black"])
# gilt frame round the arch ("the artwork outlining the arch was still there", Houskeeper)
frame = [(YC + (Rp + 0.9) * math.sin(a), pcz + (Rp + 0.9) * math.cos(a)) for a in [-pa0 + 2 * pa0 * k / 24 for k in range(25)]]
for k in range(24):
    a, b = arc[k], arc[k + 1]; c2, d2 = frame[k + 1], frame[k]
    o = prism_yz(f"pros_frame_{k}", [a, b, c2, d2], X_P + T / 2, X_P + T / 2 + 0.4, M["gold"])
    if (a[0] + b[0]) / 2 < YC: SOUTH.append(o)
for yy, s in ((YC - pw - 0.9, True), (YC + pw, False)):
    box(f"pros_jamb_{'S' if s else 'N'}", X_P + T / 2, X_P + T / 2 + 0.4, yy, yy + 0.9, f(D["stage_floor"]), ps, M["gold"], south=s)
# the area above the ceiling between the proscenium and the slope of the roof
prism_xz("pros_upper_wall", [(X_P - T / 2, CORN + 0.3), (X_P + T / 2, CORN + 0.3), (X_P + T / 2, f(D["roof_slope_z0"])), (X_P - T / 2, f(D["roof_slope_z0"]))], Y0, Y1, M["brick"])

# stage house (fly tower), water-tank tower and the dressing-room block
split_south(box("stage_floor", X_SB, X_P, Y0, Y1, f(D["stage_floor"]) - 0.3, f(D["stage_floor"]), M["concrete"]))
box("fly_wall_south", X_SB, X_P, Y0 - T, Y0, f(-16), f(D["flytower"]), M["brick"], south=True)
box("fly_wall_north", X_SB, X_P, Y1, Y1 + T, f(-16), f(D["flytower"]), M["brick"])
split_south(box("fly_wall_back", X_SB - T, X_SB, Y0 - T, Y1 + T, f(-16), f(D["flytower"]), M["brick"]))
split_south(box("fly_roof", X_SB - T, X_P, Y0 - T, Y1 + T, f(D["flytower"]) - 0.4, f(D["flytower"]), M["roof"]))
box("tank_tower", W(256), X_P, Y0 + f(30), Y0 + f(45), f(D["flytower"]), f(D["tank"]), M["brick_dark"])
split_south(box("dressing_block", X_END, X_SB - T, Y0 - T, Y1 + T, 0, f(D["dressing_h"]), M["brick_dark"]))

# ================= FLOORS INSIDE =================
# The Saint levelled the old raked orchestra into one flat lounge floor (ID81 p.34 section), stepping up to the
# rear cross lobby under the balcony. The bar sat in the old stage area (ID81 p.34; Metro Guys).
X_LR = W(125.0)                                   # east end of the flat lounge floor (ID81 section, I)
split_south(box("lounge_floor", X_P, X_LR, Y0, Y1, LOUNGE - 0.3, LOUNGE, M["lounge_concrete"]))
for k in range(4):                                # steps up to the rear lobby (I)
    xa = X_LR + k * f(2.0)
    split_south(box(f"lounge_step_{k}", xa, xa + f(2.0), Y0, Y1, LOUNGE - 0.3, LOUNGE + (0 - LOUNGE) * (k + 1) / 4, M["lounge"]))
split_south(box("rear_floor", X_LR + f(8), X_E, Y0, Y1, -0.3, 0.0, M["concrete"]))
# carpeted banquettes round the lounge (Andreucetti, GCN; Metro Guys), along both side walls (positions I)
for y0, y1, s in ((Y1 - f(5), Y1, False), (Y0, Y0 + f(5), True)):
    box(f"banquette_{'S' if s else 'N'}", X_P + f(4), X_LR - f(4), y0, y1, LOUNGE, LOUNGE + f(1.5), M["seat"], south=s)
    box(f"banquette_back_{'S' if s else 'N'}", X_P + f(4), X_LR - f(4), (y1 - 0.25) if not s else y0, y1 if not s else y0 + 0.25, LOUNGE, LOUNGE + f(3.2), M["seat"], south=s)
# seating: stepped carpeted islands and carpet-covered wood cubes (ID81 p.34 photo and caption: the rubber cubes
# "had to be replaced (fire regulations) with carpet-covered wood units"; the 2020 tour draws the same). Sizes,
# count and layout are read loosely off the photos (I).
import random
random.seed(11)
ISLANDS = [(DCX + f(4), YC + f(12), f(18), f(11)), (DCX - f(10), YC - f(13), f(16), f(10)),
           (DCX + R + f(6), YC - f(8), f(14), f(10)), (DCX - f(30), YC + f(6), f(12), f(9))]
for i, (cx, cy, w, d) in enumerate(ISLANDS):
    for t in range(3):
        inset = f(1.6) * t
        box(f"island_{i}_{t}", cx - w / 2 + inset, cx + w / 2 - inset, cy - d / 2 + inset, cy + d / 2 - inset,
            LOUNGE + f(1.25) * t, LOUNGE + f(1.25) * (t + 1), M["lounge_cube"], "saint", south=(cy < YC))
for k in range(30):
    cx, cy, w, d = random.choice(ISLANDS)
    a = random.random() * 2 * math.pi; r = max(w, d) / 2 + f(3) + random.random() * f(6)
    x, y = cx + r * math.cos(a), cy + r * math.sin(a)
    if abs(y - YC) > (Y1 - Y0) / 2 - f(8): continue
    sz = f(random.choice((1.5, 1.5, 2.0)))
    box(f"cube_{k}", x - sz / 2, x + sz / 2, y - sz / 2, y + sz / 2, LOUNGE, LOUNGE + sz, M["lounge_cube"], "saint", south=(y < YC))
# the back bar in the old stage area (ID81 p.34: "Bar is at right in original stage area"), counter and back wall
SF = f(D["stage_floor"])
# Smith photos "Back bar", "The back bar from the stairs", "Above the back bar": a long counter with a lit
# front edge and steel top, a back bar of bottles and registers, a tall chain curtain behind with two glowing
# glass-block panels, a track of spots, a rain of tiny lights hung from above, and gold starburst arrangements
# at the ends. Sizes are read off the photos (I).
split_south(box("bar_counter", X_P - f(10), X_P - f(7), YC - f(26), YC + f(26), SF, SF + f(3.6), M["bar_stone"]))
split_south(box("bar_top", X_P - f(10.3), X_P - f(6.7), YC - f(26.3), YC + f(26.3), SF + f(3.6), SF + f(3.8), M["steel"]))
split_south(box("bar_edge_light", X_P - f(6.75), X_P - f(6.6), YC - f(26.3), YC + f(26.3), SF + f(3.45), SF + f(3.6), M["bar_edge"]))
split_south(box("bar_back_wall", X_SB + T, X_SB + T + 0.15, Y0, Y1, SF, f(40), M["chain"]))
split_south(box("bar_backbar", X_SB + T + 0.15, X_SB + T + 0.8, YC - f(24), YC + f(24), SF, SF + f(3.2), M["bar"]))
split_south(box("bar_bottles", X_SB + T + 0.15, X_SB + T + 0.5, YC - f(24), YC + f(24), SF + f(3.4), SF + f(6.5), M["bottles"]))
for k in range(5):
    yy = YC + f(-20 + 10 * k)
    box(f"bar_register_{k}", X_SB + T + 0.3, X_SB + T + 0.75, yy - 0.3, yy + 0.3, SF + f(3.2), SF + f(4.4), M["screen_blue"], "saint", south=(yy < YC))
for k, yy in enumerate((YC - f(11), YC + f(11))):
    box(f"bar_glassblock_{k}", X_SB + T + 0.16, X_SB + T + 0.24, yy - f(7), yy + f(7), SF + f(9), SF + f(19), M["glassblock"], "saint", south=(yy < YC))
split_south(box("bar_track", X_P - f(9), X_P - f(8.6), Y0 + f(6), Y1 - f(6), f(16), f(16.4), M["steel"]))
random.seed(5)
bm = bmesh.new()
for k in range(700):                                 # the rain of tiny lights over the bar (photo; count I)
    x = X_SB + T + 1.0 + random.random() * (X_P - f(6) - X_SB - T - 1.0); y = YC + (random.random() - 0.5) * f(56)
    if y < YC: continue
    z = SF + f(9) + random.random() * f(22)
    r2 = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.03); bmesh.ops.translate(bm, verts=r2["verts"], vec=(x, y, z))
obj_from_bm("bar_fairy_lights", bm, M["fairy"], "saint")
def starburst(name, x, y, z, size, mat, south=False):
    bm = bmesh.new(); rnd = random.Random(hash(name) & 0xffff)
    for k in range(40):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.2, 1))).normalized()
        r2 = bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.02, radius2=0.002, depth=size * rnd.uniform(0.5, 1))
        q = Vector((0, 0, 1)).rotation_difference(d)
        bmesh.ops.rotate(bm, verts=r2["verts"], cent=(0, 0, 0), matrix=q.to_matrix())
        bmesh.ops.translate(bm, verts=r2["verts"], vec=Vector((x, y, z)) + d * size * 0.45)
    return obj_from_bm(name, bm, mat, "saint", south)
for k, yy in enumerate((YC - f(27), YC + f(27))):
    starburst(f"bar_starburst_{k}", X_P - f(8.5), yy, SF + f(5.5), f(4.5), M["burst"], south=(yy < YC))
def flowers(name, x, y, z, size, south=False):
    bm = bmesh.new(); rnd = random.Random(hash(name) & 0xffff)
    for k in range(60):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), abs(rnd.gauss(0, 1)) + 0.3)).normalized() * rnd.uniform(0.3, 1) * size
        r2 = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size * 0.09); bmesh.ops.translate(bm, verts=r2["verts"], vec=(x + d.x, y + d.y, z + d.z))
    return obj_from_bm(name, bm, M["flowers"], "saint", south)
for k, yy in enumerate((YC - f(12), YC + f(2), YC + f(16))):
    flowers(f"flowers_bar_{k}", X_P - f(8.5), yy, SF + f(4.5), f(2.2), south=(yy < YC))
split_south(box("lockers_over_bar", X_SB + T, X_SB + T + f(14), Y0, Y1, SF + f(18), SF + f(19), M["steel"]))
# juice bars in the lounge: "a large lounge with several juice bars" (Wikipedia, The Saint). Count, size and
# places are not recorded: two short counters at the lobby end of the lounge, one each side (I).
for nm, s_ in (("N", False), ("S", True)):
    yy = (YC + f(24)) if not s_ else (YC - f(24))
    box(f"juice_bar_{nm}", X_LR - f(22), X_LR - f(8), yy - f(1.5), yy + f(1.5), LOUNGE, LOUNGE + f(3.6), M["bar"], "saint", south=s_)
    box(f"juice_bar_top_{nm}", X_LR - f(22.3), X_LR - f(7.7), yy - f(1.8), yy + f(1.8), LOUNGE + f(3.6), LOUNGE + f(3.8), M["bar_top"], "saint", south=s_)
for nm, s_ in (("N", False), ("S", True)):
    flowers(f"flowers_juice_{nm}", X_LR - f(15), (YC + f(24)) if not s_ else (YC - f(24)), LOUNGE + f(4.4), f(1.8), south=s_)
for i, (cx, cy, w, d) in enumerate(ISLANDS):
    flowers(f"flowers_island_{i}", cx, cy, LOUNGE + f(3.75), f(1.6), south=(cy < YC))
# Smith photos of the lounge: TV monitors and video screens hung all round, coloured gobo projections on the
# walls, white flower arrangements. Count and places I.
MON = [(DCX - f(34), YC + f(14)), (DCX - f(12), YC + f(14)), (DCX + f(12), YC + f(14)), (DCX + f(34), YC + f(14)),
       (DCX - f(34), YC - f(14)), (DCX + f(12), YC - f(14)), (0, f(33)), (0, -f(33))]
for k, (mx, my) in enumerate(MON):
    mx = mx if abs(mx) > 1 else DCX
    my = my if abs(my) > 20 else YC + my
    box(f"monitor_{k}", mx + 0.25, mx + 0.75, my - 0.55, my + 0.55, LOUNGE + f(8.5), LOUNGE + f(11.0), M["black"], "saint", south=(my < YC))
    box(f"monitor_screen_{k}", mx + 0.75, mx + 0.78, my - 0.5, my + 0.5, LOUNGE + f(8.65), LOUNGE + f(10.85), M["screen_pink"] if k % 2 else M["screen_blue"], "saint", south=(my < YC))
for k in range(6):
    gx = X_P + f(20) + k * f(16); wy = Y1 - 0.03 if k % 2 == 0 else Y0 + 0.03
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=f(3.5))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(gx, wy, LOUNGE + f(8)))
    obj_from_bm(f"gobo_{k}", bm, M["gobo_pink"] if k % 3 else M["gobo_blue"], "saint", south=(wy < YC))
# automated coat racks between the lobby and the lounge (ID81 p.33), under the balcony
for k in range(6):
    split_south(box(f"coat_rack_{k}", W(110 + k * 2.6), W(109.4 + k * 2.6), Y0 + f(8), Y1 - f(8), f(1), f(8), M["coat"]))
# cross lobby behind the old rear orchestra, under the balcony and mezzanine (W25 / KM): ceiling at +15 ft
split_south(box("rear_lobby_ceiling", X_E, W(117.4), Y0, Y1, f(15), f(16), M["plaster"]))
split_south(box("rear_lobby_wall", W(117.4) - 0.2, W(117.4), Y0, Y1, 0, f(15), M["black"]))
# mezzanine / cut-back lower balcony structure under the upper balcony (1980 gutting photos: trusses exposed)
split_south(prism_xz("balcony_structure", [(X_E, f(16)), (W(117.4), f(16)), (W(D["balc_front_x"]), f(D["balc_front_z"]) - 2.2), (X_E, f(D["balc_back_z"]) - 2.6)], Y0, Y1, M["steel"]))
# ================= THE UPPER BALCONY (kept in 1980) =================
bx0, bz0, bz1 = W(D["balc_front_x"]), f(D["balc_front_z"]), f(D["balc_back_z"])
n_steps = 16
pts = [(bx0, bz0 - 2.2), (bx0, bz0)]
for k in range(n_steps):
    xa = bx0 + (X_E - bx0) * k / n_steps; xb = bx0 + (X_E - bx0) * (k + 1) / n_steps
    za = bz0 + (bz1 - bz0) * (k + 1) / n_steps
    pts += [(xa, za), (xb, za)]
pts += [(X_E, bz1), (X_E, bz0 - 2.2 + (bz1 - bz0) * 0.75)]
split_south(prism_xz("upper_balcony", pts, Y0, Y1, M["seat"]))
split_south(box("balcony_front_rail", bx0 - 0.15, bx0, Y0, Y1, bz0, bz0 + 1.0, M["gold"]))
split_south(box("projection_booth", X_E, W(D["booth_x1"]), Y0 + f(20), Y1 - f(20), f(D["booth_z0"]), f(D["booth_z1"]), M["black"]))

# ================= THE DOME (ID81: 76 ft x 38 ft perforated aluminium, Spitz Space Systems) =================
# Frame: meridian ribs crossed by horizontal hoops, four-sided bays (ID81 photos; Smith dismantling photos).
# Rib and hoop counts are read off photos (I). Skin starts 4 ft above the floor at the perimeter, where it
# meets a two-level riser (ID81 p.30).
SKIN0 = f(4.0)
def dome_shell(name, radius, u, v, mat, z_from):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=radius)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z_from), plane_no=(0, 0, 1), clear_inner=True)
    # open the zenith (the hatch for the mirror ball, ID81): also keeps the wireframe free of pole spikes
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, radius * 0.995), plane_no=(0, 0, 1), clear_outer=True)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX, YC, DANCE))
    return obj_from_bm(name, bm, mat, "saint")
skin = dome_shell("dome_skin", R, 96, 48, M["alu"], SKIN0); split_south(skin, fill=False)
frame_o = dome_shell("dome_frame", R + 0.03, 36, 28, M["strut"], SKIN0)
wf = frame_o.modifiers.new("ribs", 'WIREFRAME'); wf.thickness = 0.10; wf.use_replace = True; wf.use_even_offset = False
split_south(frame_o, fill=False)
annulus("dome_base_band", DCX, YC, R - 0.05, R + 0.12, DANCE + SKIN0, DANCE + SKIN0 + f(2.5), M["strut"])
annulus("zenith_hatch_ring", DCX, YC, f(3.0), f(4.2), DANCE + R - 0.25, DANCE + R + 0.05, M["steel"])
# the dance deck and floor; floor "moves up to 3/8 in." (ID81)
split_south(box("platform_deck", DCX - R - f(2), DCX + R + f(2), YC - R - f(2), YC + R + f(2), DANCE - 0.6, DANCE, M["steel"], "saint"))
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=R - f(7), radius2=R - f(7), depth=0.05)
bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX, YC, DANCE + 0.03))
split_south(obj_from_bm("dance_floor", bm, M["dance"], "saint"))
# two-level perimeter riser (ID81 p.30; T80 5.5 ft deep), bass built in (TES)
annulus("riser_1", DCX, YC, R - f(7), R - 0.05, DANCE, DANCE + f(1.5), M["seat"])
annulus("riser_2", DCX, YC, R - f(3.5), R - 0.05, DANCE, DANCE + f(3.0), M["seat"])
# the glowing pink line where the riser meets the skin, all round (Smith photos)
annulus("dome_cove", DCX, YC, R - f(0.5), R - 0.05, DANCE + f(3.0), DANCE + f(3.3), M["cove"])
# light banks on poles round the rim: racks of sealed-beam lamps tilted up at the dome (Smith photos).
# Eight, evenly spaced and clear of the booth (count and size I).
for k in range(8):
    a = 2 * math.pi * (k + 0.5) / 8
    rr = R - f(2.0); px, py = DCX + rr * math.cos(a), YC + rr * math.sin(a)
    s_ = py < YC - 0.3
    box(f"light_bank_pole_{k}", px - 0.07, px + 0.07, py - 0.07, py + 0.07, DANCE + f(3), DANCE + f(14), M["steel"], "saint", south=s_)
    o = box(f"light_bank_{k}", -0.08, 0.08, -f(2.2), f(2.2), -f(1.6), f(1.6), M["steel"], "saint", south=s_)
    o.location = (px, py, DANCE + f(15)); o.rotation_euler = (0, math.radians(-40), a)
    bm = bmesh.new()
    for i in range(4):
        for j in range(3):
            r2 = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.12, radius2=0.12, depth=0.05)
            bmesh.ops.rotate(bm, verts=r2["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
            bmesh.ops.translate(bm, verts=r2["verts"], vec=(-0.1, f(-1.65 + 1.1 * i), f(-1.0 + 1.0 * j)))
    lo = obj_from_bm(f"light_bank_lamps_{k}", bm, M["lamp"], "saint", s_)
    lo.location = o.location; lo.rotation_euler = o.rotation_euler
# ---- the steel table under the floor (ID81 p.31 and p.34 sections) ----
# a central hub with raking V struts to the deck, columns down to footings, and big round ring ducts under the deck.
# Column positions and steel sizes are not documented (I); the duct rings read as circles in both sections.
HUB = DANCE - f(13)
for k in range(4):
    a = 2 * math.pi * k / 4 + math.pi / 4
    px, py = DCX + f(13) * math.cos(a), YC + f(13) * math.sin(a)
    # raking strut from the hub to the deck
    v = Vector((px - DCX, py - YC, (DANCE - 0.6) - HUB)); L = v.length
    o = box(f"v_strut_{k}", -0.14, 0.14, -0.14, 0.14, 0, L, M["steel"], "saint")
    o.location = (DCX, YC, HUB); o.rotation_euler = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_euler()
    if py < YC: SOUTH.append(o)
# Heavy square steel posts, few of them, as in the lounge photos (ID81 p.34; Smith 3346246623) and the 2020 tour.
# Number and grid are inferred; the drawings show the type, not a column schedule.
COLS = [(dx, dy) for dx in (-f(34), -f(12), f(12), f(34)) for dy in (-f(14), f(14))] + [(0, -f(33)), (0, f(33))]
for k, (dx, dy) in enumerate(COLS):
    x, y = DCX + dx, YC + dy
    box(f"column_{k}", x - 0.23, x + 0.23, y - 0.23, y + 0.23, LOUNGE, DANCE - 0.6, M["steel"], "saint", south=(y < YC))
box("hub_column", DCX - 0.45, DCX + 0.45, YC - 0.45, YC + 0.45, LOUNGE, HUB + 0.4, M["steel"], "saint")
for ring_r, rr in ((f(28.5), f(2.0)), (f(33.5), f(2.0))):
    bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=72, radius=ring_r)
    me = bpy.data.meshes.new("tmp"); bm.to_mesh(me); bm.free()
    cu = bpy.data.curves.new(f"duct_{ring_r:.0f}", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rr; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); sp.points.add(71); sp.use_cyclic_u = True
    for k in range(72):
        a = 2 * math.pi * k / 72; sp.points[k].co = (DCX + ring_r * math.cos(a), YC + ring_r * math.sin(a), DANCE - 0.6 - rr - 0.1, 1)
    o = bpy.data.objects.new(f"duct_{ring_r:.0f}", cu); coll("saint").objects.link(o); o.data.materials.append(M["duct"])
    bpy.data.meshes.remove(me)
# ruby neon round the deck edge and under it (ID81: 400 ft of ruby neon on the ramps and stair)
annulus("deck_neon", DCX, YC, R + f(2) - 0.04, R + f(2), DANCE - 0.62, DANCE - 0.57, M["neon_red"])
# ---- the steelwork in the lounge (ID81 p.33-34 text and photos; Smith 3346246623, 3347083088):
# "two lengthy ramps joining at a 'grand staircase' leading to the dome level", steel grating, ruby neon.
# The photos show the ramps as long grating walkways at mid-height through the lounge, landings, and flights up
# through the space. Routes and heights here are inferred from the photos and the p.34 plan (I).
MID = LOUNGE + f(9.5)                                # walkway level (I)
def flight(name, x0, y0, z0, x1, y1, z1, width, south, step=True):
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); ang = math.atan2(dy, dx)
    if step:
        n = max(2, int(abs(z1 - z0) / f(0.6)))
        for k in range(n):
            o = box(f"{name}_{k}", 0, L / n, -width / 2, width / 2, -0.05, 0, M["grating"], "saint")
            o.location = (x0 + dx * k / n, y0 + dy * k / n, z0 + (z1 - z0) * (k + 1) / n); o.rotation_euler[2] = ang
            if south: SOUTH.append(o)
    else:
        v = Vector((dx, dy, z1 - z0))
        o = box(f"{name}_deck", 0, v.length, -width / 2, width / 2, -0.06, 0, M["grating"], "saint")
        o.location = (x0, y0, z0); o.rotation_euler = (0, -math.atan2(z1 - z0, L), ang)
        if south: SOUTH.append(o)
    nx, ny = -dy / L, dx / L
    for side in (-1, 1):                              # rails with ruby neon along them
        v = Vector((dx, dy, z1 - z0))
        for hz, mat, th in ((1.0, M["steel"], 0.03), (0.95, M["neon_red"], 0.022)):
            o = box(f"{name}_rail_{side}_{hz}", -th, th, -th, th, 0, v.length, mat, "saint")
            o.location = (x0 + nx * side * width / 2, y0 + ny * side * width / 2, z0 + hz)
            o.rotation_euler = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_euler()
            if south: SOUTH.append(o)
        for k in range(int(L / 1.8) + 1):             # stanchions
            t = k / max(1, int(L / 1.8))
            px, py, pz = x0 + dx * t + nx * side * width / 2, y0 + dy * t + ny * side * width / 2, z0 + (z1 - z0) * t
            box(f"{name}_post_{side}_{k}", px - 0.025, px + 0.025, py - 0.025, py + 0.025, pz, pz + 1.0, M["steel"], "saint", south=south)
def landing(name, x, y, w, d, z, south):
    box(name, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 0.12, z, M["grating"], "saint", south=south)
    for sx in (-1, 1):
        box(f"{name}_leg_{sx}", x + sx * (w / 2 - 0.1) - 0.08, x + sx * (w / 2 - 0.1) + 0.08, y - 0.08, y + 0.08, LOUNGE, z - 0.12, M["steel"], "saint", south=south)
XJ = DCX - R + f(10)                                 # the junction landing under the west edge of the deck (I)
landing("junction", XJ, YC, f(12), f(14), MID, False)
for side in (-1, 1):
    s = side < 0
    yr = YC + side * f(24)
    # the long ramp: rises gently from the lounge floor by the coat racks (east) toward the stage end
    flight(f"ramp_{side}", DCX + R + f(14), yr, LOUNGE + f(1.0), DCX - f(6), yr, MID, f(6), s, step=False)
    landing(f"ramp_end_{side}", DCX - f(9), yr, f(7), f(7), MID, s)
    flight(f"ramp_link_{side}", DCX - f(12), yr, MID, XJ + f(6), YC + side * f(6), MID, f(6), s, step=False)
    # entry steps from the floor up to the ramp foot
    flight(f"ramp_foot_{side}", DCX + R + f(24), yr, LOUNGE, DCX + R + f(14), yr, LOUNGE + f(1.0), f(6), s)
# the grand staircase (I): from the junction under the deck up to a landing in the 16 ft strip between the dome
# and the proscenium, where the p.34 plan draws switchbacks; flights run north and south along the strip down to
# the floor by the bar (the "back bar from the stairs" photo), and up to the two back entrances of the dance floor.
XS = DCX - R - f(8)
GM = DANCE - f(5.5)
flight("grand_a", XJ - f(6), YC, MID, XS + f(5), YC, GM, f(8), False)
landing("grand_mid", XS, YC, f(10), f(16), GM, False)
for side in (-1, 1):
    flight(f"strip_flight_{side}", XS, YC + side * f(8), GM, XS, YC + side * f(34), LOUNGE, f(6), side < 0)
    ang = math.radians(180 + side * 30)
    ex, ey = DCX + (R + f(1)) * math.cos(ang), YC + (R + f(1)) * math.sin(ang)
    flight(f"grand_b_{side}", XS + f(2), YC + side * f(6), GM, ex, ey, DANCE, f(6), side < 0)
# two steel spiral stairs at the front (east) end, lounge to dance floor and balcony (ID81 p.33; Metro Guys)
for side in (-1, 1):
    ang = math.radians(side * 42)
    cx, cy = DCX + (R + f(9)) * math.cos(ang), YC + (R + f(9)) * math.sin(ang)
    top = f(D["balc_front_z"]) - f(1)
    box(f"spiral_pole_{side}", cx - 0.08, cx + 0.08, cy - 0.08, cy + 0.08, LOUNGE, top + 1.0, M["steel"], "saint", south=(side < 0))
    n = int((top - LOUNGE) / f(0.65))
    for k in range(n):
        o = box(f"spiral_{side}_{k}", 0, f(3.2), -0.18, 0.28, -0.04, 0, M["grating"], "saint")
        o.location = (cx, cy, LOUNGE + (top - LOUNGE) * (k + 1) / n); o.rotation_euler[2] = k * math.radians(28)
        if side < 0: SOUTH.append(o)
# ================= THE SOUND SYSTEM (ID81 p.30, p.32; testimony) =================
# "a superbly realistic quadraphonic sound system of 336 speakers in 96 groups"; an Audionics Space and Image
# Composer split the music into the dome's quadrants, 14 channels of amplification each; 26,000 W (ID81).
# Documented: 16 sub-bass "mounted under the riser"; high-frequency speakers "mounted on formed acrylic and sealed
# 1.25 in. from the dome", aimed at the dancers; "all of the remaining speakers ... were mounted on a catwalk on the
# outside of the dome" (ID81 p.32), the 12-14 ft "coffins" (Leslie). Tweeters on the tower (testimony).
# Positions: none are documented. Even spacing per quadrant is inferred; group counts other than the 16 subs are
# illustrative, chosen so subs + catwalk + dome + tower groups stay within the documented 96.
QUAD = [principled(f"quadrant_{q}", c, 0.6) for q, c in enumerate(((0.05, 0.05, 0.06),) * 4)]
def ring_obj(name, r, a, z, lx, ly, lz, mat, face_in=True):
    o = box(name, -lx / 2, lx / 2, -ly / 2, ly / 2, 0, lz, mat, "saint")
    o.location = (DCX + r * math.cos(a), YC + r * math.sin(a), z); o.rotation_euler[2] = a
    if r * math.sin(a) < -0.3: SOUTH.append(o)
    return o
quad_of = lambda a: int(((a % (2 * math.pi)) / (math.pi / 2)))
# 16 sub-bass cabinets in the riser, facing the floor (documented count, inferred spacing), with 8 strobes between
for k in range(16):
    a = 2 * math.pi * (k + 0.5) / 16
    if abs(((a - math.pi + math.pi) % (2 * math.pi)) - math.pi) < math.radians(16): continue   # the booth sits here
    ring_obj(f"sub_{k}", R - f(5.0), a, DANCE + 0.05, f(3.0), f(3.0), f(1.4), M["coffin"])
    ring_obj(f"sub_grille_{k}", R - f(6.55), a, DANCE + 0.12, 0.04, f(2.6), f(1.2), M["grille"])
for k in range(8):
    a = 2 * math.pi * k / 8 + math.pi / 8
    ring_obj(f"strobe_{k}", R - f(6.6), a, DANCE + 0.15, 0.05, 0.5, 0.25, M["strobe"])
# catwalk ring hugging the outside of the dome at +23.6 ft (T80; ID81 p.32-33)
HC = f(23.6); RC = math.sqrt(R * R - HC * HC)
annulus("catwalk", DCX, YC, RC + 0.5, RC + 1.7, DANCE + HC - 0.08, DANCE + HC, M["grating"])
annulus("catwalk_rail", DCX, YC, RC + 1.65, RC + 1.7, DANCE + HC, DANCE + HC + 1.0, M["steel"])
for k in range(12):
    a = 2 * math.pi * k / 12
    ring_obj(f"catwalk_hanger_{k}", RC + 1.1, a, DANCE + HC, 0.06, 0.06, R - HC + 1.0, M["steel"])
# the "coffins": long cabinets on the catwalk, laid along it and angled in through the scrim (24 = 6 per quadrant, I)
for k in range(24):
    a = 2 * math.pi * (k + 0.5) / 24
    o = ring_obj(f"coffin_{k}", RC + 0.95, a, DANCE + HC + 0.02, f(2.0), f(13.0), f(2.0), M["coffin"])
    o.rotation_euler = (0, math.radians(-25), a)
    ring_obj(f"coffin_grille_{k}", RC + 0.62, a, DANCE + HC + 0.25, 0.04, f(12.0), f(1.4), M["grille"]).rotation_euler = (0, math.radians(-25), a)
# high-frequency speakers inside the skin on formed acrylic, 1.25 in. from it, aimed at the dancers:
# 32 groups in two bands (8 per quadrant, I)
for band, el in enumerate((math.radians(22), math.radians(42))):
    for k in range(16):
        a = 2 * math.pi * (k + 0.25 + 0.5 * band) / 16
        rr = (R - 0.25) * math.cos(el); zz = DANCE + (R - 0.25) * math.sin(el)
        o = box(f"hf_{band}_{k}", -0.12, 0.12, -0.3, 0.3, -0.2, 0.2, M["coffin"], "saint")
        o.location = (DCX + rr * math.cos(a), YC + rr * math.sin(a), zz); o.rotation_euler = (0, el, a)
        p = box(f"hf_acrylic_{band}_{k}", -0.02, 0.02, -0.38, 0.38, -0.28, 0.28, M["acrylic"], "saint")
        p.location = (DCX + (rr + 0.12) * math.cos(a), YC + (rr + 0.12) * math.sin(a), zz); p.rotation_euler = (0, el, a)
        if rr * math.sin(a) < -0.3: SOUTH.extend((o, p))
# steel stairs up the outside of the dome to the catwalk, one each side at the lobby end (Smith photo
# "View of back stairs to the dome"; places I)
for side in (-1, 1):
    flight(f"back_stair_{'S' if side < 0 else 'N'}", DCX + f(30), YC + side * f(37), DANCE, DCX + f(5.2), YC + side * f(31.5), DANCE + HC, f(3.0), side < 0)
# ================= THE DJ BOOTH (ID81 p.30, p.34; Smith photo "12 o'clock position in the dome") =================
# "This riser blends into a 9 ft high and 20 ft wide control booth that provides the only means of orientation in an
# otherwise symmetrical room" (p.30); "control booth is at left inside the dome" (p.34 plan: the stage end).
# Width and height documented; depth, floor level and fit-out inferred from the photo. The three turntables stood
# on "a 1,500-lb concrete slab ... suspended by pneumatic isolators" (p.32).
BA = math.pi                                          # the stage (west) side
BR = R - f(5.5)                                       # booth centre, set into the riser (I)
def booth_part(name, dr, dt, dz, lr, lt, lz, mat):
    o = box(name, -lr / 2, lr / 2, -lt / 2, lt / 2, 0, lz, mat, "saint")
    o.location = (DCX + (BR + dr) * math.cos(BA) - dt * math.sin(BA), YC + (BR + dr) * math.sin(BA) + dt * math.cos(BA), DANCE + dz)
    o.rotation_euler[2] = BA
    return o
booth_part("booth_floor", 0, 0, 0, f(9), f(20), f(3.0), M["coffin"])              # raised on the riser
booth_part("booth_front", -f(4.3), 0, f(3.0), f(0.4), f(20), f(2.6), M["coffin"])   # parapet: the DJ's head shows above
booth_part("booth_back", f(4.3), 0, f(3.0), f(0.4), f(20), f(6.0), M["coffin"])    # to 9 ft
for s in (-1, 1):
    booth_part(f"booth_end_{s}", 0, s * f(9.8), f(3.0), f(9), f(0.4), f(6.0), M["coffin"])
booth_part("booth_roof", 0, 0, f(9.0) - 0.1, f(9), f(20), 0.1, M["coffin"])
booth_part("turntable_slab", f(0.8), 0, f(3.0), f(2.5), f(6.0), f(2.6), M["concrete"])
for k, dt in enumerate((-f(2.0), 0, f(2.0))):
    booth_part(f"turntable_{k}", f(0.8), dt, f(5.6), f(1.4), f(1.6), 0.1, M["steel"])
booth_part("mixer", f(0.8), f(2.9), f(5.6), f(1.0), f(0.8), 0.12, M["steel"])
booth_part("booth_glow", f(4.05), 0, f(4.5), 0.05, f(18), f(3.0), principled("booth_glow", (0.2, 0.2, 0.25), 0.5, emit=(0.5, 0.55, 1.0), emit_strength=1.5))
# ---- the light tower, "the mothership" (ID81 p.33; Smith photos): a wide flat saucer of radial steel truss
# covered in lamps, on one square column on a hydraulic ram; the Spitz Space System star projector, a dumbbell of
# two spheres, on a lattice post above. ID81: lowest ring 12 ft, projectors 26 ft above the floor at full lift.
# Saucer about 26 ft across (from the photos against the 76 ft dome, I).
RING1, RING2, PROJ = DANCE + f(12), DANCE + f(15), DANCE + f(26)
RS = f(13)
box("mast_column", DCX - f(1.4), DCX + f(1.4), YC - f(1.4), YC + f(1.4), HUB, RING1, M["black"], "saint")
box("mast_case", DCX - f(1.8), DCX + f(1.8), YC - f(1.8), YC + f(1.8), DANCE, DANCE + f(7), M["mast_case"], "saint")
annulus("light_ring_hub", DCX, YC, f(1.4), f(2.6), RING1 - 0.2, RING1 + 0.1, M["steel"], south_split=False)
annulus("light_ring_mid", DCX, YC, RS * 0.55 - 0.1, RS * 0.55 + 0.1, (RING1 + RING2) / 2 - 0.1, (RING1 + RING2) / 2 + 0.1, M["steel"], south_split=False)
annulus("light_ring_rim", DCX, YC, RS - 0.15, RS + 0.15, RING2 - 0.15, RING2 + 0.12, M["steel"], south_split=False)
def strut(name, p0, p1, th, mat):
    v = Vector(p1) - Vector(p0)
    o = box(name, -th, th, -th, th, 0, v.length, mat, "saint")
    o.location = p0; o.rotation_euler = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_euler(); return o
for k in range(16):
    a = 2 * math.pi * k / 16; c, sn = math.cos(a), math.sin(a)
    strut(f"ring_arm_{k}", (DCX + f(2.3) * c, YC + f(2.3) * sn, RING1), (DCX + RS * c, YC + RS * sn, RING2), 0.06, M["steel"])
    if k % 2 == 0:
        strut(f"ring_arm_low_{k}", (DCX + f(1.4) * c, YC + f(1.4) * sn, RING1 - f(4)), (DCX + RS * 0.55 * c, YC + RS * 0.55 * sn, (RING1 + RING2) / 2), 0.045, M["steel"])
for rr, zr, nfix, tag in ((RS, RING2, 72, "rim"), (RS * 0.78, RING1 + (RING2 - RING1) * 0.78, 48, "outer"), (RS * 0.55, (RING1 + RING2) / 2, 32, "mid"), (f(2.4), RING1, 12, "top")):
    for k in range(nfix):
        a = 2 * math.pi * (k + 0.5) / nfix
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.14, radius2=0.10, depth=0.36)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX + rr * math.cos(a), YC + rr * math.sin(a), zr + 0.26))
        obj_from_bm(f"fixture_{tag}_{k}", bm, (M["lamp_red"], M["lamp"], M["lamp_magenta"], M["lamp_blue"], M["lamp_red"], M["lamp_yellow"])[(k // 2) % 6] if k % 2 == 0 else M["steel"], "saint")
for dx, dy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
    box(f"mast_post_{dx}{dy}", DCX + dx * 0.32 - 0.04, DCX + dx * 0.32 + 0.04, YC + dy * 0.32 - 0.04, YC + dy * 0.32 + 0.04, RING1, PROJ, M["steel"], "saint")
box("star_projector_frame", DCX - f(2.4), DCX + f(2.4), YC - 0.35, YC + 0.35, PROJ - 0.4, PROJ + 0.4, M["steel"], "saint")
for k, sx in enumerate((-1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=f(2.1))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX + sx * f(3.3), YC, PROJ))
    obj_from_bm(f"star_projector_{k}", bm, principled("star_machine", (0.85, 0.85, 0.88), 0.15, 0.6), "saint")
# mirror ball under the zenith hatch, part lowered (ID81 p.33)
BALL = Vector((DCX, YC, DANCE + R - f(6)))
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=0.6)
bmesh.ops.translate(bm, verts=bm.verts, vec=BALL)
obj_from_bm("mirror_ball", bm, principled("mirror", (0.9, 0.9, 0.95), 0.02, 1.0), "saint")
# mirror-ball spots on the skin and the floor (scenery: the look of the photos; count and colours I)
SPOT_COLS = {"white": (1.0, 0.85, 0.9), "pink": (1.0, 0.25, 0.7), "blue": (0.3, 0.45, 1.0)}
random.seed(21)
for (cname, col), half in [(c, h) for c in SPOT_COLS.items() for h in (0, 1)]:
    bm = bmesh.new()
    for k in range(200):
        if random.random() < 0.75:
            u, v = random.random() * math.pi + half * math.pi, math.asin(0.12 + 0.8 * random.random())     # north half of the skin
            p = Vector((DCX + 0.96 * R * math.cos(v) * math.cos(u), YC + 0.96 * R * math.cos(v) * math.sin(u), DANCE + 0.96 * R * math.sin(v)))
            nrm = (Vector((DCX, YC, DANCE)) - p).normalized()
        else:
            rr = math.sqrt(random.random()) * (R - f(8)); u = random.random() * math.pi + half * math.pi
            p = Vector((DCX + rr * math.cos(u), YC + rr * math.sin(u), DANCE + 0.05)); nrm = Vector((0, 0, 1))
        r2 = bmesh.ops.create_circle(bm, cap_ends=True, segments=8, radius=random.uniform(0.07, 0.14))
        q = Vector((0, 0, 1)).rotation_difference(nrm)
        bmesh.ops.rotate(bm, verts=r2["verts"], cent=(0, 0, 0), matrix=q.to_matrix())
        bmesh.ops.translate(bm, verts=r2["verts"], vec=p)
    obj_from_bm(f"mirror_spots_{cname}_{half}", bm, principled(f"mirror_spot_{cname}", col, 0.5, emit=col, emit_strength=8.0), "saint", south=bool(half))
box("ball_chain", DCX - 0.015, DCX + 0.015, YC - 0.015, YC + 0.015, DANCE + R - f(4), DANCE + R + 1.0, M["steel"], "saint")
# tweeters on the tower, round the upper light ring (testimony, corroborated; count and size I)
for k in range(12):
    a = 2 * math.pi * (k + 0.5) / 12
    o = box(f"tower_tweeter_{k}", -0.1, 0.1, -0.16, 0.16, 0, 0.22, M["coffin"], "saint")
    o.location = (DCX + (RS - 0.4) * math.cos(a), YC + (RS - 0.4) * math.sin(a), RING2 - 0.4); o.rotation_euler[2] = a
# stars on the inside of the dome (scenery: the planetarium's projection)
random.seed(7)
bm = bmesh.new()
for k in range(900):
    u, v = random.random() * 2 * math.pi, math.asin(0.15 + 0.85 * random.random())
    p = Vector((DCX + 0.97 * R * math.cos(v) * math.cos(u), YC + 0.97 * R * math.cos(v) * math.sin(u), DANCE + 0.97 * R * math.sin(v)))
    if p.y < YC: continue
    r2 = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.035)
    bmesh.ops.translate(bm, verts=r2["verts"], vec=p)
obj_from_bm("stars", bm, M["star"], "saint")

# ================= THE SECOND AVENUE BUILDINGS =================
LY0, LY1 = f(D["lobby_y0"]), f(D["lobby_y1"])
FD = W(D["lobby_front_depth"])
FR = S["front"]
lv = FR["levels"]
# lobby passage (one storey) from the front block to the auditorium
split_south(box("lobby_passage_roof", X_E + T, FD, LY0 - 0.3, LY1 + 0.3, f(D["lobby_passage_h"]), f(D["lobby_passage_h"]) + 0.4, M["roof"]))
for k in range(int((FD - X_E - T) / f(7))):          # gilt coffered ceiling, kept (Smith lobby photos)
    xx = X_E + T + f(3.5) + k * f(7)
    box(f"lobby_coffer_{k}", xx - 0.12, xx + 0.12, LY0, LY1, f(D["lobby_passage_h"]) - 0.5, f(D["lobby_passage_h"]), M["gold"])
for yy in (LY0 + f(6), LY1 - f(6)):
    box(f"lobby_coffer_long_{yy:.1f}", X_E + T, FD, yy - 0.12, yy + 0.12, f(D["lobby_passage_h"]) - 0.5, f(D["lobby_passage_h"]), M["gold"])
box("lobby_passage_wall_N", X_E + T, FD, LY1, LY1 + 0.3, 0, f(D["lobby_passage_h"]), M["brick_dark"])
box("lobby_passage_wall_S", X_E + T, FD, LY0 - 0.3, LY0, 0, f(D["lobby_passage_h"]), M["brick_dark"], south=True)
split_south(box("lobby_floor", X_E, 0, LY0, LY1, -0.2, 0.0, principled("terrazzo", (0.55, 0.5, 0.45), 0.3)))
# front block: four storeys, 55.8 ft deep (KM), floors at 1988 levels (S88)
for k, z in enumerate((15.42, 26.58, 37.83)):
    split_south(box(f"front_floor_{k}", FD, -0.45, LY0, LY1, f(z) - 0.3, f(z), M["concrete"]))
split_south(box("front_roof", FD, -0.45, LY0, LY1, lv[4] - 0.3, lv[4], M["roof"]))
box("front_wall_N", FD, 0, LY1, LY1 + 0.3, 0, lv[5], M["brick"])
box("front_wall_S", FD, 0, LY0 - 0.3, LY0, 0, lv[5], M["brick"], south=True)
split_south(box("front_wall_back", FD - 0.3, FD, LY0, LY1, f(D["lobby_passage_h"]), lv[4], M["brick"]))
# the 1980 front (Terrell's elevation), built as a curve with holes, in the Y-Z plane at X = 0
def front_facade():
    cu = bpy.data.curves.new("front_facade", 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = 0.225
    def spline(pts):
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, (a, b) in enumerate(pts): sp.points[i].co = (a, b, 0, 1)
        sp.use_cyclic_u = True
    Wf = FR["width"]; sh = lv[5]; crown = FR["gable_crown"]
    half, rise = Wf / 2, crown - sh; Rg = (half * half + rise * rise) / (2 * rise); cyg = crown - Rg; a0 = math.asin(half / Rg)
    outer = [(0, 0), (Wf, 0), (Wf, sh)] + [(half + Rg * math.sin(a), cyg + Rg * math.cos(a)) for a in [a0 - 2 * a0 * k / 24 for k in range(1, 24)]] + [(0, sh)]
    spline(outer)
    e = FR["entry"]; ew = (e["x1"] - e["x0"]) / 2; er = e["crown"] - e["spring"]; eR = (ew * ew + er * er) / (2 * er); ecy = e["crown"] - eR; ea = math.asin(ew / eR)
    spline([(e["x0"], 0.02), (e["x1"], 0.02), (e["x1"], e["spring"])] + [(e["x0"] + ew + eR * math.sin(a), ecy + eR * math.cos(a)) for a in [ea - 2 * ea * k / 16 for k in range(1, 16)]] + [(e["x0"], e["spring"])])
    z0, z1 = FR["bay_z"]
    for a, b in FR["bays"]:
        r = (b - a) / 2
        spline([(a, z0), (b, z0), (b, z1 - r)] + [(a + r + r * math.cos(t), z1 - r + r * math.sin(t)) for t in [math.pi * k / 10 for k in range(1, 10)]] + [(a, z1 - r)])
    n0, n1 = FR["niche_z"]
    for a, b in FR["niches"]:
        spline([(a, n0), (b, n0), (b, n1 - 0.4), ((a + b) / 2, n1), (a, n1 - 0.4)])
    o = bpy.data.objects.new("front_facade", cu); coll("building").objects.link(o)
    o.data.materials.append(M["terracotta"])
    # curve local X -> world Y (north), local Y -> world Z; facade face toward +X (the avenue)
    o.rotation_euler = (math.radians(90), 0, math.radians(90))
    o.location = (-0.225, LY0 + (LY1 - LY0 - Wf) / 2, 0)
    return o
fac = front_facade()
Wf = FR["width"]; fy0 = LY0 + (LY1 - LY0 - Wf) / 2
e = FR["entry"]
box("entry_glazing", -0.5, -0.4, fy0 + e["x0"], fy0 + e["x1"], 0, e["crown"], M["glass_lit"])
for a, b in FR["bays"]:
    box(f"bay_glass_{a:.1f}", -0.4, -0.35, fy0 + a, fy0 + b, FR["bay_z"][0], FR["bay_z"][1], M["glass_violet"])
    for z in [FR["bay_z"][0] + 0.8 * k for k in range(1, 13) if FR["bay_z"][0] + 0.8 * k < FR["bay_z"][1] - 0.5]:
        box(f"bay_bar_{a:.1f}_{z:.1f}", -0.36, -0.3, fy0 + a, fy0 + b, z - 0.025, z + 0.025, M["steel"])
for x in [fy0 + FR["bays"][0][0] - 0.25, fy0 + (FR["bays"][0][1] + FR["bays"][1][0]) / 2, fy0 + (FR["bays"][1][1] + FR["bays"][2][0]) / 2, fy0 + FR["bays"][2][1] + 0.25]:
    box(f"pinnacle_pier_{x:.1f}", 0.0, 0.25, x - 0.14, x + 0.14, FR["bay_z"][0], FR["bay_z"][1] + 0.6, M["terracotta"])
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.16, radius2=0.0, depth=0.9)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.1, x, FR["bay_z"][1] + 1.05)); obj_from_bm(f"pinnacle_{x:.1f}", bm, M["terracotta"])
box("second_floor_band", 0.0, 0.18, fy0 - 0.05, fy0 + Wf + 0.05, lv[1] - 0.15, lv[1] + 0.25, M["terracotta"])

# ================= NEIGHBOURS (scenery from the 1940 tax photo and Mueller's plan) =================
def neighbour(name, x0, x1, y0, y1, h, mat, seed, face_x=True, face_y=None):
    box(name, x0, x1, y0, y1, 0, h, mat, "neighbours")
    random.seed(seed)
    z = 4.6
    while z < h - 2:
        if face_x:
            y = y0 + 1.0
            while y < y1 - 1.6:
                box(f"{name}_w_{z:.0f}_{y:.0f}", x1, x1 + 0.05, y, y + 1.2, z, z + 1.8, M["window_lit"] if random.random() > 0.9 else M["window_dark"], "neighbours")
                y += 2.6
        if face_y is not None:
            x = x0 + 1.0
            while x < x1 - 1.6:
                box(f"{name}_wy_{z:.0f}_{x:.0f}", x, x + 1.2, face_y - 0.05, face_y, z, z + 1.8, M["window_lit"] if random.random() > 0.9 else M["window_dark"], "neighbours")
                x += 2.6
        z += 3.3
neighbour("lions_corner", W(100), 0, 0, LY0 - 0.3, f(66), M["neigh"], 1, True, 0.0)
neighbour("ratners", W(100), 0, LY1 + 0.3, f(118), f(70), M["neigh_white"], 2)
neighbour("north_2nd_ave", W(100), 0, f(118), f(200), f(60), M["neigh"], 3)
neighbour("across_2nd_ave", 31, 55, -30, 75, f(70), M["neigh"], 4, False)
neighbour("across_6th_st", -130, 4.6, -45, -22, f(65), M["neigh"], 5, False, -22)
ACROSS_6TH = [o for o in coll("neighbours").objects if o.name.startswith("across_6th_st") or o.name.startswith("lions_corner")]
box("behind_north", X_SB, W(100), f(D["lot_y1"]) + 0.3, f(D["lot_y1"]) + 25, 0, f(50), M["neigh"], "neighbours")

# ================= LIGHTS =================
def light(name, kind, loc, energy, color=(1, 1, 1), size=1.0, rot=None, c="lights"):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA': ld.size = size
    if kind == 'SPOT': ld.spot_size = math.radians(60); ld.spot_blend = 0.6
    if kind == 'POINT': ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld); o.location = loc
    if rot: o.rotation_euler = rot
    coll(c).objects.link(o); return o
light("dome_glow", 'POINT', (DCX, YC + 2, DANCE + 9), 6000, (1.0, 0.10, 0.02), 2.0)   # the deep red wash of most photos
light("dome_floor", 'POINT', (DCX, YC + 3, DANCE + 2.5), 1800, (1.0, 0.25, 0.08), 1.0)
GELS = dict(red=(1.0, 0.04, 0.02), amber=(1.0, 0.38, 0.04), magenta=(1.0, 0.04, 0.42), blue=(0.10, 0.22, 1.0),
            yellow=(1.0, 0.66, 0.08), violet=(0.45, 0.08, 1.0))     # theatre gels; colours read off the photos (I)
def aim(o, target):
    o.rotation_euler = Vector((0, 0, -1)).rotation_difference((Vector(target) - o.location).normalized()).to_euler()
for k in range(8):                                   # each rim light bank throws a beam up across the dome
    a = 2 * math.pi * (k + 0.5) / 8; rr = R - f(2.5)
    sp = light(f"bank_beam_{k}", 'SPOT', (DCX + rr * math.cos(a), YC + rr * math.sin(a), DANCE + f(15)), 30000, GELS[("red", "amber", "magenta", "amber")[k % 4]])
    sp.data.spot_size = math.radians(12); sp.data.spot_blend = 0.25
    aim(sp, (DCX - 0.3 * rr * math.cos(a), YC - 0.3 * rr * math.sin(a), DANCE + R * 0.85))
for k in range(12):                                  # saucer lamps throwing coloured beams up into the dome
    a = 2 * math.pi * k / 12 + 0.3
    sp = light(f"saucer_beam_{k}", 'SPOT', (DCX + RS * math.cos(a), YC + RS * math.sin(a), RING2 + 0.5), 20000, GELS[("blue", "magenta", "yellow", "red", "violet", "amber")[k % 6]])
    sp.data.spot_size = math.radians(8); sp.data.spot_blend = 0.2
    aim(sp, (DCX + 1.8 * RS * math.cos(a), YC + 1.8 * RS * math.sin(a), DANCE + R * 0.75))
light("lounge_light", 'POINT', (DCX, YC + 6, LOUNGE + 4), 500, (1.0, 0.12, 0.05), 2.0)
light("curtain_wash", 'AREA', (X_P - f(12), YC + 3, f(22)), 2500, (1.0, 0.45, 0.6), 6.0, rot=(0, math.radians(-90), 0))
for k, (px, py) in enumerate([(DCX + 4, YC + 4), (DCX - 3, YC - 4), (DCX + 9, YC - 2), (DCX - 9, YC + 2), (DCX + 14, YC + 6), (DCX - 2, YC + 9), (DCX + 6, YC - 9)]):
    sp = light(f"pin_spot_{k}", 'SPOT', (px, py, DANCE - 1.0), 6000, GELS[("magenta", "red", "violet", "red", "magenta", "violet", "red")[k]])
    sp.data.spot_size = math.radians(9); sp.data.spot_blend = 0.2
random.seed(33)
for k in range(14):                                  # beams raking across the lounge, below the ducts
    sx = DCX + R - k * f(7); sy = YC + (1 if k % 2 else -1) * f(32)
    sp = light(f"lounge_beam_{k}", 'SPOT', (sx, sy, LOUNGE + f(11)), 60000, GELS[("red", "violet", "magenta", "red", "violet", "magenta", "blue")[k % 7]])
    sp.data.spot_size = math.radians(6); sp.data.spot_blend = 0.15
    aim(sp, (sx + random.uniform(f(4), f(20)), YC - (sy - YC) * 0.5, LOUNGE))
for k in range(18):                                  # thin beams off the mirror ball
    d = Vector((random.uniform(-1, 1), random.uniform(0, 1), random.uniform(-0.9, 0.3))).normalized()
    sp = light(f"ball_beam_{k}", 'SPOT', BALL + d * 0.7, 2500, SPOT_COLS[("white", "pink", "blue")[k % 3]])
    sp.data.spot_size = math.radians(1.5); sp.data.spot_blend = 0.1
    aim(sp, BALL + d * 10)
sp = light("ball_key", 'SPOT', (DCX + R * 0.6, YC + 3, DANCE + f(20)), 3000, (1.0, 0.8, 0.9))
sp.data.spot_size = math.radians(4); aim(sp, BALL)
light("bar_light", 'POINT', (X_P - f(14), YC + 4, f(D["stage_floor"]) + 4), 3000, (1.0, 0.06, 0.25), 2.0)
light("under_deck", 'POINT', (DCX - 6, YC + 8, DANCE - 3), 2500, (1.0, 0.3, 0.5), 1.0)
light("house_light", 'POINT', ((X_E + X_P) / 2, YC + 6, CORN - 4), 3500, (1.0, 0.08, 0.04), 4.0)   # no white house light: a dim red spill
light("balcony_light", 'POINT', (X_E - 6, YC + 6, f(48)), 1000, (0.6, 0.05, 0.5), 2.0)
light("pros_light", 'POINT', (X_P + 4, YC + 4, f(30)), 1200, (1.0, 0.3, 0.05), 2.0)
light("lobby_light", 'POINT', ((X_E + FD) / 2, (LY0 + LY1) / 2 + 1, 3), 900, (0.9, 0.06, 0.35), 1.5)
light("front_lobby_light", 'POINT', (FD / 2, (LY0 + LY1) / 2, 3), 1200, (0.5, 0.08, 1.0), 1.5)
light("entry_wash", 'AREA', (3.0, (LY0 + LY1) / 2, 0.4), 250, (0.75, 0.6, 1.0), 6.0, rot=(math.radians(-60), 0, math.radians(90)))
for k, y in enumerate((-2, 9, 22, 34)):
    for xx in (3.6,):
        box(f"lamp_pole_{k}", xx - 0.06, xx + 0.06, y - 0.06, y + 0.06, 0, 5.8, M["steel"], "site")
        light(f"street_lamp_{k}", 'POINT', (xx - 0.4, y, 5.6), 900, (1.0, 0.72, 0.42), 0.3)
hz = bpy.data.materials.new("haze"); hz.use_nodes = True; nt = hz.node_tree
for n in list(nt.nodes):
    if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
pv = nt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = 0.07; pv.inputs["Anisotropy"].default_value = 0.35
nt.links.new(pv.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
box("haze_N", X_P, X_E, YC, Y1, LOUNGE, f(D["cornice"]), hz, "lights")
box("haze_S", X_P, X_E, Y0, YC, LOUNGE, f(D["cornice"]), hz, "lights", south=True)
moon = light("sky_sun", 'SUN', (0, 0, 50), 0.35, (0.7, 0.78, 1.0), rot=(math.radians(50), math.radians(-25), math.radians(-60)))
moon.data.angle = math.radians(3)

world = bpy.data.worlds.new("dusk"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
sky = world.node_tree.nodes.new("ShaderNodeTexSky")
try:
    sky.sky_type = 'MULTIPLE_SCATTERING'
except Exception:
    try: sky.sky_type = 'NISHITA'
    except Exception: pass
try:
    sky.sun_elevation = math.radians(-3.5); sky.sun_rotation = math.radians(250)
except Exception: pass
world.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.6

# ================= RENDER SETUP =================
scene.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = 'GPU'
except Exception as ex:
    print("GPU setup failed:", ex)
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.render.resolution_x, scene.render.resolution_y = map(int, RES.split("x"))
scene.render.image_settings.file_format = 'PNG'
try: scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Punchy'
except Exception: pass

cam_data = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_data); scene.collection.objects.link(cam); scene.camera = cam
def aim(loc, target, lens):
    cam.location = loc; cam_data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

VIEWDEF = {
    "section": dict(loc=(-44, -34, 15), target=(-44, YC + 3, 8.5), lens=17, hide_south=True, exposure=0.9),
    "street": dict(loc=(24, -3.5, 1.65), target=(0, 10.5, 8.5), lens=22, hide_south=False, exposure=0.0),
    "dome": dict(loc=(DCX + 6.5, YC + 6.5, DANCE + 1.7), target=(DCX - 1, YC - 1, DANCE + 6.2), lens=16, hide_south=False, exposure=0.3),
    "lounge": dict(loc=(DCX + R + 9, YC + 1.0, LOUNGE + 1.7), target=(DCX - 8, YC + 1, LOUNGE + 3.2), lens=16, hide_south=False, exposure=0.4),
    "bar": dict(loc=(XS + 1.2, YC + 0.4, GM + 1.7), target=(X_P - f(9), YC - 0.5, f(D["stage_floor"]) + 1.2), lens=16, hide_south=False, exposure=0.5),
    # the lit still for the web walk-in: same camera as its "Under the dome" stop, vertical 24 mm sensor
    "lit": dict(loc=(DCX + 6, YC - 3, DANCE + 1.7), target=(DCX - R + 2, YC, DANCE + 4), lens=15, hide_south=False, exposure=-1.2, vsensor=True),
    "aerial": dict(loc=(30, -55, 70), target=(-44, 16, 4), lens=30, hide_south=True, exposure=0.4),
}
for o in SOUTH + ACROSS_6TH: o["south"] = 1          # carried into the glTF as extras, for the web section toggle
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "saint.blend"))
for v in VIEWS:
    if v not in VIEWDEF: continue
    d = VIEWDEF[v]
    for o in SOUTH: o.hide_render = d["hide_south"]
    for o in ACROSS_6TH: o.hide_render = d["hide_south"]
    hide_roofs = v == "aerial"
    for o in bpy.data.objects:
        if any(k in o.name for k in ("aud_roof", "fly_roof", "aud_ceiling", "ceiling_dome", "truss_", "front_roof", "lobby_passage_roof")):
            if hide_roofs: o.hide_render = True
            elif o not in SOUTH or not d["hide_south"]: o.hide_render = False
    aim(d["loc"], d["target"], d["lens"])
    if d.get("vsensor"): cam_data.sensor_fit = 'VERTICAL'; cam_data.sensor_height = 24.0
    else: cam_data.sensor_fit = 'AUTO'; cam_data.sensor_width = 36.0
    scene.view_settings.exposure = d["exposure"]
    scene.render.filepath = os.path.join(OUT, f"saint-{v}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", v)
