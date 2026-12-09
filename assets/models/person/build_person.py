"""Build and export the fitted avatar in metres. Run with Blender 4.2 in background."""
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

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


skin = material("Skin • warm neutral", (.39, .205, .133), .7)
hair = material("Hair • dark brown", (.042, .023, .014), .77)
cotton = material("Sweatshirt • washed black fleece", (.0090, .0095, .0120), .94)
rib = material("Sweatshirt • rib knit", (.0064, .0069, .0082), .91)
twill = material("Trousers • black woven twill", (.0069, .0065, .0070), .94)
leather = material("Sneakers • warm white leather", (.86, .845, .79), .58)
rubber = material("Sneakers • cream rubber", (.69, .674, .61), .8)
lace = material("Sneakers • cotton laces", (.94, .91, .83), .85)
welt = material("Sneakers • seam and eyelets", (.57, .55, .50), .83)
gold = material("Bracelet • warm gold", (.66, .36, .09), .28, .87)
steel = material("Watch • brushed case", (.32, .34, .37), .33, .78)
glass = material("Watch • dark face", (.011, .018, .028), .20, .25)
band = material("Watch • charcoal band", (.024, .025, .027), .78)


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
            u, v = rx * math.cos(t) * shape, ry * math.sin(t) * shape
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
for sign, side in SIDES:
    shoulder = (sign * .190, .011, 1.45)
    elbow = (sign * .238, .010, 1.19)
    wrist = (sign * .255, -.012, .964)
    fingers = (sign * .257, -.023, .858)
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
    return rings(name, [((sign * x, y, z), w, d) for z, x, y, w, d in rows],
                 mat, sides=sides, crease=crease)


