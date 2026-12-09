"""UV-stranded sculpted locks for the dark, swept hairstyle."""
import math

import bpy
import numpy as np
from mathutils import Vector


def strand_material(material):
    mat = material("Hair • dark brown, strand relief",(.023,.011,.0057),.63)
    nodes = mat.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Specular IOR Level"].default_value = .23
    size = 512
    u,v = np.meshgrid(np.linspace(0,1,size,endpoint=False),np.linspace(0,1,size,endpoint=False))
    phase = math.tau*(57*u+.63*np.sin(v*math.tau)+.36*np.cos(2*v*math.tau))
    elevation = .075*np.sin(phase)+.027*np.sin(phase*2+v*4)+.022*np.sin(math.tau*(13*u+2*v))
    dy,dx = np.gradient(elevation)
    normals = np.stack((-dx*1.12,-dy*1.12,np.ones_like(dx)),axis=-1)
    normals /= np.linalg.norm(normals,axis=-1,keepdims=True)
    rgba = np.ones((size,size,4),np.float32)
    rgba[:,:,:3] = normals*.5+.5
    image = bpy.data.images.new("Hair • wavy tangent-space strands",width=size,height=size,alpha=False)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    normal = nodes.new("ShaderNodeNormalMap")
    normal.uv_map = "Strand UV"
    mat.node_tree.links.new(texture.outputs["Color"],normal.inputs["Color"])
    mat.node_tree.links.new(normal.outputs["Normal"],shader.inputs["Normal"])
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Dark locks"
    mat.node_tree.links.new(attr.outputs["Color"],shader.inputs["Base Color"])
    return mat


def apply_colour(obj):
    tint = obj.data.color_attributes.new(name="Dark locks",type="FLOAT_COLOR",domain="POINT")
    obj.data.color_attributes.active_color = tint
    for vertex in obj.data.vertices:
        x,y,z = vertex.co
        theta = math.atan2(y-.024,x)
        strand = math.cos(26*theta+79*(z-1.665))
        variation = .93+.14*math.sin(6*theta+(z-1.665)*46)+.11*strand
        tint.data[vertex.index].color = (.026*variation,.0125*variation,.0065*variation,1)


def base_strands(obj,mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    uv = obj.data.uv_layers.new(name="Strand UV")
    for polygon in obj.data.polygons:
        values = []
        for vert in polygon.vertices:
            x,y,z = obj.data.vertices[vert].co
            u = math.atan2(y-.024,x)/math.tau+.5
            v = math.atan2(math.hypot(x,y-.024),z-1.665)/math.pi
            values.append((u+.12*v,v))
        wraps = max(u for u,v in values)-min(u for u,v in values)>.55
        for loop,(u,v) in zip(polygon.loop_indices,values):
            uv.data[loop].uv = (u+1 if wraps and u<.55 else u,v)
    apply_colour(obj)


# Each swept lock becomes a narrow ridged clump with a freely tapered end.
LOCKS = [
    ((-.006,-.026,1.778),(-.057,-.061,1.778),(-.083,-.075,1.700),(-.078,-.090,1.660),.010),
    ((-.009,-.042,1.768),(-.061,-.075,1.770),(-.083,-.087,1.705),(-.065,-.088,1.671),.009),
    ((-.021,-.051,1.758),(-.073,-.071,1.737),(-.074,-.095,1.689),(-.056,-.092,1.679),.007),
    ((-.025,-.045,1.764),(-.074,-.060,1.741),(-.089,-.048,1.688),(-.090,-.033,1.643),.008),
    ((-.032,-.027,1.759),(-.092,-.033,1.720),(-.095,-.023,1.682),(-.088,-.023,1.631),.007),
    ((.011,-.037,1.775),(.053,-.045,1.775),(.091,-.034,1.690),(.088,-.026,1.646),.010),
    ((.018,-.018,1.777),(.064,-.017,1.760),(.096,-.013,1.677),(.088,-.011,1.633),.009),
    ((.033,.007,1.768),(.076,.005,1.740),(.099,.018,1.669),(.088,.023,1.629),.010),
    ((-.035,.061,1.756),(-.092,.074,1.715),(-.096,.064,1.651),(-.069,.063,1.606),.012),
    ((-.009,.070,1.771),(-.045,.099,1.728),(-.063,.100,1.630),(-.038,.078,1.600),.011),
    ((.007,.071,1.776),(.021,.118,1.723),(.007,.116,1.637),(-.008,.083,1.597),.012),
    ((.028,.062,1.770),(.062,.107,1.716),(.050,.105,1.657),(.027,.077,1.605),.012),
    ((.039,.047,1.761),(.092,.084,1.714),(.093,.074,1.654),(.064,.067,1.612),.011),
]


def clumps(collection,mat):
    positions,faces,uvs = [],[],[]
    around,rows = 7,12
    for start,c1,c2,end,width in LOCKS:
        a,b,c,d = map(Vector,(start,c1,c2,end))
        first = len(positions)
        for row in range(rows):
            t = row/(rows-1)
            one = 1-t
            centre = one**3*a+3*one**2*t*b+3*one*t**2*c+t**3*d
            tangent = (one**2*(b-a)+2*one*t*(c-b)+t**2*(d-c)).normalized()
            shell = Vector((centre.x,centre.y-.019,(centre.z-1.680)*.38)).normalized()
            across = tangent.cross(shell).normalized()
            outward = across.cross(tangent).normalized()
            taper = max(.06,math.sin(math.pi*t*.93)**.64)*(1-.39*t)
            for col in range(around):
                angle = math.tau*col/around
                profile = across*(width*taper*math.sin(angle))
                profile += outward*(.51*width*taper*math.cos(angle))
                positions.append(centre+profile)
                if row:
                    prev = first+(row-1)*around
                    next_col = (col+1)%around
                    faces.append((prev+col,prev+next_col,prev+next_col+around,prev+col+around))
                    uvs.append(((col/around,(row-1)/(rows-1)),((col+1)/around,(row-1)/(rows-1)),
                                ((col+1)/around,t),(col/around,t)))
        for offset,v in ((first,0),(first+(rows-1)*around,1)):
            centre_index = len(positions)
            positions.append(sum(positions[offset:offset+around],Vector())/around)
            cap = [(.5+.22*math.sin(j*math.tau/around),v+.035*math.cos(j*math.tau/around))
                   for j in range(around)]
            for j in range(around):
                next_col = (j+1)%around
                faces.append((offset+j,offset+next_col,centre_index))
                uvs.append((cap[j],cap[next_col],(.5,v)))
    mesh = bpy.data.meshes.new("Swept clumps and loose curls")
    mesh.from_pydata(positions,[],faces)
    mesh.materials.append(mat)
    mesh.update()
    uv = mesh.uv_layers.new(name="Strand UV")
    for polygon,coords in zip(mesh.polygons,uvs):
        polygon.use_smooth = True
        for index,st in zip(polygon.loop_indices,coords):
            uv.data[index].uv = st
    obj = bpy.data.objects.new(mesh.name,mesh)
    collection.objects.link(obj)
    apply_colour(obj)
    return obj
