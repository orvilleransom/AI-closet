"""Continuous quad palms and five independently weighted digit chains."""
import math

import bpy
import numpy as np
from mathutils import Vector

DIGITS = ("pinky", "ring", "middle", "index", "thumb")
# Metacarpophalangeal, proximal and distal motion. The thumb adds base opposition.
POSES = {
    "back": None, "palm": None, "side": None,
    "curl": ((11, 12, 7), (9, 10, 7), (8, 9, 6), (7, 8, 5), (9, 10, 5)),
    "fist": ((60, 76, 48), (59, 75, 49), (58, 74, 50), (56, 70, 46), (31, 43, 20)),
    "spread": ((-9, -9, -8), (-8, -8, -6), (-7, -7, -6), (-6, -6, -6), (-11, -9, -6)),
    "point": ((58, 81, 52), (59, 78, 48), (50, 68, 48), (-5, -5, -5), (15, 25, 10)),
}


def hand_materials(material):
    skin = material("Hands • olive skin and palm tint", (1, 1, 1), .57)
    nail = material("Hands • translucent warm nail", (1, 1, 1), .37)
    for mat in (skin, nail):
        nodes = mat.node_tree.nodes
        shader = nodes.get("Principled BSDF")
        shader.inputs["Subsurface Weight"].default_value = .10
        shader.inputs["Subsurface Scale"].default_value = .004
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Hand tint"
        mat.node_tree.links.new(colour.outputs["Color"], shader.inputs["Base Color"])

    # Procedural engraving in tangent space. Top half holds dorsal/palm islands.
    # Bottom half is the shared cylindrical finger island.
    size = 512
    u, v = np.meshgrid(np.linspace(0, 1, size), np.linspace(0, 1, size))
    height = np.zeros_like(u)

    def line(center, thickness):
        return np.exp(-((v-center)/thickness)**2)

    dorsal = (u < .49) & (v >= .50)
    palm = (u > .51) & (v >= .50)
    digit = v < .46
    # The wrist crease breaks as it reaches the edges. Tendons fade toward the knuckles.
    wrist = line(.56 + .010*np.cos(14*u), .0023) * np.exp(-((u-.25)/.17)**4)
    height[dorsal] -= .24*wrist[dorsal]
    for tendon in (.125, .207, .294, .372):
        trace = np.exp(-((u-tendon-.020*np.sin(v*8+tendon*9))/.013)**2)
        height[dorsal] += (.19*trace*np.exp(-((v-.78)/.115)**4))[dorsal]
    for curve, amplitude in ((.72, .37), (.815, .31), (.891, .33)):
        depth = line(curve+.038*np.sin((u-.61)*7), .0030)
        height[palm] -= (amplitude*depth*np.exp(-((u-.76)/.145)**4))[palm]
    for joint in (.155, .275, .386):
        for offset, strength in ((0, .34), (.006, .13)):
            fold = line(joint+offset+.006*np.cos(u*math.tau), .0027)
            height[digit] -= (fold*strength*(.70+.30*np.cos(u*math.tau)**2))[digit]
    height += .004*np.sin(1931*u+532*v)*np.sin(951*v-72*u)
    dy, dx = np.gradient(height)
    tangent = np.stack((-dx*1.18, -dy*1.18, np.ones_like(dx)), axis=-1)
    tangent /= np.linalg.norm(tangent, axis=-1, keepdims=True)
    rgba = np.ones((size, size, 4), np.float32)
    rgba[:, :, :3] = tangent*.5+.5
    image = bpy.data.images.new("Hand skin • tangent normals", width=size, height=size, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    nodes = skin.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    normal = nodes.new("ShaderNodeNormalMap")
    normal.uv_map = "Hand UV"
    skin.node_tree.links.new(texture.outputs["Color"], normal.inputs["Color"])
    skin.node_tree.links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    return skin, nail


class Hand:
    """One closed skin surface with a separate dorsal nail shell on each fingertip."""

    def __init__(self, side, wrist):
        sign = 1 if side == "L" else -1
        self.side = side
        self.wrist = Vector(wrist)
        self.long = Vector((sign*.085, -.110, -.990)).normalized()
        hint = Vector((-sign*.84, -.54, 0))
        self.radial = (hint-self.long*hint.dot(self.long)).normalized()
        dorsal = self.long.cross(self.radial)
        self.dorsal = dorsal if dorsal.y < 0 else -dorsal
        self.points, self.weights, self.faces, self.uvs = [], [], [], []
        self.bones, self.nails = {}, set()
        self.hand = "hand."+side
        self.digit_lengths = {}
        self.web = {}
        self.palm_rows = []
        self.make_palm()
        self.make_digits()

    def world(self, coords):
        x,y,z = coords
        return self.wrist+self.radial*x+self.dorsal*y+self.long*z

    def vert(self, coords, weights=None):
        index = len(self.points)
        self.points.append(tuple(coords))
        self.weights.append(weights or [(self.hand, 1)])
        return index

    def face(self, indices, uvs=None, nail=False):
        if nail:
            self.nails.add(len(self.faces))
        self.faces.append(tuple(indices))
        self.uvs.append(uvs or [self.palm_uv(i) for i in indices])

    def palm_uv(self, i):
        x,y,z = self.points[i]
        u = .036+.413*max(0, min(1, (x+.048)/.096))
        return (u if y >= 0 else u+.51, .524+.444*max(0,min(1,z/.112)))

    def make_palm(self):
        rows = [
            (-.012,.027,.015),(.003,.031,.015),(.020,.035,.016),
            (.039,.042,.016),(.057,.046,.014),(.078,.048,.012),(.091,.0475,.011),(.100,.0450,.0095),
        ]
        coords = (-1,-.75,-.51,-.25,0,.25,.49,.75,1)
        for j,(z,width,depth) in enumerate(rows):
            sides = []
            for dorsal in (True,False):
                vertices = []
                for i,u in enumerate(coords):
                    # Raised thenar and hypothenar pads taper into the volar hollow.
                    arch = math.sqrt(max(.11,1-u*u))
                    pad = 0
                    if not dorsal:
                        pad = .011*math.exp(-((u-.63)/.33)**2-((z-.046)/.031)**2)
                        pad += .0054*math.exp(-((u+.66)/.38)**2-((z-.048)/.042)**2)
                    tendon = 0
                    if dorsal:
                        tendon = .0027*math.exp(-((z-.075)/.035)**2) if i in (1,3,5,7) else 0
                        tendon += .0016*math.exp(-((z-.096)/.011)**2)*arch
                    longitudinal = z
                    if j==len(rows)-1:
                        # The distal knuckle line declines through index and little fingers.
                        longitudinal += (.007*math.exp(-((u-.24)/.47)**2)-.010*max(0,-u-.30))
                        if i in (1,3,5,7):
                            arch += .12
                    blend = max(0,min(1,(z+.013)/.029))
                    weights = [(self.hand,blend),("forearm."+self.side,1-blend)]
                    vertices.append(self.vert((width*u, (depth*arch+pad+tendon)*(1 if dorsal else -1), longitudinal), weights))
                sides.append(vertices)
            dorsal, volar = sides
            edges = [self.vert(self.side_point(dorsal[i],volar[i]), self.weights[dorsal[i]]) for i in (0,8)]
            self.palm_rows.append((dorsal,volar,edges))
        for j, (lower,upper) in enumerate(zip(self.palm_rows,self.palm_rows[1:])):
            for surface in (0,1):
                for i in range(8):
                    self.face([lower[surface][i],lower[surface][i+1],upper[surface][i+1],upper[surface][i]])
            for k,i in enumerate((0,8)):
                if k==1 and j in (2,3):
                    continue
                for surface in (0,1):
                    self.face([lower[surface][i],lower[2][k],upper[2][k],upper[surface][i]])
        first = self.palm_rows[0]
        self.face(first[0]+[first[2][1]]+list(reversed(first[1]))+[first[2][0]])

    def side_point(self, a, b):
        top,bottom = self.points[a],self.points[b]
        return (top[0]*1.025, (top[1]+bottom[1])/2, (top[2]+bottom[2])/2)

    def chain(self, digit, joints, parent):
        names = [f"{digit}.{index+1:02d}.{self.side}" for index in range(3)]
        for i,name in enumerate(names):
            self.bones[name] = (self.world(joints[i]),self.world(joints[i+1]),names[i-1] if i else parent)
        self.digit_lengths[digit] = sum((b-a).length for a,b in zip(joints,joints[1:]))
        return names

    def make_digits(self):
        dorsal,volar,edge = self.palm_rows[-1]
        for number,digit in enumerate(DIGITS[:-1]):
            low = number*2
            high = low+2
            outer = edge[0] if low==0 else self.points_between(dorsal[low],volar[low])
            inner = edge[1] if high==8 else self.points_between(dorsal[high],volar[high])
            opening = [dorsal[low+1],dorsal[high],inner,volar[high],volar[low+1],volar[low],outer,dorsal[low]]
            width = self.points[dorsal[high]][0]-self.points[dorsal[low]][0]
            root = Vector((self.points[dorsal[low+1]][0],0,
                           self.points[dorsal[low+1]][2]))
            steps = [(.026,.016,.012),(.035,.022,.015),(.039,.026,.017),(.035,.022,.016)][number]
            spread = [-.11,-.045,.018,.069][number]
            joints = [root]
            natural_curl = 1.18 if self.side=="L" else 1
            for step,curl in zip(steps,(.20,.44,.68)):
                curl *= natural_curl
                joints.append(joints[-1]+Vector((spread,-curl,1)).normalized()*step)
            names = self.chain(digit,joints,self.hand)
            self.finger(opening,joints,names,self.hand,width*.458,.0088 if number else .0073)

        lower,middle,upper = self.palm_rows[2:5]
        opening = [middle[0][-1],lower[0][-1],lower[2][1],lower[1][-1],
                   middle[1][-1],upper[1][-1],upper[2][1],upper[0][-1]]
        root = Vector((.039,-.007,.042))
        palm_base = Vector((.015,-.009,.019))
        meta = "thumb.meta."+self.side
        self.bones[meta] = (self.world(palm_base),self.world(root),self.hand)
        joints = [root,Vector((.060,-.017,.068)),Vector((.069,-.029,.088)),Vector((.070,-.041,.103))]
        names = self.chain("thumb",joints,meta)
        for index in opening:
            self.weights[index] = [(self.hand,.69),(meta,.31)]
        for row in self.palm_rows[1:5]:
            for index in row[1][6:]:
                if index not in opening:
                    self.weights[index] = [(self.hand,.82),(meta,.18)]
        self.finger(opening,joints,names,meta,.0111,.0100)

    def points_between(self, dorsal, volar):
        if dorsal not in self.web:
            self.web[dorsal] = self.vert(self.side_point(dorsal,volar))
        return self.web[dorsal]

    def finger(self, opening, joints, names, parent, width, depth):
        previous = opening
        # Adjacent supports around each of the three hinges preserve knuckles under flexion.
        sections = ((0,.14,.99), (0,.45,.91),(0,.78,.85),(0,.98,.94),
                    (1,.19,.83),(1,.48,.76),(1,.81,.73),(1,.98,.81),
                    (2,.23,.73),(2,.48,.69),(2,.70,.64),(2,.88,.46),(2,.98,.28))
        nail_rings = []
        for row,(segment,t,scale) in enumerate(sections,1):
            along = (joints[segment+1]-joints[segment]).normalized()
            outward = Vector((0,1,0))
            outward = (outward-along*outward.dot(along)).normalized()
            lateral = outward.cross(along).normalized()
            centre = joints[segment].lerp(joints[segment+1],t)
            controlling = [(names[segment],1)]
            if t<.25:
                blend = .50+.50*t/.25
                controlling = [(names[segment-1] if segment else parent, 1-blend),(names[segment],blend)]
            elif t>.75 and segment<2:
                blend = .50*(t-.75)/.25
                controlling = [(names[segment],1-blend),(names[segment+1],blend)]
            ring = []
            for i in range(8):
                angle = math.tau*i/8
                point = centre+lateral*(width*scale*math.sin(angle))+outward*(depth*scale*math.cos(angle))
                ring.append(self.vert(point,controlling))
            for i in range(8):
                k = (i+1)%8
                uv = [(i/8,.035+.030*(row-1)),((i+1)/8,.035+.030*(row-1)),
                      ((i+1)/8,.035+.030*row),(i/8,.035+.030*row)]
                self.face([previous[i],previous[k],ring[k],ring[i]],uv)
            previous = ring
            if segment==2:
                nail_rings.append(ring)
        self.face(previous,[(.5+.05*math.cos(i*math.tau/8),.432+.012*math.sin(i*math.tau/8)) for i in range(8)])
        self.make_nail(nail_rings,outward)

    def make_nail(self, rings, outward):
        rows = []
        for ring,width in zip(rings,(.53,.86,.87,.68,.35)):
            row = []
            crown = Vector(self.points[ring[0]])
            for index in range(5):
                along = index/2-1
                flank = Vector(self.points[ring[1 if along>0 else 7]])
                point = crown.lerp(flank, width*abs(along)) + outward*.00045
                row.append(self.vert(point,self.weights[ring[0]]))
            rows.append(row)
        for lower,upper in zip(rows,rows[1:]):
            for i in range(4):
                self.face([lower[i],lower[i+1],upper[i+1],upper[i]],
                          [(i/4,0),((i+1)/4,0),((i+1)/4,1),(i/4,1)],nail=True)

    def build(self, collection, skin, nail):
        name = "Hand."+self.side
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([self.world(co) for co in self.points],[],self.faces)
        mesh.materials.append(skin)
        mesh.materials.append(nail)
        mesh.update()
        uv = mesh.uv_layers.new(name="Hand UV")
        for face,coords in zip(mesh.polygons,self.uvs):
            face.use_smooth = True
            face.material_index = int(face.index in self.nails)
            for corner,st in zip(face.loop_indices,coords):
                uv.data[corner].uv = st
        tint = mesh.color_attributes.new(name="Hand tint",type="FLOAT_COLOR",domain="POINT")
        mesh.color_attributes.active_color = tint
        nail_vertices = {vertex for idx in self.nails for vertex in self.faces[idx]}
        for i,(x,y,z) in enumerate(self.points):
            palm = (1 if y < 0 else 0)*max(0,min(1,z/.03))
            tip = max(0,min(1,(z-.126)/.057))
            mottling = .009*math.sin(x*931+y*752)*math.cos(z*631)
            colour = (.240+.040*palm+.038*tip+mottling,
                      .125+.015*palm+.003*tip+mottling*.65,
                      .069+.012*palm+.014*tip+mottling*.42,1)
            if i in nail_vertices:
                colour = (.31,.182,.137,1)
            tint.data[i].color = colour
        obj = bpy.data.objects.new(name,mesh)
        collection.objects.link(obj)
        obj["hand_side"] = self.side
        obj["palm_width_m"] = .096
        obj["middle_length_m"] = self.digit_lengths["middle"]
        obj["hand_length_m"] = .107 + self.digit_lengths["middle"]
        return obj


def restore_wrist_weights(obj, model):
    """Keep wrist skinning continuous after simplification, without touching the thumb base."""
    palm = obj.vertex_groups[model.hand]
    forearm = obj.vertex_groups["forearm."+model.side]
    anchors = {palm.index,forearm.index}
    for vertex in obj.data.vertices:
        z = (vertex.co-model.wrist).dot(model.long)
        if z >= .043 or any(group.weight > 0 and group.group not in anchors for group in vertex.groups):
            continue
        fade = min(1,max(0,(z+.013)/.056))
        fade = fade*fade*(3-2*fade)
        palm.add([vertex.index],fade,"REPLACE")
        forearm.add([vertex.index],1-fade,"REPLACE")
