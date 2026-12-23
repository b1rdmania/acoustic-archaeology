"""Export the Blender model of The Saint to glTF for the web viewer.

Run:  Blender -b exports/saint-1980/saint.blend --python tools/saint_glb.py
Writes viewer/saint-model.glb. Curves (ducts, the front) are converted to meshes and modifiers applied.
Objects cut away for the section view carry extras {"south": 1}. Lights and the camera are left out:
the viewer lights the scene itself.
"""
import bpy, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "viewer", "saint-model.glb")

# drop the far ground: the viewer draws its own
for o in list(bpy.data.objects):
    if o.name.startswith(("street_asphalt", "ground_", "earth", "haze_")) or o.type in ('LIGHT', 'CAMERA'):
        bpy.data.objects.remove(o, do_unlink=True)

# curves to meshes
bpy.ops.object.select_all(action='DESELECT')
curves = [o for o in bpy.data.objects if o.type == 'CURVE']
for o in curves:
    o.hide_set(False); o.select_set(True)
if curves:
    bpy.context.view_layer.objects.active = curves[0]
    bpy.ops.object.convert(target='MESH')

for o in bpy.data.objects:
    o.hide_render = False
    o.hide_set(False)

bpy.ops.export_scene.gltf(
    filepath=OUT, export_format='GLB', export_apply=True, export_extras=True,
    export_lights=False, export_cameras=False, export_yup=True,
)
print("WROTE", OUT, os.path.getsize(OUT))
