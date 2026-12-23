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
DANCE = f(8.0)                              # dance floor above the street (I: testimony + rake)
LOUNGE = DANCE - f(21.3)                    # T80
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
    alu=principled("dome_perforated_aluminium", (0.80, 0.82, 0.86), 0.35, 1.0, alpha=0.28),
    strut=principled("dome_frame", (0.12, 0.12, 0.13), 0.4, 0.8),
    dance=principled("dance_floor", (0.05, 0.045, 0.05), 0.12, 0.2),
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
    lamp=principled("lamp", (1, 1, 1), 0.5, emit=(1.0, 0.75, 0.45), emit_strength=40.0),
    neon_red=principled("red_line", (1, 0.1, 0.1), 0.5, emit=(1.0, 0.08, 0.1), emit_strength=20.0),
    coffin=principled("coffin_cabinet", (0.03, 0.03, 0.035), 0.6),
    sidewalk=noisy("sidewalk", (0.38, 0.37, 0.35), 0.85, 4.0, 0.1),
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
# old orchestra floor (raked; W25/KM), with the Saint's lounge pit dug below it under the dome
pit_e, pit_w = DCX + R + f(30), DCX - R - f(8)
rake = lambda x_ft: D["orch_front"] + (D["orch_front"] * -1) * min(1, max(0, (237.0 - x_ft) / (237.0 - D["orch_rear_x"])))
def floor_strip(name, xa_ft, xb_ft):
    pts = [(W(xa_ft), f(rake(xa_ft))), (W(xb_ft), f(rake(xb_ft))), (W(xb_ft), f(rake(xb_ft)) - 0.4), (W(xa_ft), f(rake(xa_ft)) - 0.4)]
    return split_south(prism_xz(name, pts, Y0, Y1, M["concrete"]))
floor_strip("orchestra_floor_east", D["east_wall"], -pit_e / FT)
floor_strip("orchestra_floor_west", -pit_w / FT, D["proscenium"])
split_south(box("lounge_floor", pit_w, pit_e, Y0, Y1, LOUNGE - 0.3, LOUNGE, M["lounge"]))
for xx in (pit_w, pit_e):
    split_south(box(f"lounge_pit_wall_{xx:.0f}", xx - 0.2, xx + 0.2, Y0, Y1, LOUNGE, f(rake(-xx / FT)), M["concrete"]))
# lounge platforms at +2.5 and +4.5 ft (T80), sizes placeholders
split_south(box("lounge_platform_1", DCX - f(24), DCX + f(24), YC - f(16), YC + f(16), LOUNGE, LOUNGE + f(2.5), M["lounge"]))
split_south(box("lounge_platform_2", DCX - f(14), DCX + f(14), YC - f(10), YC + f(10), LOUNGE + f(2.5), LOUNGE + f(4.5), M["lounge"]))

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

# ================= THE DOME (T80; corroborated 76 ft x 38 ft) =================
def hemisphere(name, radius, sub, mat, c="saint"):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=radius)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX, YC, DANCE))
    return obj_from_bm(name, bm, mat, c)
skin = hemisphere("dome_skin", R, 3, M["alu"]); split_south(skin, fill=False)
frame_o = hemisphere("dome_frame", R + 0.02, 3, M["strut"])
wf = frame_o.modifiers.new("struts", 'WIREFRAME'); wf.thickness = 0.09; wf.use_replace = True
bpy.context.view_layer.objects.active = frame_o
split_south(frame_o, fill=False)
for o in (skin, frame_o):
    for mod in o.modifiers: pass
# deck, steel table over the lounge (column positions are placeholders), tiers, skirt
split_south(box("platform_deck", DCX - R, DCX + R, YC - R, YC + R, DANCE - 0.5, DANCE, M["steel"], "saint"))
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=f(32.4), radius2=f(32.4), depth=0.05)
bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX, YC, DANCE + 0.03))
split_south(obj_from_bm("dance_floor", bm, M["dance"], "saint"))
for k in range(3):   # stepped perimeter seating, 5.5 ft deep (T80); bass built in (TES)
    r0 = f(32.4) + (R - f(32.4)) * k / 3
    annulus(f"tier_{k}", DCX, YC, r0, R - 0.05, DANCE, DANCE + f(1.4) * (k + 1), M["seat"])