body = [rings("Anatomical torso", profile([
    (.831, .024, .093, .070), (.866, .024, .145, .096), (.93, .019, .163, .105),
    (1.01, .019, .153, .096), (1.12, .016, .157, .095), (1.24, .011, .175, .106),
    (1.34, .011, .185, .111), (1.425, .015, .185, .096), (1.473, .014, .154, .075),
    (1.499, .013, .088, .055), (1.525, .012, .052, .047), (1.585, .005, .048, .044),
]), skin)]
sweater = [rings("Sweatshirt torso", profile([
    (.949, .016, .161, .107), (.969, .012, .173, .112), (.988, .009, .185, .122),
    (1.047, .012, .183, .113), (1.087, .014, .177, .114), (1.15, .010, .183, .121),
    (1.23, .007, .192, .125), (1.32, .008, .206, .131), (1.40, .011, .216, .123),
    (1.449, .016, .205, .102), (1.477, .014, .159, .087), (1.510, .008, .073, .061),
]), cotton, sides=48, crease=.041)]
pants = [rings("Trousers seat and waistband", profile([
    (.784, .023, .107, .053), (.827, .022, .169, .099), (.888, .020, .182, .110),
    (.941, .018, .180, .111), (.982, .014, .161, .099), (.995, .014, .150, .093),
]), twill, sides=44, crease=.022)]
shoes, hands, trim = [], [], []
for sign, side in SIDES:
    body.extend([
        limb("Arm", side, [(.951,.255,-.011,.024,.025),(1.01,.254,-.001,.031,.031),
                           (1.11,.247,.006,.042,.039),(1.20,.234,.010,.043,.043),
                           (1.30,.222,.011,.049,.047),(1.42,.183,.013,.051,.046),
                           (1.452,.175,.013,.048,.039)], skin),
        limb("Leg", side, [(.058,.126,.009,.027,.028),(.15,.124,.010,.035,.036),
                           (.28,.122,.021,.041,.043),(.40,.118,.014,.049,.043),
                           (.50,.115,-.009,.052,.051),(.64,.111,.012,.061,.065),
                           (.77,.109,.022,.070,.077),(.874,.100,.022,.080,.088),
                           (.923,.095,.012,.068,.075)], skin),
        ellipsoid("Foot", (sign*.135,-.068,.035), (.038,.093,.023), skin),
    ])
    sweater.append(limb("Fleece sleeve", side, [
        (.969,.255,-.011,.032,.032),(.988,.254,-.006,.038,.038),(1.009,.253,-.003,.046,.043),
        (1.041,.248,-.001,.045,.043),(1.079,.248,.009,.05,.047),(1.14,.244,.008,.055,.054),
        (1.193,.240,.011,.057,.054),(1.224,.233,.013,.052,.057),(1.268,.226,.012,.057,.058),
        (1.342,.213,.009,.067,.063),(1.402,.202,.014,.073,.073),
        (1.443,.188,.017,.062,.061),(1.464,.176,.017,.055,.054),(1.478,.160,.016,.043,.045),
    ], cotton, sides=32, crease=.055))
    trim.append(limb("Knit cuff", side, [(.955,.256,-.012,.031,.031),(.964,.256,-.012,.033,.033),
                                        (.988,.254,-.007,.036,.036),(.996,.254,-.006,.034,.035)],
                     rib, sides=36, crease=.013))
    pants.append(limb("Tapered trouser leg", side, [
        (.080,.126,.009,.046,.049),(.108,.125,.006,.052,.049),(.132,.124,.012,.048,.045),
        (.15,.124,.008,.051,.047),(.179,.123,.014,.048,.051),(.218,.122,.018,.051,.052),
        (.31,.119,.025,.057,.058),(.403,.116,.013,.061,.058),(.482,.114,-.014,.063,.057),
        (.511,.114,-.008,.061,.063),(.548,.112,.003,.064,.064),(.611,.110,.012,.073,.073),
        (.695,.107,.021,.078,.083),(.769,.102,.021,.085,.092),(.837,.099,.022,.091,.097),
        (.922,.090,.020,.088,.091),
    ], twill, sides=36, crease=.056))
    # Hands are modeled in a loose resting pose with distinct tapered fingers.
    hand = [ellipsoid("Palm", (sign*.257,-.016,.917), (.026,.034,.047), skin)]
    for i in range(4):
        y = -.044 + i*.0175
        length = [.047,.052,.047,.038][i]
        d = .0070 - .00030*i
        hand.append(rings("Finger", [
            ((sign*.254,y-.005,.906-length),d*.35,d*.45),
            ((sign*.263,y-.003,.913-length),d*.84,d*.85),
            ((sign*.269,y,.922-length*.55),d,d),
            ((sign*.267,y,.909),d*1.06,d),
        ], skin, sides=12))
    hand.append(rings("Thumb", [
        ((sign*.235,-.052,.885),.004,.005),
        ((sign*.232,-.053,.894),.009,.008),
        ((sign*.235,-.042,.914),.010,.010),
        ((sign*.248,-.029,.940),.012,.012),
    ], skin, sides=14))
    hands.extend(hand)

    # Footprint tapers through the instep and broadens around the toe box.
    def shoe_contours(rows):
        return [((sign*.130 - sign*.19*(y+.01), y, z), w, h) for y,z,w,h in rows]
    # y decreases from heel toward toe, making the X/Z ring normal point down the shoe.
    plane = (Vector((1, 0, 0)), Vector((0, 0, 1)))
    shoes.append(rings("Outsole", shoe_contours([
        (.066,.013,.024,.007),(.056,.013,.041,.011),(.025,.013,.045,.013),
        (-.030,.013,.046,.013),(-.084,.014,.051,.014),(-.142,.016,.056,.014),
        (-.182,.018,.046,.014),(-.199,.020,.030,.013),(-.207,.024,.009,.009),
    ]), rubber, sides=40, plane=plane))
    shoes.append(rings("Suede-lined leather upper", shoe_contours([
        (.061,.043,.024,.025),(.046,.045,.041,.035),(.016,.046,.044,.039),
        (-.025,.049,.045,.041),(-.065,.042,.047,.035),(-.105,.037,.051,.030),
        (-.151,.034,.053,.026),(-.183,.032,.044,.024),(-.204,.030,.016,.016),
    ]), leather, sides=40, plane=plane))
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
        z = .084-i*.004
        shoes.append(tube("Lace", [(x-.025,y,z-.006),(x-.011,y-.002,z),
                                    (x+.008,y-.004,z),(x+.024,y-.009,z-.007)], .0024, lace))
        for dx in [-.025, .024]:
            shoes.append(ellipsoid("Eyelet", (x+dx,y,z-.006), (.004,.004,.002), welt, 12))
    x = sign*.137
    shoes.append(tube("Lace loop", [(x+.003,-.035,.086),(x+.029,-.023,.096),
                                    (x+.037,-.034,.090),(x+.016,-.040,.086),(x+.003,-.035,.086)],
                      .0020, lace))
    shoes.append(tube("Lace loop", [(x,-.035,.086),(x-.026,-.021,.096),
                                    (x-.035,-.035,.090),(x-.010,-.040,.087),(x,-.035,.086)],
                      .0020, lace))

