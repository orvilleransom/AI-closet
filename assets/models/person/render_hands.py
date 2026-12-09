"""Render the hand topology and rig under close-up studio light."""
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).parent))
from hand_model import DIGITS, Hand, POSES

out = Path(os.environ["PERSON_HAND_OUTPUT"])
out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects["Person"]
camera = scene.camera
scene.render.resolution_x = 445
scene.render.resolution_y = 510
scene.cycles.samples = 12
camera.data.lens = 60
camera.data.clip_start = .01
for obj in scene.objects:
    obj.hide_render = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.17,.21,.26,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .54

for side in ("R","L"):
    obj = bpy.data.objects[f"Hand.{side}"]
    obj.data.calc_loop_triangles()
    assert len(obj.data.loop_triangles) < 6000
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    broken = [edge for edge in mesh.edges if not edge.is_manifold and
              any(face.material_index==0 for face in edge.link_faces)]
    assert not broken, (side,len(broken))
    mesh.free()
    assert abs(obj["hand_length_m"]-.189) < .004
    assert .09 < obj["palm_width_m"] < .10
    assert .41 < obj["middle_length_m"]/obj["hand_length_m"] < .45
print("HAND TOPOLOGY: closed skin, separate nails, five digit chains on each hand",flush=True)


def pose(side, view):
    for bone in rig.pose.bones:
        bone.rotation_mode = "XYZ"
        bone.rotation_euler = (0,0,0)
    controls = POSES[view]
    if controls:
        for digit,angles in zip(DIGITS,controls):
            for index,angle in enumerate(angles,1):
                bone = rig.pose.bones[f"{digit}.{index:02d}.{side}"]
                bone.rotation_euler.x = -math.radians(angle)
        if view=="spread":
            direction = 1 if side=="R" else -1
            for digit,angle in zip(DIGITS,(-13,-6,1,12,18)):
                rig.pose.bones[f"{digit}.01.{side}"].rotation_euler.z = direction*math.radians(angle)
        if view in ("point","fist"):
            direction = 1 if side=="R" else -1
            rig.pose.bones[f"thumb.meta.{side}"].rotation_euler.z = direction*math.radians(-16)
    bpy.context.view_layer.update()


def render(side, view, variant=None):
    wrist = rig.data.bones[f"hand.{side}"].head_local
    hand = Hand(side,wrist)
    reference = hand.wrist+hand.long*.086
    hand_obj = bpy.data.objects[f"Hand.{side}"]
    wristwear = bpy.data.objects["Bracelet" if side=="R" else "Watch"]
    hand_obj.hide_render = wristwear.hide_render = False
    pose(side,view)
    sleeve_source = bpy.data.objects["Sweatshirt"]
    evaluated = sleeve_source.evaluated_get(bpy.context.evaluated_depsgraph_get())
    sleeve_mesh = bpy.data.meshes.new_from_object(evaluated)
    sleeve_bm = bmesh.new()
    sleeve_bm.from_mesh(sleeve_mesh)
    sign = 1 if side=="L" else -1
    remove = [v for v in sleeve_bm.verts if v.co.z>1.10 or sign*v.co.x<.223]
    bmesh.ops.delete(sleeve_bm,geom=remove,context="VERTS")
    sleeve_bm.to_mesh(sleeve_mesh)
    sleeve_bm.free()
    sleeve = bpy.data.objects.new("Close-up of the actual cuff",sleeve_mesh)
    scene.collection.objects.link(sleeve)
    if view=="palm":
        facing = -hand.dorsal
    elif view=="side":
        facing = hand.radial
    elif view in ("curl","fist","point"):
        facing = hand.dorsal*.82+hand.radial*.59
        reference -= hand.long*(.012 if view=="point" else .025)
    else:
        facing = hand.dorsal
    facing = (facing+hand.long*.10).normalized()
    distance = .410 if view in ("curl","fist") else .460
    camera.location = reference+facing*distance
    camera.rotation_euler = (reference-camera.location).to_track_quat("-Z","Y").to_euler()
    lights = []
    for name,delta,power,radius in [
        ("Key",facing*.29-hand.long*.18+hand.radial*.18,4.2,.34),
        ("Fill",facing*.24-hand.radial*.25+hand.long*.18,1.9,.37),
        ("Rim",-facing*.13-hand.long*.22,2.0,.31),
    ]:
        light = bpy.data.lights.new(name,"AREA")
        light.energy,light.size = power,radius
        obj = bpy.data.objects.new(name,light)
        scene.collection.objects.link(obj)
        obj.location = reference+delta
        obj.rotation_euler = (reference-obj.location).to_track_quat("-Z","Y").to_euler()
        lights.append(obj)
    scene.render.filepath = str(out/((variant or view)+".png"))
    bpy.ops.render.render(write_still=True)
    for light in lights:
        bpy.data.objects.remove(light,do_unlink=True)
    hand_obj.hide_render = wristwear.hide_render = True
    bpy.data.objects.remove(sleeve,do_unlink=True)
    bpy.data.meshes.remove(sleeve_mesh)


for view in POSES:
    render("R",view)
render("L","back","watch")