for k in range(20):
    a = 2 * math.pi * k / 20; r = R * 0.9
    box(f"platform_column_{k}", DCX + r * math.cos(a) - 0.18, DCX + r * math.cos(a) + 0.18, YC + r * math.sin(a) - 0.18, YC + r * math.sin(a) + 0.18, LOUNGE, DANCE - 0.5, M["steel"], "saint", south=(r * math.sin(a) < 0))
for k in range(8):   # red light lines on the frame: scenery after the 2020 tour
    a = 2 * math.pi * k / 8 + 0.2; r = R * 0.9
    box(f"red_line_{k}", DCX + r * math.cos(a) - 0.03, DCX + r * math.cos(a) + 0.03, YC + r * math.sin(a) - 0.03, YC + r * math.sin(a) + 0.03, LOUNGE + 1.0, DANCE - 1.0, M["neon_red"], "saint", south=(r * math.sin(a) < 0))
# catwalk ring outside the dome at +23.6 ft (T80)
annulus("catwalk", DCX, YC, R + 1.2, R + 2.4, DANCE + f(23.6) - 0.08, DANCE + f(23.6), M["steel"])
annulus("catwalk_rail", DCX, YC, R + 2.35, R + 2.4, DANCE + f(23.6), DANCE + f(23.6) + 1.0, M["steel"])
# coffin cabinets ringing the outside of the dome (TES: 12-14 ft x 2 ft; count and positions unknown)
for k in range(16):
    a = 2 * math.pi * (k + 0.5) / 16; r = R + 0.9
    o = box(f"coffin_{k}", -0.3, 0.3, -f(6.5), f(6.5), 0, f(2.0), M["coffin"], "saint")
    o.location = (DCX + r * math.cos(a), YC + r * math.sin(a), SURROUND + 0.05); o.rotation_euler[2] = a
    if r * math.sin(a) < 0: SOUTH.append(o)
# projector tower: star machine on a mast, light ring on truss arms (T80 form; sizes placeholders)
box("tower_mast", DCX - 0.18, DCX + 0.18, YC - 0.18, YC + 0.18, LOUNGE, DANCE + 4.9, M["steel"], "saint")
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=64, radius1=3.0, radius2=3.0, depth=0.18)
bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX, YC, DANCE + 4.9))
bm.free(); annulus("tower_light_ring", DCX, YC, 2.9, 3.05, DANCE + 4.8, DANCE + 4.98, M["gold"], south_split=False)
for k in range(8):
    a = 2 * math.pi * k / 8
    o = box(f"tower_arm_{k}", 0, 3.0, -0.05, 0.05, -0.05, 0.05, M["steel"], "saint"); o.location = (DCX, YC, DANCE + 4.9); o.rotation_euler[2] = a
for k in range(36):
    a = 2 * math.pi * k / 36
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.12, radius2=0.08, depth=0.3)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX + 3.0 * math.cos(a), YC + 3.0 * math.sin(a), DANCE + 5.15))
    obj_from_bm(f"tower_fixture_{k}", bm, M["lamp"] if k % 3 == 0 else M["steel"], "saint")
box("tower_upper", DCX - 0.1, DCX + 0.1, YC - 0.1, YC + 0.1, DANCE + 4.9, DANCE + 6.4, M["steel"], "saint")
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.65)
bmesh.ops.translate(bm, verts=bm.verts, vec=(DCX, YC, DANCE + 7.0))
obj_from_bm("star_machine", bm, principled("star_machine", (0.8, 0.8, 0.85), 0.1, 1.0), "saint")
# stars on the inside of the dome (scenery: the planetarium's projection)
import random
random.seed(7)
bm = bmesh.new()
for k in range(900):
    u, v = random.random() * 2 * math.pi, math.asin(0.1 + 0.9 * random.random())
    p = Vector((DCX + 0.97 * R * math.cos(v) * math.cos(u), YC + 0.97 * R * math.cos(v) * math.sin(u), DANCE + 0.97 * R * math.sin(v)))
    if p.y < YC: continue
    r2 = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.035)
    bmesh.ops.translate(bm, verts=r2["verts"], vec=p)