body_mesh = unite("Body", body + hands, .0070, .085)
parts.append((body_mesh, "body"))
sweater_mesh = unite("Sweatshirt fleece", sweater, .0065, .12)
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
hem = rings("Rib-knit hem", profile([
    (.948,.014,.164,.104),(.955,.013,.168,.108),(.978,.011,.174,.113),(.982,.011,.172,.113),
]), rib, sides=60, crease=.025)
collar = []
for i in range(72):
    t = i*math.tau/72
    collar.append((.067*math.cos(t), .008+.056*math.sin(t), 1.511+.011*min(0,math.sin(t))))
trim.extend([hem, tube("Crewneck rib", collar, .0047, rib, cyclic=True)])
parts.append((join("Sweatshirt", [sweater_mesh] + trim), "sweater"))
pants_mesh = unite("Trousers", pants, .0060, .12)
# Preserve a few millimetres of skin-to-garment clearance even where folds pinch in.
for vert in body_mesh.data.vertices:
    if .135 < vert.co.z < .925 and abs(vert.co.x) < .188:
        # An inset under the knee stays inside the concave cloth even across a coarse triangle.
        if .32 < vert.co.z < .65:
            influence = math.sin(math.pi*(vert.co.z-.32)/.33)**2
            centre_x = math.copysign(.115, vert.co.x)
            vert.co.x = centre_x + (vert.co.x-centre_x)*(1-.27*influence)
            vert.co.y -= .018*influence*max(0,min(1,(vert.co.y-.009)/.038))
        found, surface, normal, _ = pants_mesh.closest_point_on_mesh(vert.co)
        if found:
            clearance = (vert.co-surface).dot(normal)
            if clearance > -.005:
                vert.co -= normal*(clearance+.005)
for sign, side in SIDES:
    # Tone-on-tone topstitched pocket and tapered outer seam.
    path = [(sign*.156,-.043,.977),(sign*.155,-.067,.948),(sign*.156,-.081,.921),
            (sign*.156,-.087,.901)]
    pocket = []
    for point in path:
        found, surface, normal, _ = pants_mesh.closest_point_on_mesh(point)
        if found:
            pocket.append(tuple(surface + normal*.0007))
    parts.append((tube("Trousers pocket " + side, pocket, .0009, rib), "pants"))
parts.append((pants_mesh, "pants"))
parts.append((join("Sneakers", shoes), "shoes"))

neck_head = rings("Neutral head", profile([
    (1.546,.003,.038,.039),(1.555,-.008,.051,.054),(1.575,-.004,.064,.063),
    (1.605,.001,.073,.071),(1.641,.009,.078,.074),(1.674,.015,.079,.077),
    (1.708,.018,.073,.073),(1.738,.023,.057,.057),(1.754,.023,.032,.037),
    (1.759,.022,.008,.009),
]), skin, sides=48)
# Shape the brows, orbital sockets, cheekbones and jaw in the surface itself.
def gaussian(value, centre, radius):
    return math.exp(-((value-centre)/radius)**2)


for vertex in neck_head.data.vertices:
    x,y,z = vertex.co
    front = max(0, min(1, (-y+.006)/.055))
    orbital = gaussian(abs(x),.031,.017)*gaussian(z,1.645,.012)
    cheek = gaussian(abs(x),.047,.024)*gaussian(z,1.616,.021)
    brow_ridge = gaussian(abs(x),.028,.027)*gaussian(z,1.662,.009)
    vertex.co.y += front*(.013*orbital-.009*cheek-.005*brow_ridge)

