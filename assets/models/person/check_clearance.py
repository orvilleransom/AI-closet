import bpy
from mathutils import Vector


body = bpy.data.objects["Body"]
cloth = bpy.data.objects["Trousers"]
occlusions = []
for z_int in range(36, 65):
    z = z_int / 100
    for xi in range(-195, 196, 3):
        x = xi / 1000
        for side in (-1, 1):
            start, direction = Vector((x, side, z)), Vector((0,-side,0))
            skin_hit, skin, _, _ = body.ray_cast(start, direction)
            cloth_hit, wear, _, _ = cloth.ray_cast(start, direction)
            if skin_hit and (not cloth_hit or side*(skin.y-wear.y) > .0003):
                occlusions.append((x,z,side,round(side*(skin.y-wear.y),5) if cloth_hit else None))
print("VISIBLE SKIN IN KNEE REGION:", len(occlusions), occlusions[:20])
if occlusions:
    raise SystemExit(2)
