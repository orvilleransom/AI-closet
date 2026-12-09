"""Build and export the fitted avatar in metres. Run with Blender 4.2 in background."""
import math
import os
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

OUT = Path(os.environ.get("PERSON_OUTPUT", Path(__file__).parent))
OUT.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1
asset = bpy.data.collections.new("Person • interchangeable wardrobe")
scene.collection.children.link(asset)
parts = []


def material(name, rgb, roughness, metal=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    if name.startswith(("Sweatshirt", "Trousers")):
        shader.inputs["Specular IOR Level"].default_value = .19
    mat.diffuse_color = (*rgb, 1)
    return mat


skin = material("Skin • warm neutral", (.285, .154, .087), .53)
hair = material("Hair • dark brown", (.023, .012, .007), .58)
cotton = material("Sweatshirt • washed black fleece", (.016, .0165, .019), .87)
rib = material("Sweatshirt • rib knit", (.010, .0106, .012), .89)
twill = material("Trousers • black woven twill", (.0069, .0065, .0070), .94)
leather = material("Sneakers • warm white leather", (.86, .845, .79), .58)
rubber = material("Sneakers • cream rubber", (.58, .565, .52), .80)
lace = material("Sneakers • cotton laces", (.91, .89, .85), .78)
welt = material("Sneakers • seam and eyelets", (.57, .55, .50), .83)
gold = material("Bracelet • warm gold", (.66, .36, .09), .28, .87)
steel = material("Watch • black anodized case", (.035, .038, .041), .34, .68)
glass = material("Watch • dark face", (.011, .018, .028), .20, .25)
band = material("Watch • charcoal band", (.024, .025, .027), .78)
pocket_shadow = material("Trousers • pocket lining", (.0022,.0022,.0025), .92)


def micro_surface(mat, size, roughness, strength, distance, subsurface=0):
    nodes = mat.node_tree.nodes
    shader = nodes["Principled BSDF"]
    coords = nodes.new("ShaderNodeTexCoord")
    texture = nodes.new("ShaderNodeTexNoise")
    texture.inputs["Scale"].default_value = size
    mat.node_tree.links.new(coords.outputs["Object"], texture.inputs["Vector"])
    remap = nodes.new("ShaderNodeMapRange")
    remap.inputs["To Min"].default_value, remap.inputs["To Max"].default_value = roughness
    mat.node_tree.links.new(texture.outputs["Fac"], remap.inputs["Value"])
    mat.node_tree.links.new(remap.outputs["Result"], shader.inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    mat.node_tree.links.new(texture.outputs["Fac"], bump.inputs["Height"])
    mat.node_tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    shader.inputs["Subsurface Weight"].default_value = subsurface
    shader.inputs["Subsurface Scale"].default_value = .012


def vertex_tint(obj, mat, name, colour_at):
    nodes = mat.node_tree.nodes
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = name
    mat.node_tree.links.new(attr.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    colours = obj.data.color_attributes.new(name=name, type="FLOAT_COLOR", domain="POINT")
    obj.data.color_attributes.active_color = colours
    for vertex in obj.data.vertices:
        colours.data[vertex.index].color = colour_at(*vertex.co)


micro_surface(skin, 480, (.45,.62), .14, .00028, .10)
micro_surface(cotton, 350, (.76,.94), .28, .0006)
micro_surface(rib, 450, (.78,.96), .25, .00048)
micro_surface(leather, 280, (.50,.66), .18, .00025)


def register(obj, mat):
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    asset.objects.link(obj)
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def rings(name, profile, mat, sides=28, plane=None, crease=0):
    """Sample elliptical contours with controlled asymmetry for drape."""
    vertices = []
    faces = []
    for row, (centre, rx, ry) in enumerate(profile):
        cx, cy, cz = centre
        for col in range(sides):
            t = col * math.tau / sides
            shape = 1 + crease * (math.sin(t * 3 + row * .65) + .5 * math.sin(t * 7 - row))
            if name in {"Sweatshirt torso", "Fleece sleeve", "Tapered trouser leg"}:
                shape += .55*crease*math.sin(row*1.36+t*3.1)
            angle_x, angle_y = math.cos(t), math.sin(t)
            if name == "Cupsole":
                angle_x = math.copysign(abs(angle_x)**.57, angle_x)
                angle_y = math.copysign(abs(angle_y)**.57, angle_y)
            u, v = rx * angle_x * shape, ry * angle_y * shape
            if plane is None:
                vertices.append((cx + u, cy + v, cz))
            else:
                pt = Vector(centre) + plane[0] * u + plane[1] * v
                vertices.append(tuple(pt))
    for row in range(len(profile) - 1):
        for col in range(sides):
            a, b = row * sides + col, row * sides + (col + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces.append(tuple(reversed(range(sides))))
    faces.append(tuple(range(len(vertices) - sides, len(vertices))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return register(obj, mat)


def profile(rows):
    return [((0, y, z), w, d) for z, y, w, d in rows]


def ellipsoid(name, centre, scale, mat, resolution=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=resolution, ring_count=max(8, resolution // 2), location=centre)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return register(obj, mat)


def tube(name, points, radius, mat, cyclic=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 2
    data.bevel_depth = radius
    data.bevel_resolution = 1
    data.use_fill_caps = True
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, xyz in zip(spline.points, points):
        point.co = (*xyz, 1)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.object
    if mat is rib:
        for vertex in obj.data.vertices:
            vertex.co.z += .001 * math.sin(vertex.co.x * 56)
    return register(obj, mat)


def join(name, members):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in members:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = members[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.name = name
    return obj


def unite(name, members, voxel, ratio):
    obj = join(name, members)
    obj.data.remesh_voxel_size = voxel
    bpy.ops.object.voxel_remesh()
    for kind, settings in [("SMOOTH", {"factor": .70, "iterations": 5}), ("DECIMATE", {"ratio": ratio})]:
        mod = obj.modifiers.new(kind.title(), kind)
        for attr, val in settings.items():
            setattr(mod, attr, val)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


HIPS = (0, .012, .91)
SPINE = (0, .006, 1.11)
CHEST = (0, .009, 1.34)
NECK = (0, .014, 1.515)
SIDES = [(1, "L"), (-1, "R")]
bones = {"root": ((0, 0, 0), (0, 0, .13), None),
         "pelvis": (HIPS, SPINE, "root"),
         "spine": (SPINE, CHEST, "pelvis"),
         "chest": (CHEST, NECK, "spine"),
         "neck": (NECK, (0, -.004, 1.594), "chest"),
         "head": ((0, -.004, 1.594), (0, .018, 1.775), "neck")}
def arm_offset(z):
    """Spread the upper arm, then carry the hand away from the hip and forward."""
    distal = min(1, max(0, (1.44-z)/.48))
    return (.057*distal, -.034*distal**1.65)


def arm_shift_point(point):
    x,y,z = point
    lateral, forward = arm_offset(z)
    return (x+math.copysign(lateral,x), y+forward, z)


def shift_arm(obj):
    for vertex in obj.data.vertices:
        vertex.co = arm_shift_point(vertex.co)
    return obj


for sign, side in SIDES:
    shoulder = (sign * .190, .011, 1.45)
    elbow = (sign * .238, .010, 1.19)
    wrist = (sign * .255, -.012, .964)
    fingers = (sign * .257, -.023, .858)
    shoulder, elbow, wrist, fingers = map(arm_shift_point, (shoulder, elbow, wrist, fingers))
    thigh = (sign * .107, .013, .911)
    knee = (sign * .115, -.017, .505)
    ankle = (sign * .125, .012, .092)
    toe = (sign * .143, -.153, .042)
    bones.update({
        "clavicle." + side: ((sign * .045, .009, 1.466), shoulder, "chest"),
        "upper_arm." + side: (shoulder, elbow, "clavicle." + side),
        "forearm." + side: (elbow, wrist, "upper_arm." + side),
        "hand." + side: (wrist, fingers, "forearm." + side),
        "thigh." + side: (thigh, knee, "pelvis"),
        "shin." + side: (knee, ankle, "thigh." + side),
        "foot." + side: (ankle, toe, "shin." + side),
    })


def limb(name, side, rows, mat, sides=24, crease=0):
    sign = 1 if side == "L" else -1
    obj = rings(name, [((sign * x, y, z), w, d) for z, x, y, w, d in rows],
                mat, sides=sides, crease=crease)
    if name in {"Arm", "Fleece sleeve", "Knit cuff", "Watch strap"}:
        shift_arm(obj)
    return obj


body = [rings("Anatomical torso", profile([
    (.831, .024, .093, .070), (.866, .024, .145, .096), (.93, .019, .163, .105),
    (1.01, .019, .153, .096), (1.12, .016, .157, .095), (1.24, .011, .175, .106),
    (1.34, .011, .171, .099), (1.416, .013, .153, .081), (1.458, .010, .122, .069),
    (1.487, .010, .067, .055), (1.525, .008, .061, .053), (1.585, .005, .059, .051),
]), skin)]
sweater = [rings("Sweatshirt torso", profile([
    (.949, .016, .161, .107), (.969, .012, .173, .112), (.988, .009, .185, .122),
    (1.047, .012, .183, .113), (1.087, .014, .177, .114), (1.15, .010, .183, .121),
    (1.23, .007, .192, .125), (1.32, .008, .206, .131), (1.40, .011, .216, .123),
    (1.443, .011, .188, .102), (1.469, .008, .146, .079), (1.495, .008, .079, .068),
]), cotton, sides=48, crease=.041)]
pants = [rings("Trousers seat and waistband", profile([
    (.784, .023, .107, .053), (.827, .022, .169, .099), (.888, .020, .182, .110),
    (.941, .018, .180, .111), (.982, .014, .161, .099), (.995, .014, .150, .093),
]), twill, sides=44, crease=.022)]
shoes, hands, trim = [], [], []
for sign, side in SIDES:
    body.extend([
        limb("Arm", side, [(.951,.255,-.011,.021,.023),(1.01,.253,-.003,.025,.025),
                           (1.11,.244,.007,.028,.028),(1.20,.238,.010,.032,.032),
                           (1.30,.221,.010,.035,.035),(1.406,.176,.013,.038,.035),
                           (1.432,.151,.013,.034,.032)], skin),
        limb("Leg", side, [(.058,.126,.009,.027,.028),(.15,.124,.010,.035,.036),
                           (.28,.122,.021,.041,.043),(.40,.118,.014,.049,.043),
                           (.50,.115,-.009,.052,.051),(.64,.111,.012,.061,.065),
                           (.77,.109,.022,.070,.077),(.874,.100,.022,.080,.088),
                           (.923,.095,.012,.068,.075)], skin),
        ellipsoid("Foot", (sign*.135,-.068,.035), (.038,.093,.023), skin),
    ])
    sweater.append(limb("Fleece sleeve", side, [
        (.968,.255,-.011,.034,.033),(.988,.254,-.006,.040,.039),(1.002,.253,-.004,.049,.043),
        (1.016,.251,-.002,.043,.039),(1.032,.250,0,.048,.043),(1.053,.249,.005,.044,.042),
        (1.083,.248,.009,.046,.045),(1.14,.244,.008,.048,.048),
        (1.172,.241,.010,.045,.046),(1.198,.240,.011,.050,.052),
        (1.218,.235,.013,.047,.048),(1.25,.230,.012,.050,.052),(1.29,.222,.012,.055,.054),
        (1.342,.205,.009,.060,.058),(1.393,.193,.012,.061,.061),
        (1.426,.174,.014,.056,.051),(1.452,.157,.017,.054,.048),(1.467,.147,.016,.043,.039),
    ], cotton, sides=32, crease=.055))
    trim.append(limb("Knit cuff", side, [(.955,.256,-.012,.031,.031),(.964,.256,-.012,.033,.033),
                                        (.988,.254,-.007,.036,.036),(.996,.254,-.006,.034,.035)],
                     rib, sides=56, crease=.013))
    pants.append(limb("Tapered trouser leg", side, [
        (.081,.126,.009,.043,.045),(.105,.125,.005,.052,.050),(.121,.124,.012,.046,.044),
        (.148,.124,.008,.049,.048),(.179,.123,.014,.047,.048),(.218,.122,.018,.049,.050),
        (.31,.119,.025,.057,.058),(.403,.116,.013,.061,.058),(.482,.114,-.014,.063,.057),
        (.511,.114,-.008,.061,.063),(.548,.112,.003,.064,.064),(.611,.110,.012,.073,.073),
        (.695,.107,.021,.078,.083),(.769,.102,.021,.085,.092),(.837,.099,.022,.091,.097),
        (.922,.090,.020,.088,.091),
    ], twill, sides=36, crease=.056))
    # A broad palm tapers into four gently flexed fingers in a fan.
    hand = [ellipsoid("Palm", (sign*.255,-.014,.927), (.022,.045,.042), skin)]
    for index, length in enumerate((.056,.064,.061,.051)):
        y = -.048 + index*.023
        radius = .0100 - .00055*index
        root = .918 - .0015*index
        hand.append(rings("Finger", [
            ((sign*.242,y-.009,root-length),radius*.43,radius*.48),
            ((sign*.244,y-.007,root-length+.005),radius*.77,radius*.82),
            ((sign*.251,y-.003,root-length*.66),radius*.83,radius*.83),
            ((sign*.258,y,root-length*.32),radius*.91,radius*.92),
            ((sign*.258,y,root+.006),radius,radius),
        ], skin, sides=14))
    hand.append(rings("Thumb", [
        ((sign*.227,-.071,.882),.005,.006),((sign*.225,-.069,.892),.009,.009),
        ((sign*.230,-.058,.913),.011,.012),((sign*.245,-.042,.944),.012,.014),
    ], skin, sides=16))
    for piece in hand:
        bpy.context.view_layer.objects.active = piece
        bpy.ops.object.select_all(action="DESELECT")
        piece.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        hands.append(shift_arm(piece))

    # Footprint tapers through the instep and broadens around the toe box.
    def shoe_contours(rows):
        return [((sign*.130 - sign*.19*(y+.01), y, z), w, h) for y,z,w,h in rows]
    # y decreases from heel toward toe, making the X/Z ring normal point down the shoe.
    plane = (Vector((1, 0, 0)), Vector((0, 0, 1)))
    shoes.append(rings("Cupsole", shoe_contours([
        (.071,.015,.023,.009),(.059,.015,.043,.013),(.025,.015,.046,.015),
        (-.030,.015,.047,.015),(-.084,.015,.051,.015),(-.142,.016,.055,.016),
        (-.182,.020,.046,.014),(-.201,.024,.029,.012),(-.207,.026,.009,.008),
    ]), rubber, sides=32, plane=plane))
    shoes.append(rings("Suede-lined leather upper", shoe_contours([
        (.063,.046,.025,.022),(.050,.049,.040,.029),(.016,.050,.043,.035),
        (-.025,.049,.045,.041),(-.065,.042,.047,.035),(-.105,.037,.051,.030),
        (-.151,.034,.053,.026),(-.183,.032,.044,.024),(-.204,.030,.016,.016),
    ]), leather, sides=32, plane=plane))
    heel = sign*.117
    shoes.append(rings("Heel tab", [((heel,.061,.048),.020,.004),
        ((heel,.066,.063),.022,.006),((heel,.061,.076),.018,.008)], leather, sides=16))
    for face_sign in (-1,1):
        seam = []
        widths = [(.054,.039),(.017,.045),(-.030,.047),(-.084,.051),(-.142,.054),(-.178,.046)]
        for y,w in widths:
            centre = sign*(.130-.19*(y+.01))
            seam.append((centre+face_sign*w,y,.024+.002*max(0,-y/.18)))
        shoes.append(tube("Cupsole molded channel", seam, .0010, welt))
        scuff_y = -.157
        centre = sign*(.130-.19*(scuff_y+.01))
        shoes.append(tube("Toe side scuff", [(centre+face_sign*.050,scuff_y,.025),
            (centre+face_sign*.049,scuff_y-.008,.0245),(centre+face_sign*.047,scuff_y-.014,.024)], .0007, welt))
    # A U-shaped seam traces the toe box over the leather rather than the sole.
    toe_seam = []
    for index in range(21):
        angle = math.pi*index/20
        y = -.110 - .073*math.sin(angle)
        x = sign*(.130-.19*(y+.01)) + .037*math.cos(angle)
        z = .059-.006*math.cos(angle)**2-.003*math.sin(angle)
        toe_seam.append((x,y,z))
    shoes.append(tube("Toe-box stitching", toe_seam, .00085, welt))
    for dx, y in [(-.012,-.145), (0,-.151), (.012,-.145), (-.018,-.128), (0,-.130), (.018,-.128)]:
        x = sign*(.130-.19*(y+.01)) + dx
        shoes.append(ellipsoid("Toe perforation", (x,y,.060), (.0015,.0015,.0008), welt, 10))
    for i in range(5):
        y = -.043-i*.012
        x = sign*(.130 - .19*(y+.01))
        z = .094-i*.004
        shoes.append(tube("Lace", [(x-.025,y,z-.006),(x-.011,y-.002,z),
                                    (x+.008,y-.007,z+.0007),(x+.024,y-.012,z-.006)], .0024, lace))
        for dx in [-.025, .024]:
            shoes.append(ellipsoid("Eyelet", (x+dx,y,z-.006), (.003,.003,.0015), welt, 10))
    x = sign*.137
    shoes.append(tube("Lace loop", [(x+.003,-.035,.092),(x+.029,-.023,.104),
                                    (x+.037,-.034,.090),(x+.016,-.040,.086),(x+.003,-.035,.086)],
                      .0020, lace))
    shoes.append(tube("Lace loop", [(x,-.035,.092),(x-.026,-.021,.103),
                                    (x-.035,-.035,.090),(x-.010,-.040,.087),(x,-.035,.086)],
                      .0020, lace))

body_mesh = unite("Anatomy", body, .0066, .068)
hand_mesh = unite("Relaxed hands", hands, .0027, .137)
body_mesh = join("Body", [body_mesh, hand_mesh])
parts.append((body_mesh, "body"))
sweater_mesh = unite("Sweatshirt fleece", sweater, .0062, .086)
for vert in sweater_mesh.data.vertices:
    x,y,z = vert.co
    # Diagonal drape gathers slightly above the front waistband and at the elbows.
    if y < -.064 and abs(x) < .194 and z < 1.16:
        band_distance = (z - 1.027 + .23*x)/.078
        edge = min(1, (-y-.064)/.050)
        vert.co.y -= edge*.008*math.exp(-band_distance**2)*math.sin(115*(z+.23*x))
    if abs(x) > .201 and 1.02 < z < 1.24:
        cuff_weight = math.exp(-((z-1.10)/.077)**2)
        vert.co.y += .0038*cuff_weight*math.sin(119*z+27*x)
def on_surface(obj, points, offset):
    outline = []
    for point in points:
        found, surface, normal, _ = obj.closest_point_on_mesh(point)
        if found:
            outline.append(surface + normal*offset)
    return outline


def fabric_tint(x,y,z):
    mottling = .82 + .22*(.5+.5*math.sin(1087*x + 487*y + 829*z)*math.cos(652*z-217*y))
    return (.016*mottling,.0165*mottling,.019*mottling,1)


vertex_tint(sweater_mesh, cotton, "Heather", fabric_tint)
for sign, _ in SIDES:
    for back in (-1,1):
        seam = on_surface(sweater_mesh, [
            (sign*.068,back*.053,1.493),(sign*.102,back*.074,1.470),
            (sign*.140,back*.089,1.435),(sign*.176,back*.092,1.398),
            (sign*.203,back*.090,1.352),(sign*.220,back*.059,1.310),
        ], .0006)
        trim.append(tube("Raglan stitched seam", seam, .0011, rib))

pocket_outline = on_surface(sweater_mesh, [
    (.262,-.010,1.335),(.264,-.044,1.335),(.266,-.049,1.277),
    (.272,-.021,1.263),(.276,.008,1.274),(.269,.013,1.334),
], .0019)
patch = bpy.data.meshes.new("Left sleeve patch pocket")
patch.from_pydata(pocket_outline, [], [tuple(range(len(pocket_outline)))])
patch.update()
pocket_obj = bpy.data.objects.new("Left sleeve patch pocket", patch)
bpy.context.collection.objects.link(pocket_obj)
trim.append(register(pocket_obj, rib))
trim.append(tube("Left sleeve pocket stitching", pocket_outline, .0012, rib, cyclic=True))

hem = rings("Rib-knit hem", profile([
    (.943,.014,.166,.109),(.948,.013,.172,.112),(.978,.011,.178,.118),(.984,.011,.176,.117),
]), rib, sides=60, crease=.025)
collar = []
for i in range(72):
    t = i*math.tau/72
    knit = 1+.024*math.cos(i*math.pi)
    collar.append((.074*math.cos(t)*knit, .008+.063*math.sin(t)*knit, 1.501+.010*min(0,math.sin(t))))
trim.extend([hem, tube("Crewneck rib", collar, .0068, rib, cyclic=True)])
# Keep rest-pose skin inside the sleeve volume, including the seam under the arms.
for vent in body_mesh.data.vertices:
    x,y,z = vent.co
    upper_arm = abs(x) > .155 and .977 < z < 1.465
    shoulder = abs(x) > .092 and 1.425 < z < 1.49
    if upper_arm or shoulder:
        found, surface, normal, _ = sweater_mesh.closest_point_on_mesh(vent.co)
        if found:
            separation = (vent.co-surface).dot(normal)
            if separation > -.009:
                vent.co -= normal*(separation+.009)
parts.append((join("Sweatshirt", [sweater_mesh] + trim), "sweater"))
pants_mesh = unite("Trousers", pants, .0060, .112)
# Preserve a few millimetres of skin-to-garment clearance even where folds pinch in.
for vert in body_mesh.data.vertices:
    if .135 < vert.co.z < .984 and abs(vert.co.x) < .192:
        # An inset under the knee stays inside the concave cloth even across a coarse triangle.
        if .32 < vert.co.z < .65:
            influence = math.sin(math.pi*(vert.co.z-.32)/.33)**2
            centre_x = math.copysign(.115, vert.co.x)
            vert.co.x = centre_x + (vert.co.x-centre_x)*(1-.27*influence)
            vert.co.y -= .018*influence*max(0,min(1,(vert.co.y-.009)/.038))
        found, surface, normal, _ = pants_mesh.closest_point_on_mesh(vert.co)
        if found:
            clearance = (vert.co-surface).dot(normal)
            clearance_margin = .020 if vert.co.z > .860 else .006
            if clearance > -clearance_margin:
                vert.co -= normal*(clearance+clearance_margin)
for sign, side in SIDES:
    path = [(sign*.151,-.050,.961),(sign*.155,-.060,.944),(sign*.157,-.074,.926),
            (sign*.156,-.081,.902),(sign*.150,-.084,.890)]
    pocket = on_surface(pants_mesh, path, .0010)
    found, centre, normal, _ = pants_mesh.closest_point_on_mesh(Vector(path[2]))
    if not found:
        raise RuntimeError("Pocket position is outside the trouser mesh")
    span = (pocket[0]-pocket[-1]).normalized()
    across = span.cross(normal).normalized()
    inward = across.cross(span).normalized()
    if inward.dot(normal) < 0:
        inward.negate()
    rotation = Matrix((across, inward, span)).transposed()
    cutter = ellipsoid("Pocket cavity cutter", centre+.001*normal, (.0065,.014,.033), pocket_shadow, 24)
    cutter.rotation_euler = rotation.to_euler()
    bpy.context.view_layer.objects.active = pants_mesh
    cut = pants_mesh.modifiers.new("Recessed side-pocket opening "+side, "BOOLEAN")
    cut.operation, cut.solver, cut.object = "DIFFERENCE", "EXACT", cutter
    pocket_material = pants_mesh.data.materials.find(pocket_shadow.name)
    if pocket_material == -1:
        pants_mesh.data.materials.append(pocket_shadow)
    cut.material_mode = "TRANSFER"
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    welt_path = on_surface(pants_mesh, [(x+sign*.005,y-.003,z) for x,y,z in path], .0019)
    parts.append((tube("Pocket welt " + side, welt_path, .00145, twill), "pants"))
parts.append((pants_mesh, "pants"))
parts.append((join("Sneakers", shoes), "shoes"))

# The registered face views support a longer midface than the initial sculpt:
# nose tip about 40 mm below the eye line, lip closure about 69 mm below it.
# The fitted brow tail, canthi, jaw angle and chin guided these profile adjustments.
def subdivide_profile(rows):
    """Smooth the cheek-to-jaw transition before the face is sculpted."""
    fitted = []
    for index in range(len(rows)-1):
        a,b,c,d = (rows[max(0,index-1)],rows[index],rows[index+1],rows[min(index+2,len(rows)-1)])
        fitted.append(b)
        fitted.append(tuple((9*(v+w)-u-x)/16 for u,v,w,x in zip(a,b,c,d)))
    return fitted+[rows[-1]]


neck_head = rings("Head silhouette", profile(subdivide_profile([
    (1.544,-.009,.038,.042),(1.551,-.010,.047,.048),(1.565,-.006,.057,.055),
    (1.581,-.002,.063,.062),(1.600,.000,.071,.068),(1.617,.004,.077,.070),
    (1.631,.006,.078,.074),(1.643,.008,.077,.075),(1.652,.010,.076,.074),
    (1.666,.010,.079,.077),(1.681,.014,.079,.077),
    (1.708,.018,.073,.073),(1.738,.023,.057,.057),(1.754,.023,.032,.037),
    (1.759,.022,.008,.009),
])), skin, sides=64)
# Shape the brows, orbital sockets, cheekbones and jaw in the surface itself.
def gaussian(value, centre, radius):
    return math.exp(-((value-centre)/radius)**2)


for vertex in neck_head.data.vertices:
    x,y,z = vertex.co
    front = max(0, min(1, (-y+.006)/.055))
    orbital = gaussian(abs(x),.031,.017)*gaussian(z,1.645,.012)
    cheek = gaussian(abs(x),.047,.024)*gaussian(z,1.616,.021)
    brow_ridge = gaussian(abs(x),.028,.027)*gaussian(z,1.662,.009)
    nasolabial = gaussian(abs(x),.024,.014)*gaussian(z,1.605,.012)
    temple = gaussian(abs(x),.067,.012)*gaussian(z,1.650,.017)
    jaw = gaussian(abs(x),.038,.025)*gaussian(z,1.575,.014)
    vertex.co.y += front*(.013*orbital-.009*cheek-.007*brow_ridge+.003*nasolabial+.003*temple-.003*jaw)

head_details = [neck_head]
for sign, side in SIDES:
    ear = ellipsoid("Ear " + side, (sign*.074,.010,1.625), (.012,.018,.025), skin)
    ear.rotation_euler.y = sign*-.12
    head_details.append(ear)
ear_details = []
for sign, side in SIDES:
    ear_details.append(tube("Ear helix " + side, [
        (sign*.082,.003,1.611),(sign*.085,-.001,1.627),(sign*.084,.002,1.639),
        (sign*.083,.012,1.646),(sign*.085,.022,1.639),(sign*.086,.025,1.626),
        (sign*.085,.017,1.615),(sign*.082,.010,1.607),
    ], .0022, skin))
head_details.append(rings("Nose bridge and tip", profile([
    (1.602,-.072,.009,.009),(1.607,-.074,.014,.016),
    (1.612,-.075,.014,.020),(1.623,-.072,.010,.018),
    (1.639,-.066,.009,.018),(1.651,-.061,.010,.013),(1.658,-.059,.011,.008),
]), skin, sides=24))
head_details.append(ellipsoid("Chin", (0,-.047,1.554), (.025,.015,.010), skin))
head_details.append(ellipsoid("Mouth contour", (-.001,-.055,1.585), (.027,.012,.014), skin))
head = unite("Head", head_details, .0034, .187)
head_colour = material("Skin • face and stubble", (1,1,1), .72)
micro_surface(head_colour, 620, (.44,.62), .15, .00027, .13)
head.data.materials.clear()
head.data.materials.append(head_colour)


def complexion(x,y,z):
    front = min(1,max(0,(-y+.012)*29))
    beard = gaussian(z,1.560+.030*(abs(x)/.077)**1.45,.017)*front
    moustache = gaussian(z,1.594,.0052)*gaussian(x,0,.021)*front
    spots = .54+.46*math.sin(1619*x+1059*y)*math.cos(z*1093+x*839)
    tint = (.38*beard+.32*moustache)*(.51+.49*spots)
    cheek = gaussian(abs(x),.054,.016)*gaussian(z,1.617,.025)*front
    brow_height = 1.662 - .28*(abs(x)-.031)**2
    brow_mask = math.exp(-((z-brow_height)/.0038)**2)
    brow_mask *= min(1,max(0,(abs(x)-.013)*550),max(0,(.055-abs(x))*520))*front
    shade = min(.85,brow_mask*(.67+.24*spots))
    return ((.266*(1-tint)+.021*cheek)*(1-shade),
            .150*(1-.93*tint)*(1-shade),.086*(1-.64*tint)*(1-shade),1)


vertex_tint(head, head_colour, "Complexion", complexion)
parts.append((head, "head"))

eye_white = material("Eyes • ivory sclera", (.34,.285,.23), .43)
iris = material("Eyes • deep brown", (.027,.012,.006), .37)
pupil = material("Eyes • pupil", (.008,.006,.004), .21)
lid = material("Eyes • eyelid shadow", (.27,.119,.078), .78)
lip = material("Lips • muted rose", (.292,.109,.071), .64)
lip_edge = material("Lips • crease", (.155,.056,.033), .84)
facial = list(ear_details)
for sign, side in SIDES:
    x = sign*.031
    eye = ellipsoid("Eye " + side, (x,-.050,1.645), (.0128,.0105,.0048), eye_white, 16)
    eye.rotation_euler.z = sign*.16
    facial.append(eye)
    facial.append(ellipsoid("Iris " + side, (x,-.0606,1.645), (.0058,.0018,.0045), iris, 14))
    facial.append(ellipsoid("Pupil " + side, (x,-.0621,1.645), (.0031,.0009,.0029), pupil, 12))
    facial.append(tube("Upper eyelid " + side, [(x-.014,-.051,1.643),(x-.008,-.057,1.648),
                  (x,-.061,1.6498),(x+.007,-.057,1.6475),(x+.014,-.052,1.643)], .0017, lid))
    facial.append(tube("Lower eyelid " + side, [(x-.014,-.051,1.643),(x-.006,-.057,1.640),
                  (x,-.061,1.640),(x+.009,-.055,1.641),(x+.014,-.052,1.643)], .0017, skin))
    brow = []
    for i in range(21):
        fraction = i/20
        bx = sign*(.014+.038*fraction)
        bz = 1.662 + .0037*math.sin(fraction*math.pi)-.0008*fraction
        by = -.068+.017*fraction*fraction
        brow.append((bx,by,bz))
    # Thin tapered brow hairs at the contour rather than a raised solid bar.
    for i in range(1,len(brow)-1):
        x,y,z = brow[i]
        facial.append(tube("Brow hair", [(x,y,z-.0018),
                    (x+sign*.0012,y-.0004,z+.0002),(x+sign*.0021,y,z+.0015)], .00047, hair))
    facial.append(ellipsoid("Nostril " + side, (sign*.0085-.0014,-.084,1.605),
        (.0037,.0018,.0016), lid, 10))


def lip_patch(name, upper, mat):
    vertices, faces = [], []
    for i in range(25):
        t = -1 + i/12
        x = -.001+.026*t
        fullness = max(0,1-t*t)
        y = -.064-.0071*fullness
        seam = 1.582 + .0007*t + .0007*abs(t)**2
        bow = 1-.32*math.exp(-(t/.19)**2)
        for row in (0,.33,.66,1):
            depth = .0020*math.sin(row*math.pi)*fullness
            z = seam + row*(.0044*bow if upper else -.0054)*fullness
            vertices.append((x,y-depth+.0028*row*fullness,z))
        if i:
            for row in range(3):
                a = 4*(i-1)+row
                faces.append((a,a+4,a+5,a+1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return register(obj, mat)


facial.append(lip_patch("Cupid bow", True, lip))
facial.append(lip_patch("Lower lip", False, lip))
facial.append(tube("Lip closure", [(-.026,-.064,1.582),(-.016,-.068,1.582),(-.008,-.070,1.582),
                 (-.001,-.0711,1.582),(.008,-.070,1.582),(.016,-.068,1.583),(.025,-.064,1.583)], .00085, lip_edge))
parts.append((join("Face details", facial), "head"))

# Sculpted asymmetrical hair cap follows the visible side and back coverage.
cap_vertices, cap_faces = [], []
steps, around = 18, 64
for row in range(steps):
    for col in range(around):
        t = col * math.tau / around
        front = max(0, -math.sin(t))
        back = max(0, math.sin(t))
        end = 1.71 + .51*back - .91*front + .58*max(0,-math.cos(t))*front + .095*math.cos(t*3)
        angle = .025 + (end-.025)*row/(steps-1)
        w = 1 + .024*math.sin(9*t+row*.35) + .019*math.cos(14*t-row*.48)
        w += .024*math.cos(23*t + math.sin(row*.22)*2.0)
        cap_vertices.append((.081*math.sin(angle)*math.cos(t)*w,
                             .024+.091*math.sin(angle)*math.sin(t)*w,
                             1.665+.119*math.cos(angle)*w))
        if row:
            a, b = (row-1)*around+col, (row-1)*around+(col+1)%around
            cap_faces.append((a,b,b+around,a+around))
cap_faces.append(tuple(reversed(range(around))))
cap_faces.append(tuple(range((steps-1)*around, steps*around)))
hair_mesh = bpy.data.meshes.new("Sculpted hair cap")
hair_mesh.from_pydata(cap_vertices, [], cap_faces)
hair_mesh.update()
hair_obj = bpy.data.objects.new("Hair", hair_mesh)
bpy.context.collection.objects.link(hair_obj)
hair_masses = [register(hair_obj, hair)]
for centre, shape, turn in [
    ((-.033,-.037,1.741),(.052,.039,.033),-.30),
    ((-.053,-.056,1.713),(.044,.026,.026),-.51),
    ((-.063,-.064,1.687),(.026,.018,.019),-.57),
    ((-.062,-.072,1.668),(.014,.013,.018),.69),
    ((.023,-.019,1.758),(.051,.038,.024),.37),
    ((.050,.002,1.726),(.033,.043,.029),.40),
]:
    lock = ellipsoid("Swept wave", centre, shape, hair, 16)
    lock.rotation_euler.y = turn
    hair_masses.append(lock)
hair_sculpt = unite("Hair", hair_masses, .0030, .098)
hair_tint = material("Hair • swept dark brown locks", (.023,.012,.007), .60)
hair_sculpt.data.materials.clear()
hair_sculpt.data.materials.append(hair_tint)


def hair_colour(x,y,z):
    crest = math.atan2(y-.024,x)
    height = z-1.665
    strand = math.cos(27*crest+85*height+2*math.sin(height*27))
    waves = .82+.19*math.sin(11*crest+102*height)+.15*strand
    return (.028*waves,.015*waves,.008*waves,1)


vertex_tint(hair_sculpt,hair_tint,"Locks",hair_colour)
micro_surface(hair_tint,310,(.42,.63),.20,.0003)
micro_surface(hair, 240, (.47,.65), .2, .0003)
parts.append((hair_sculpt, "head"))
# Scale the face about its crown to a 24.5 cm chin-to-crown fit while preserving standing height.
head_origin = 1.786
for obj, slot in parts:
    if slot == "head":
        for vertex in obj.data.vertices:
            vertex.co.x *= 1.11
            vertex.co.y *= 1.055
            vertex.co.z = head_origin + (vertex.co.z-head_origin)*1.007

bracelet = []
for index in range(18):
    t = index*math.tau/18
    radial = Vector((math.cos(t), math.sin(t), 0))
    tangent = Vector((-math.sin(t), math.cos(t), 0))
    vertical = Vector((0, 0, 1))
    centre = Vector((-.255, -.013, .936)) + radial*.027
    plane_vector = vertical*.76 + radial*(.65 if index%2 else -.65)
    coords = [arm_shift_point(centre + tangent*(.0061*math.cos(i*math.tau/12)) +
                    plane_vector*(.0031*math.sin(i*math.tau/12))) for i in range(12)]
    bracelet.append(tube("Gold link", coords, .0011, gold, cyclic=True))
parts.append((join("Bracelet", bracelet), "bracelet"))
def soft_box(name, centre, scale, radius, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centre)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new("Rounded edges", "BEVEL")
    bevel.width, bevel.segments = radius, 3
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    return register(obj, mat)


strap = limb("Watch strap", "L", [(.942,.255,-.012,.031,.029),(.962,.255,-.011,.032,.031)], band, sides=36)
case = soft_box("Rounded watch case", arm_shift_point((.283,-.028,.949)), (.012,.037,.041), .005, steel)
face = soft_box("Watch glass", arm_shift_point((.290,-.031,.949)), (.005,.032,.036), .002, glass)
parts.append((join("Watch", [strap, case, face]), "watch"))

armature = bpy.data.armatures.new("Avatar skeleton")
rig = bpy.data.objects.new("Person", armature)
asset.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for name, (start, end, parent) in bones.items():
    bone = armature.edit_bones.new(name)
    bone.head, bone.tail = start, end
    if parent:
        bone.parent = armature.edit_bones[parent]
        bone.use_connect = (bone.parent.tail - bone.head).length < .0001
bpy.ops.object.mode_set(mode="OBJECT")
rig.show_in_front = True
armature.display_type = "STICK"


def segment_distance(point, name):
    start, end, _ = bones[name]
    start, end = Vector(start), Vector(end)
    axis = end - start
    t = max(0, min(1, (point-start).dot(axis) / axis.length_squared))
    return (point - (start + t*axis)).length


def arm_weights(point):
    side = ".L" if point.x >= 0 else ".R"
    z = point.z
    if z < 1.09:
        hand_weight = 1-fade(.932,.995,z)
        return [("forearm"+side, 1-hand_weight), ("hand"+side,hand_weight)]
    if z < 1.28:
        upper_weight = fade(1.134,1.267,z)
        return [("forearm"+side,1-upper_weight), ("upper_arm"+side,upper_weight)]
    clavicle_weight = fade(1.35,1.485,z)*max(0,min(1,(.25-abs(point.x))/.12))
    return [("upper_arm"+side,1-clavicle_weight),("clavicle"+side,clavicle_weight)]


def candidates(point, kind):
    suffix = ".L" if point.x >= 0 else ".R"
    if kind == "shoes":
        return ["foot" + suffix]
    if kind == "watch":
        return ["hand.L"]
    if kind == "bracelet":
        return ["hand.R"]
    if kind == "head":
        return ["head"]
    if abs(point.x) > .196 or (abs(point.x) > .15 and 1.38 < point.z < 1.48):
        terms = ["clavicle"+suffix,"upper_arm"+suffix,"forearm"+suffix,"hand"+suffix]
        if point.z > 1.30:
            terms.append("chest")
        return terms
    return ["pelvis","spine","chest","neck"]


def fade(low, high, value):
    x = max(0, min(1, (value-low)/(high-low)))
    return x*x*(3-2*x)


def leg_weights(point):
    """Use one height-based weight field for skin and clothes around the leg joints."""
    side = ".L" if point.x >= 0 else ".R"
    z = point.z
    if z > .69:
        # Fade the thigh out sooner near the central seam of the seat.
        seam = 1 - fade(.018,.072,abs(point.x))
        pelvis = fade(.77 - .05*seam, .98, z)
        return [("pelvis", pelvis), ("thigh"+side, 1-pelvis)]
    if z > .25:
        thigh = fade(.43,.575,z)
        return [("thigh"+side, thigh), ("shin"+side, 1-thigh)]
    shin = fade(.063,.139,z)
    return [("shin"+side, shin), ("foot"+side, 1-shin)]


for obj, kind in parts:
    obj["wardrobe_slot"] = kind
    modifier = obj.modifiers.new("Avatar skin", "ARMATURE")
    modifier.object = rig
    modifier.use_deform_preserve_volume = True
    groups = {name: obj.vertex_groups.new(name=name) for name in bones if name != "root"}
    for vertex in obj.data.vertices:
        point = obj.matrix_world @ vertex.co
        if kind in {"body","sweater"} and abs(point.x) > .183 + .152*max(0,1.38-point.z) and .80 < point.z < 1.48:
            weighted = arm_weights(point)
        elif kind == "pants" or (kind == "body" and point.z < .995 and abs(point.x) < .188):
            weighted = leg_weights(point)
        else:
            distances = sorted((segment_distance(point, name), name) for name in candidates(point, kind))[:3]
            weighted = [(name, math.exp(-max(0, distance-distances[0][0])/.022)) for distance, name in distances]
        total = sum(weight for _,weight in weighted)
        for name, weight in weighted:
            if weight > 0:
                groups[name].add([vertex.index], weight/total, "REPLACE")

# Correct normals after the footprint and hair lofts and explicitly select only the asset.
bpy.ops.object.select_all(action="DESELECT")
for obj, _ in parts:
    obj.select_set(True)
bpy.context.view_layer.objects.active = parts[0][0]
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
for obj, _ in parts:
    obj.data.calc_loop_triangles()
tris = sum(len(obj.data.loop_triangles) for obj, _ in parts)
print("PART_TRIANGLES", [(obj.name, len(obj.data.loop_triangles)) for obj, _ in parts])
print(f"WARDROBE_TRIANGLES={tris}")
assert tris < 50000, tris

bpy.ops.export_scene.gltf(filepath=str(OUT/"person.glb"), export_format="GLB", use_selection=True,
                          export_yup=True, export_animations=False, export_all_influences=False,
                          export_def_bones=True, export_extras=True, export_texcoords=False)


def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()


world = bpy.data.worlds.new("Neutral studio")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.56,.62,.70,1)
world.node_tree.nodes["Background"].inputs[1].default_value = .36
scene.world = world
for name, pos, power, size, colour in [
    ("Key softbox",(2,-3,3.4),310,3,(1,.94,.88)),
    ("Fill softbox",(-2,-1.4,2.0),190,3,(.87,.93,1)),
    ("Rear softbox",(0,2.5,2.8),190,3.0,(1,.95,.9)),
]:
    data = bpy.data.lights.new(name,"AREA")
    data.energy, data.shape, data.size, data.color = power,"DISK",size,colour
    light = bpy.data.objects.new(name,data)
    scene.collection.objects.link(light)
    light.location = pos
    aim(light,(0,0,1.05))
bpy.ops.mesh.primitive_plane_add(size=200)
bpy.context.object.name = "Studio backdrop"
backdrop = material("Studio • matte slate", (.105,.127,.151), .9)
bpy.context.object.data.materials.append(backdrop)
# A matte backdrop follows the camera, so close upper-body matching views have no floor horizon.
bpy.ops.mesh.primitive_plane_add(size=200)
wall = bpy.context.object
wall.name = "Studio sweep"
wall.data.materials.append(backdrop)
cam_data = bpy.data.cameras.new("Turntable")
# The four source views report 24 mm 35-mm-equivalent at 4:3.
# Convert the equivalent diagonal FOV to a 36 mm horizontal Blender sensor.
cam_data.type, cam_data.sensor_fit, cam_data.sensor_width = "PERSP", "HORIZONTAL", 36
cam_data.lens = 24*36/(math.hypot(36,24)*.8)
camera = bpy.data.objects.new("Turntable", cam_data)
scene.collection.objects.link(camera)
scene.camera = camera
scene.render.engine = "CYCLES"
scene.cycles.samples = 9
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1080, 810
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"


def camera_angle(deg, distance=2.10, height=1.37, aim_z=.90):
    angle = math.radians(deg)
    camera.location = (distance*math.sin(angle), -distance*math.cos(angle), height)
    aim(camera,(0,0,aim_z))
    wall.location = (-3.5*math.sin(angle),3.5*math.cos(angle),1.0)
    wall.rotation_euler = (Vector((math.sin(angle),-math.cos(angle),0))).to_track_quat("Z","Y").to_euler()


camera_angle(35)
scene.render.filepath = "//renders/three-quarter.png"
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"person.blend"))
renders = OUT / "renders"
renders.mkdir(exist_ok=True)
for label, settings in {
    "front": (0,2.01,1.321,.992),
    "three-quarter": (45.3,2.14,1.282,.91),
    "side": (83,2.13,1.194,.91),
    "back": (176,2.16,1.30,.91),
    "three-quarter-upper": (45.3,1.466,1.282,1.198),
    "three-quarter-lower": (46.2,1.023,1.115,.533),
    "side-upper": (83,1.187,1.194,1.251),
    "side-lower": (96.5,.883,1.029,.579),
    "back-upper": (176,.96,1.47,1.43),
    "detail": (18,.63,1.62,1.63),
}.items():
    camera_angle(*settings)
    scene.render.filepath = str(renders/(label+".png"))
    bpy.ops.render.render(write_still=True)