head_details = [neck_head]
for sign, side in SIDES:
    ear = ellipsoid("Ear " + side, (sign*.074,.010,1.625), (.012,.018,.025), skin)
    ear.rotation_euler.y = sign*-.12
    head_details.append(ear)
head_details.append(rings("Nose bridge and tip", profile([
    (1.607,-.072,.008,.009),(1.612,-.070,.015,.017),
    (1.620,-.071,.013,.022),(1.628,-.069,.010,.018),
    (1.642,-.064,.008,.013),(1.653,-.059,.010,.009),
]), skin, sides=24))
head_details.append(ellipsoid("Chin", (0,-.048,1.573), (.034,.023,.018), skin))
head_details.append(ellipsoid("Mouth contour", (0,-.057,1.600), (.029,.014,.015), skin))
head = unite("Head", head_details, .0039, .25)
head_colour = material("Skin • face and stubble", (1,1,1), .72)
nodes = head_colour.node_tree.nodes
attr = nodes.new("ShaderNodeVertexColor")
attr.layer_name = "Complexion"
head_colour.node_tree.links.new(attr.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
head.data.materials.clear()
head.data.materials.append(head_colour)
colours = head.data.color_attributes.new(name="Complexion", type="FLOAT_COLOR", domain="POINT")
head.data.color_attributes.active_color = colours
for vertex in head.data.vertices:
    x,y,z = vertex.co
    jaw = gaussian(z,1.581,.017)*min(1,max(0,(-y+.009)*22))
    upper_lip = gaussian(z,1.610,.005)*gaussian(x,0,.025)*min(1,max(0,(-y-.042)*50))
    texture = .5 + .5*math.sin(973*x + 829*y)*math.cos(z*857+x*103)
    tint = (jaw*.34+upper_lip*.23)*(.53+.47*texture)
    colours.data[vertex.index].color = (.39*(1-tint),.205*(1-.81*tint),.133*(1-.38*tint),1)
parts.append((head, "head"))

eye_white = material("Eyes • ivory sclera", (.55,.46,.38), .36)
iris = material("Eyes • deep brown", (.075,.042,.024), .31)
pupil = material("Eyes • pupil", (.008,.006,.004), .21)
lid = material("Eyes • eyelid shadow", (.27,.119,.078), .78)
lip = material("Lips • muted rose", (.37,.123,.091), .72)
lip_edge = material("Lips • crease", (.19,.055,.039), .84)
facial = []
for sign, side in SIDES:
    x = sign*.031
    eye = ellipsoid("Eye " + side, (x,-.051,1.645), (.0133,.010,.0052), eye_white, 16)
    eye.rotation_euler.z = sign*.16
    facial.append(eye)
    facial.append(ellipsoid("Iris " + side, (x,-.0606,1.645), (.0055,.0013,.0046), iris, 14))
    facial.append(ellipsoid("Pupil " + side, (x,-.06165,1.645), (.0028,.0008,.003), pupil, 12))
    facial.append(tube("Upper eyelid " + side, [(x-.013,-.055,1.644),(x-.007,-.059,1.649),
                  (x,-.061,1.6505),(x+.007,-.059,1.650),(x+.013,-.055,1.646)], .00155, lid))
    facial.append(tube("Brow " + side, [(sign*.014,-.0615,1.659),(sign*.022,-.063,1.662),
                  (sign*.033,-.059,1.664),(sign*.045,-.054,1.662),(sign*.053,-.049,1.658)], .0028, hair))
facial.append(ellipsoid("Lower lip", (0,-.070,1.595), (.020,.0047,.0045), lip, 18))
facial.append(tube("Mouth line", [(-.025,-.065,1.600),(-.015,-.0704,1.600),(-.006,-.073,1.599),
                 (0,-.0737,1.600),(.008,-.072,1.599),(.016,-.0704,1.600),(.025,-.065,1.601)], .0013, lip_edge))
parts.append((join("Face details", facial), "head"))

# Sculpted asymmetrical hair cap follows the visible side and back coverage.
cap_vertices, cap_faces = [], []
steps, around = 18, 64
for row in range(steps):
    for col in range(around):
        t = col * math.tau / around
        front = max(0, -math.sin(t))
        back = max(0, math.sin(t))
        end = 1.45 + .70 * back - .55 * front + .23 * max(0,-math.cos(t))*front + .11 * math.cos(t*3)
        angle = .025 + (end-.025)*row/(steps-1)
        w = 1 + .045*math.sin(7*t+row*.27) + .028*math.cos(13*t-row*.4)
        cap_vertices.append((.081*math.sin(angle)*math.cos(t)*w,
                             .020+.088*math.sin(angle)*math.sin(t)*w,
                             1.669+.105*math.cos(angle)*w))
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
    ((-.059,-.071,1.674),(.019,.017,.014),.52),
    ((.023,-.019,1.758),(.051,.038,.024),.37),
    ((.050,.002,1.726),(.033,.043,.029),.40),
]:
    lock = ellipsoid("Swept wave", centre, shape, hair, 16)
    lock.rotation_euler.y = turn
    hair_masses.append(lock)