obj_from_bm("stars", bm, M["star"], "saint")
# double stair from the lounge to the dance floor (T80: through a mezzanine landing); position placeholder
for side in (-1, 1):
    steps = 26
    for k in range(steps):
        x = DCX + R + f(2) + (steps - k) * 0.28
        z = LOUNGE + (DANCE - LOUNGE) * (k + 1) / steps
        box(f"stair_{side}_{k}", x - 0.28, x, YC + side * f(6) - f(2.6), YC + side * f(6) + f(2.6), LOUNGE + (DANCE - LOUNGE) * k / steps, z, M["steel"], "saint", south=(side < 0))

# ================= THE SECOND AVENUE BUILDINGS =================
LY0, LY1 = f(D["lobby_y0"]), f(D["lobby_y1"])
FD = W(D["lobby_front_depth"])
FR = S["front"]
lv = FR["levels"]
# lobby passage (one storey) from the front block to the auditorium
split_south(box("lobby_passage_roof", X_E + T, FD, LY0 - 0.3, LY1 + 0.3, f(D["lobby_passage_h"]), f(D["lobby_passage_h"]) + 0.4, M["roof"]))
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
light("dome_glow", 'POINT', (DCX, YC + 2, DANCE + 9), 9000, (0.6, 0.45, 1.0), 2.0)
light("dome_floor", 'POINT', (DCX, YC + 3, DANCE + 2.5), 2500, (1.0, 0.3, 0.6), 1.0)
light("lounge_light", 'POINT', (DCX, YC + 2, LOUNGE + 3), 5000, (1.0, 0.6, 0.35), 2.0)
light("house_light", 'POINT', ((X_E + X_P) / 2, YC + 6, CORN - 4), 14000, (1.0, 0.85, 0.65), 4.0)
light("balcony_light", 'POINT', (X_E - 6, YC + 6, f(48)), 2500, (1.0, 0.8, 0.6), 2.0)
light("pros_light", 'POINT', (X_P + 4, YC + 4, f(30)), 2500, (1.0, 0.7, 0.4), 2.0)
light("lobby_light", 'POINT', ((X_E + FD) / 2, (LY0 + LY1) / 2 + 1, 3), 1500, (1.0, 0.75, 0.5), 1.5)
light("front_lobby_light", 'POINT', (FD / 2, (LY0 + LY1) / 2, 3), 1200, (1.0, 0.75, 0.5), 1.5)
light("entry_wash", 'AREA', (3.0, (LY0 + LY1) / 2, 0.4), 250, (0.75, 0.6, 1.0), 6.0, rot=(math.radians(-60), 0, math.radians(90)))
for k, y in enumerate((-2, 9, 22, 34)):
    for xx in (3.6,):
        box(f"lamp_pole_{k}", xx - 0.06, xx + 0.06, y - 0.06, y + 0.06, 0, 5.8, M["steel"], "site")
        light(f"street_lamp_{k}", 'POINT', (xx - 0.4, y, 5.6), 900, (1.0, 0.72, 0.42), 0.3)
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
try: scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass

cam_data = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_data); scene.collection.objects.link(cam); scene.camera = cam
def aim(loc, target, lens):
    cam.location = loc; cam_data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

VIEWDEF = {
    "section": dict(loc=(-44, -33, 14), target=(-44, YC + 3, 7.5), lens=17, hide_south=True, exposure=0.9),
    "street": dict(loc=(24, -3.5, 1.65), target=(0, 10.5, 8.5), lens=22, hide_south=False, exposure=0.0),
    "dome": dict(loc=(DCX + 6.5, YC + 6.5, DANCE + 1.7), target=(DCX - 1, YC - 1, DANCE + 6.2), lens=16, hide_south=False, exposure=0.3),
    "lounge": dict(loc=(DCX + R + 5, YC + 9, LOUNGE + 1.7), target=(DCX, YC, DANCE + 3), lens=16, hide_south=False, exposure=0.4),
    "aerial": dict(loc=(30, -55, 70), target=(-44, 16, 4), lens=30, hide_south=True, exposure=0.4),
}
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
    scene.view_settings.exposure = d["exposure"]
    scene.render.filepath = os.path.join(OUT, f"saint-{v}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", v)
