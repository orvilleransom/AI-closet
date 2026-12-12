"""Detect rest-pose body skin protruding through dressed interior regions."""
import bpy
from mathutils import Vector

body = bpy.data.objects["Body"]
occlusions = []
for garment, bounds in [
    ("Trousers", (36, 65, 195)),
    ("Sweatshirt", (101, 147, 349)),
]:
    low, high, lateral_mm = bounds
    cloth = bpy.data.objects[garment]
    for z_cm in range(low, high):
        z = z_cm/100
        for x_mm in range(-lateral_mm, lateral_mm+1, 3):
            x = x_mm/1000
            for side in (-1, 1):
                origin, direction = Vector((x, side, z)), Vector((0,-side,0))
                skin_hit, skin, _, _ = body.ray_cast(origin, direction)
                cloth_hit, wear, _, _ = cloth.ray_cast(origin, direction)
                if skin_hit and (not cloth_hit or side*(skin.y-wear.y) > .0007):
                    occlusions.append((garment,x,z,side))
print("VISIBLE SKIN IN COVERED REGIONS:", len(occlusions), occlusions[:20])
if occlusions:
    raise SystemExit(2)