hair_sculpt = unite("Hair", hair_masses, .0032, .13)
parts.append((hair_sculpt, "head"))

bracelet = []
for index in range(18):
    t = index*math.tau/18
    radial = Vector((math.cos(t), math.sin(t), 0))
    tangent = Vector((-math.sin(t), math.cos(t), 0))
    vertical = Vector((0, 0, 1))
    centre = Vector((-.255, -.013, .936)) + radial*.027
    plane_vector = vertical*.76 + radial*(.65 if index%2 else -.65)
    coords = [tuple(centre + tangent*(.0061*math.cos(i*math.tau/16)) +
                    plane_vector*(.0031*math.sin(i*math.tau/16))) for i in range(16)]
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


strap = limb("Watch strap", "R", [(.948,.255,-.012,.030,.029),(.968,.255,-.011,.031,.030)], band, sides=36)
case = soft_box("Rounded watch case", (-.281,-.015,.956), (.012,.037,.041), .005, steel)
face = soft_box("Watch glass", (-.288,-.015,.956), (.005,.032,.036), .002, glass)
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


def candidates(point, kind):
    suffix = ".L" if point.x >= 0 else ".R"
    if kind == "shoes":
        return ["foot" + suffix]
    if kind == "watch":
        return ["hand.R"]
    if kind == "bracelet":
        return ["hand.R"]
    if kind == "head":
        return ["head"]
    if abs(point.x) > .193 or (abs(point.x) > .16 and 1.39 < point.z < 1.48):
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
        if kind == "pants" or (kind == "body" and point.z < .995 and abs(point.x) < .188):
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
    ("Rear softbox",(0,2.5,2.8),340,2.0,(1,.95,.9)),
]:
    data = bpy.data.lights.new(name,"AREA")
    data.energy, data.shape, data.size, data.color = power,"DISK",size,colour
    light = bpy.data.objects.new(name,data)
    scene.collection.objects.link(light)
    light.location = pos
    aim(light,(0,0,1.05))
bpy.ops.mesh.primitive_plane_add(size=200)
bpy.context.object.name = "Studio backdrop"
bpy.context.object.data.materials.append(material("Studio • matte slate", (.105,.127,.151), .9))
cam_data = bpy.data.cameras.new("Turntable")
cam_data.type, cam_data.ortho_scale = "ORTHO", 1.98
camera = bpy.data.objects.new("Turntable", cam_data)
scene.collection.objects.link(camera)
scene.camera = camera
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 624, 860
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"


def camera_angle(deg):
    angle = math.radians(deg)
    camera.location = (4.6*math.sin(angle), -4.6*math.cos(angle), 1.22)
    aim(camera,(0,0,.89))


camera_angle(35)
scene.render.filepath = "//renders/three-quarter.png"
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"person.blend"))
renders = OUT / "renders"
renders.mkdir(exist_ok=True)
for label, angle in [("back",180),("front",0),("three-quarter",38),("side",90)]:
    camera_angle(angle)
    scene.render.filepath = str(renders/(label+".png"))
    bpy.ops.render.render(write_still=True)
