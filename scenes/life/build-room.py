"""Build the illustrated reading room and export its web geometry."""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

SOURCE = Path(__file__).resolve().parent
OUT = SOURCE.parents[1] / "docs" / "life" / "assets"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rng = random.Random(37)
static_objects = []


def rgb(hex_value):
    srgb = [int(hex_value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4 for c in srgb)


def material(name, color, roughness=.67, metal=0, emission=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    mat.diffuse_color = (*rgb(color), 1)
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    if emission:
        shader.inputs["Emission Color"].default_value = mat.diffuse_color
        shader.inputs["Emission Strength"].default_value = emission
    return mat


walnut = material("Walnut", "9b623e", .81)
trim = material("Wood molding", "69412d", .86)
dark = material("Wood recess", "493025", .95)
floor = material("Floorboards", "ac7349", .92)
floor_shades = [floor, material("Floorboards honey", "b17b50", .92),
                material("Floorboards umber", "a26943", .92)]
plaster = material("Plaster", "c6ab91", .96)
ceiling = material("Ceiling", "a38a77", .96)
gold = material("Brass", "ad7b48", .73, .08)
gold_light = material("Book gold", "9f7b4b", .62)
lampshade = material("Lampshade", "e3b87b", .84, emission=.82)
bulb = material("Filament", "ffbd73", .82, emission=1.9)
linen = material("Chair linen", "656858", .93)
rug = material("Rug", "515753", .93)
rug_border = material("Rug border", "bf9b69", .90)
paper = material("Paper edges", "b19272", .84)
leathers = [material("Book leather " + str(i), color, .7) for i, color in enumerate(
    ("873e2d", "634637", "47625e", "72734f", "ad794e", "526473", "956047", "606546", "aa8b66", "5e493f")
)]
special = material("Selected book", "87312a", .59)
sizes = {floor: 1.7, walnut: 1.45, trim: 1.8, dark: 1.55, plaster: 1.45, ceiling: 1.6}


def place(obj, name, mat, static=True):
    obj.name = name
    obj.data.materials.append(mat)
    if static:
        static_objects.append(obj)
    return obj


def box(name, pos, size, mat, bevel=0, static=True):
    x, y, z = (v / 2 for v in size)
    verts = [(-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z),
             (-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z)]
    faces = [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    scale = sizes.get(mat, 1)
    for face, axes in zip(mesh.polygons, ((0,1),(0,1),(0,2),(1,2),(0,2),(1,2))):
        for loop in face.loop_indices:
            v = mesh.vertices[mesh.loops[loop].vertex_index].co
            uv.data[loop].uv = tuple((v[a] + pos[a]) / scale for a in axes)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = pos
    if bevel:
        mod = obj.modifiers.new("Soft edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.harden_normals = True
    return place(obj, name, mat, static)


def cylinder(name, pos, radius, depth, mat, vertices=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=pos)
    obj = place(bpy.context.object, name, mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = len(polygon.vertices) == 4
    return obj


def beam(name, start, end, width, mat, bevel=.008):
    a, b = Vector(start), Vector(end)
    direction = b - a
    obj = box(name, (a + b) / 2, (width, width, direction.length), mat, bevel)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    return obj


def arch(name, axis, center, spring, radius, width, near, far, mat, rise=None):
    verts = []
    rise = radius if rise is None else rise
    segments = 24
    for depth in (near, far):
        for index in range(segments + 1):
            angle = math.pi * index / segments
            for r in (radius, radius + width):
                a = center + r * math.cos(angle)
                z = spring + (rise + r - radius) * math.sin(angle)
                verts.append((a, depth, z) if axis == "y" else (depth, a, z))
    stride = 2 * (segments + 1)
    faces = []
    for i in range(0, stride - 2, 2):
        faces.extend(((i,i+1,i+3,i+2), (stride+i,stride+i+2,stride+i+3,stride+i+1),
                      (i,i+2,stride+i+2,stride+i), (i+1,stride+i+1,stride+i+3,i+3)))
    faces.extend(((0,stride,stride+1,1),(stride-2,stride-1,2*stride-1,2*stride-2)))
    if axis == "x":
        faces = [face[::-1] for face in faces]
    return mesh_object(name, verts, faces, mat)


def mesh_object(name, verts, faces, mat, static=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return place(obj, name, mat, static)


def area(name, pos, target, color, power, size, size_y=None):
    light = bpy.data.lights.new(name, "AREA")
    light.energy = power
    light.color = rgb(color)
    light.shape = "DISK" if size_y is None else "RECTANGLE"
    light.size = size
    if size_y is not None:
        light.size_y = size_y
    obj = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def sconce(x, y, z):
    box("Sconce backplate", (x, y + .03, z - .1), (.20, .065, .33), gold, .022)
    beam("Sconce arm", (x,y,z-.18), (x,y-.24,z-.11), .055, gold)
    cylinder("Sconce base", (x,y-.23,z-.08), .11, .045, gold)
    box("Warm sconce", (x,y-.23,z+.055), (.14,.14,.22), lampshade, .018)
    box("Sconce cap", (x,y-.23,z+.176), (.177,.177,.025), gold, .007)
    area("Warm pool", (x, y-.43, z+.02), (x, y-.13, z-1), "ffc18b", 71, .63)


# The first view looks past the foot of the stair toward the upper shelves.
box("Ground", (0,-.7,-.12), (8.2,11.2,.22), dark)
for column in range(20):
    x = -3.895 + column * .41
    joints = [-6.3] + [-5.95 + column % 4 * .42 + i * 2.05 for i in range(6)
                      if -5.95 + column % 4 * .42 + i * 2.05 < 4.90] + [4.90]
    for row, (near, far) in enumerate(zip(joints, joints[1:])):
        box("Floor plank", (x,(near+far)/2,-.010), (.403,far-near-.007,.020),
            floor_shades[(column + row * 2) % len(floor_shades)])
box("Ceiling", (0,-.7,5.78), (8.2,11.2,.16), ceiling)
box("West wall", (-4.10,-.7,2.83), (.19,11.2,5.75), plaster)
box("North wall below the library", (0,4.77,1.10), (8.3,.2,2.20), plaster)
box("South wall", (0,-6.25,2.84), (8.3,.17,5.75), plaster)

for x in (-3.99, 3.99):
    box("Side baseboard", (x,-.7,.115), (.10,11.1,.23), trim, .008)
    box("Side cornice", (x,-.7,5.50), (.18,11.1,.19), trim, .018)
for y in (-6.12, 4.63):
    box("End baseboard", (0,y,.115), (8.0,.12,.23), trim, .008)
for y in (-6.12, 9.39):
    box("End cornice", (0,y,5.50), (8.0,.18,.19), trim, .018)

for y in (-4.75,-2.90,-1.05,.80,2.65,4.49):
    box("Ceiling joist", (0,y,5.60), (8.10,.20,.27), dark, .012)
for y in (-4.9,-3.5,-2.1,-.7,.7,2.1,3.5):
    box("West wainscot", (-3.96,y,.56), (.12,1.34,1.04), walnut, .010)
    for z in (.20,.95):
        box("West panel molding", (-3.884,y,z), (.033,1.26,.04), trim, .007)
    for py in (y-.61, y+.61):
        box("West panel molding", (-3.884,py,.565), (.035,.036,.78), trim, .007)
box("West chair rail", (-3.88,-.7,1.13), (.16,10.9,.10), trim, .012)

# A small botanical print on the wall beside the stairs.
matboard = material("Picture mat", "d7b591", .92)
ink = material("Picture ink", "736048", .98)
box("Botanical print frame", (-3.976,.05,3.03), (.09,.82,.94), trim, .018)
box("Botanical print paper", (-3.925,.05,3.03), (.016,.70,.82), matboard)
beam("Drawn stem", (-3.912,-.05,2.76), (-3.912,.16,3.32), .012, ink, 0)
for offset, side in ((0,-1), (.08,1), (.18,-1), (.27,1), (.36,-1), (.43,1)):
    start_print = (-3.909,-.05+offset*.38,2.79+offset)
    end_print = (-3.909,start_print[1]+side*.105,start_print[2]+.105)
    beam("Drawn leaf", start_print, end_print, .027, ink, .012)

# Single reading window, with its far jamb just ahead of the gallery floor.
center, radius, spring, rise, sill = -.055, 1.685, 3.52, 1.03, .96
near, far = center - radius, center + radius
for lo, hi in ((-6.30,near), (far,4.87)):
    box("East pier", (4.10,(lo+hi)/2,2.85), (.18,hi-lo,5.75), plaster)
box("Wall below window", (4.10,center,sill/2), (.18,2*radius,sill), plaster)
# Solid reveal, including the underside of the arch seen obliquely from the doorway.
profile = [(center + radius * math.cos(j*math.pi/48),
            spring + rise * math.sin(j*math.pi/48)) for j in range(49)]
verts = [(x,y,z) for x in (4.01,4.19) for y,bottom in profile for z in (bottom,5.725)]
stride = 2*len(profile)
faces = []
for i in range(0,stride-2,2):
    faces.extend(((i,i+2,i+3,i+1), (stride+i,stride+i+1,stride+i+3,stride+i+2),
                  (i,stride+i,stride+i+2,i+2)))
mesh_object("Plaster arch reveal", verts, faces, plaster)
for label, r, h, width, front, back, mat in (
    ("Window casing", radius-.012, rise-.012, .117, 3.945, 4.16, trim),
    ("Inner sash", radius-.044, rise-.044, .045, 4.005, 4.12, walnut),
):
    arch(label, "x", center, spring, r, width, front, back, mat, h)
    for side in (-1,1):
        box(label + " jamb", ((front+back)/2,center+side*(r+width/2),(sill+spring)/2),
            (back-front,width,spring-sill), mat)
box("Window sill apron", (3.955,center,sill-.086), (.13,2*radius+.17,.14), trim, .012)
box("Reading window sill", (3.91,center,sill), (.49,2*radius+.31,.085), walnut, .014)
for height in (2.06, spring):
    box("Sash crossbar", (4.066,center,height), (.052,2*radius-.08,.055), trim, .005)
for offset in (-radius/3,radius/3):
    top = spring + (rise-.04) * math.sqrt(1 - (offset/(radius-.04))**2)
    box("Sash mullion", (4.075,center+offset,(sill+top)/2), (.049,.042,top-sill), trim, .004)
area("Rain window fill", (3.8,center,2.65), (.0,center,.6), "a3ccff", 420, 3.15, 2.48)

# A small trailing plant grounds the sill at desk height.
pot = material("Ochre stoneware", "bb8b67", .88)
foliage = material("Ivy", "67734a", .92)
new_leaf = material("Ivy tips", "889251", .93)
px, py, pz = 3.86, 1.02, sill+.043
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=.105, radius2=.15, depth=.23,
                                location=(px,py,pz+.115))
place(bpy.context.object, "Stoneware planter", pot)
cylinder("Planter lip", (px,py,pz+.227), .157, .035, pot, 24)
cylinder("Potting soil", (px,py,pz+.247), .139, .009, dark, 24)
for n, (dx,dy,drop) in enumerate(((-.40,-.17,.43),(-.31,.27,.24),(.07,-.32,.05),
                                  (-.19,-.31,.18),(-.10,.18,-.16),(.05,.30,-.10),
                                  (-.14,-.15,-.22),(.04,-.10,-.18))):
    last = Vector((px,py,pz+.24))
    for j in range(1,6):
        t = j/5
        tip = Vector((px+dx*t,py+dy*t,pz+.24+.15*math.sin(t*math.pi)-drop*t*t))
        beam("Ivy stem", last, tip, .009, foliage, 0)
        side = 1 if (j+n)%2 else -1
        # A folded, broad leaf with a pointed tip and curved shoulders.
        axis = Vector((-.067,side*.109,-.102 if drop > 0 else -.036))
        wing = Vector((.016,side*.040,.060)) * (1.13 - .18*t)
        mid = tip + .44*axis
        points = [tip, tip+.14*axis+.78*wing, mid+wing, tip+axis,
                  mid-wing, tip+.14*axis-.78*wing, mid+Vector((-.025,0,.012))]
        mesh_object("Folded ivy leaf", points, [(0,1,6),(1,2,6),(2,3,6),(3,4,6),(4,5,6),(5,0,6)],
                    new_leaf if (j+n)%3==0 else foliage)
        last = tip

# Rain, distant ridges and the street sit at different distances from the sash.
sky_mat = material("Rain sky", "ffffff", 1, emission=.8)
sky_rows = [(-18,"55718c"), (1.1,"55718c"), (3.4,"385d82"), (7.5,"203c60"), (18,"142945"), (60,"142945")]
sky = mesh_object("Rain sky", [(16,y,z) for z,_ in sky_rows for y in (-80,80)],
                  [(i,i+2,i+3,i+1) for i in range(0,2*len(sky_rows)-2,2)], sky_mat, False)
tones = sky.data.color_attributes.new(name="Sky tones", type="FLOAT_COLOR", domain="POINT")
for i, tone in enumerate(tones.data):
    tone.color = (*rgb(sky_rows[i//2][1]),1)
tree = sky_mat.node_tree
colors = tree.nodes.new("ShaderNodeVertexColor")
colors.layer_name = tones.name
for input_name in ("Base Color","Emission Color"):
    tree.links.new(colors.outputs["Color"],tree.nodes.get("Principled BSDF").inputs[input_name])

ridge = material("Distant ridge", "304865", .95, emission=.65)
facade = material("Town facade", "293e53", .94, emission=.6)
slate = material("Slate roof", "1c3148", .92, emission=.6)
eaves = material("Roof trim", "172a40", .92, emission=.6)
lit = material("Town lamplight", "d8a767", .86, emission=.9)
dormant = material("Town pane", "3b5469", .9, emission=.55)
ridge_points = [(13,y,z) for y in range(-64,65) for z in (-12, 2.55+.54*math.sin(y*.34)+.31*math.cos(y*.83))]
mesh_object("Rain-softened hills", ridge_points, [(i,i+1,i+3,i+2) for i in range(0,len(ridge_points)-2,2)], ridge)
street = -23
for i in range(18):
    width = rng.uniform(1.95,2.82)
    wall = rng.uniform(.84,1.51)
    pitch = rng.uniform(.54,1.05)
    x = rng.uniform(7.6,8.95)
    y = street + width/2
    street += width + .19
    box("House front", (x+.88,y,(wall-9)/2), (1.76,width,wall+9), facade)
    # Vary the ridge orientation along the street.
    cross_gable = i%3==1
    half, length = (width/2+.09,1.98) if cross_gable else (.97,width+.14)
    roof = [(run,side,z) for run in (-length/2,length/2)
            for side,z in ((-half,0),(0,pitch),(half,0))]
    canopy = mesh_object("Pitched roof", roof, [(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2)], slate)
    canopy.location = (x+.88,y,wall)
    canopy.rotation_euler.z = 0 if cross_gable else math.pi/2
    canopy.data.materials.append(eaves)
    canopy.data.polygons[3].material_index = 1
    box("Eaves line", (x-.026,y,wall-.008), (.065,width+.10,.055), eaves)
    if i%3!=0:
        box("Chimney", (x+.90,y+width*.28,wall+pitch*.84), (.16,.18,.68), eaves)
    for j, offset in enumerate((-.29,.26)):
        wy = y+width*offset
        box("Window recess", (x-.014,wy,wall-.38), (.026,.238,.37), eaves)
        pane = lit if (2*i+j)%5 in (1,2) else dormant
        for side in (-1,1):
            box("Town casement", (x-.032,wy+side*.054,wall-.37), (.012,.088,.284), pane)

# A small landmark on the farther ridge breaks the repeated eave heights.
tx, ty = 11.6, 10.5
box("Distant tower", (tx,ty,1.21), (.86,.88,3.78), facade)
box("Belfry cornice", (tx,ty,3.10), (.98,1.00,.09), eaves)
for offset in (-.18,.18):
    box("Belfry opening", (tx-.44,ty+offset,2.80), (.018,.15,.32), slate)
tower_roof = [(tx+dx,ty+dy,3.13) for dx,dy in ((-.53,-.54),(.53,-.54),(.53,.54),(-.53,.54))]
tower_roof.append((tx,ty,4.22))
mesh_object("Tower spire", tower_roof, [(0,1,4),(1,2,4),(2,3,4),(3,0,4)], slate)
box("Street below the sill", (11,0,-1.86), (14,58,.08), facade)

# Wooden staircase, handrail, and balcony.
start, tread, rise, count = -1.90, .272, .18, 13
stair_x = -2.45
end = start + tread * count
upper = rise * count
for i in range(count):
    z = (i+1)*rise
    y = start + (i+.5)*tread
    box("Stair structure", (stair_x,y,(z-.045)/2), (1.52,tread+.002,z-.045), dark, .004)
    box("Stair tread", (stair_x,y-.027,z-.026), (1.65,tread+.052,.057), walnut, .016)
    box("Nosing", (stair_x,y-tread/2-.047,z-.041), (1.66,.033,.041), trim, .009)
box("Upper gallery floor", (0,2.57,upper-.105), (7.94,1.88,.207), floor, .012)
box("Gallery fascia", (0,1.62,upper-.120), (8.0,.185,.26), walnut, .018)
box("Gallery apron", (0,1.52,upper-.295), (7.93,.095,.095), trim, .013)

# Continue the upper floor behind the original arcade. At the far end, the
# opening meets the bedroom module at its door origin (-3.20, 9.49, upper).
box("Library subfloor", (0,6.495,upper-.106), (8.17,5.99,.17), dark)
for i in range(20):
    x = -3.895 + i*.41
    joints = (3.51, 4.40 + i % 3 * .36, 6.35 + i % 3 * .36, 8.24 + i % 3 * .24, 9.49)
    for j, (near, far) in enumerate(zip(joints, joints[1:])):
        box("Library floorboard", (x,(near+far)/2,upper-.012), (.404,far-near-.007,.024),
            floor_shades[(i+j*2) % len(floor_shades)], .002)
box("Library ceiling", (0,7.17,5.78), (8.38,4.56,.16), ceiling)
for x in (-4.10, 4.10):
    box("Library side wall", (x,7.17,4.02), (.19,4.66,3.38), plaster)
    box("Library side molding", (math.copysign(3.978,x),7.17,upper+.10), (.099,4.56,.20), trim, .01)
for lo, hi in ((-4.20,-3.80),(-2.60,4.20)):
    box("Library end wall", ((lo+hi)/2,9.51,4.025), (hi-lo,.18,3.37), plaster)
box("Library doorway header", (-3.20,9.51,5.115), (1.2,.18,1.19), plaster)
for y in (5.24,7.45,9.31):
    box("Library ceiling joist", (0,y,5.60), (8.12,.19,.26), dark, .012)
for y in (5.13,7.52):
    cylinder("Library pendant stem", (-.65,y,5.43), .024,.55,gold)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=.23, radius2=.119, depth=.21,
                                    location=(-.65,y,5.12))
    place(bpy.context.object,"Library pendant shade",trim)
    cylinder("Library pendant diffuser", (-.65,y,5.018), .208,.022,lampshade,24)
    area("Library pendant pool", (-.65,y,4.99), (-.65,y,upper), "ffdaaa", 118, 1.2)
for x in (-3.28,-1.62):
    for i in range(0,count,2):
        y = start + (i+.5)*tread
        z = (i+1)*rise
        size = .125 if i in (0,12) else .050
        box("Stair baluster", (x,y,z+.422), (size,size,.844), gold if size < .1 else trim, .009)
    beam("Stair handrail", (x,start+.10,1.07), (x,end-.016,upper+.84), .095, walnut, .014)
    for y,z in ((start+.13,1.025),(end-.14,upper+.91)):
        cylinder("Newel cap", (x,y,z), .079,.052, gold)
for xa, xb in [(-3.95,-3.32),(-1.58,3.92)]:
    box("Balcony handrail", ((xa+xb)/2,1.65,upper+.90), (xb-xa,.115,.09), walnut, .017)
    box("Balcony bottom rail", ((xa+xb)/2,1.65,upper+.14), (xb-xa,.065,.065), trim, .008)
    for i in range(1,math.ceil((xb-xa)/.19)):
        x=xa+i*.19
        box("Gallery baluster", (x,1.65,upper+.50), (.036,.037,.76), gold, .004)
    for x in (xa, xb):
        box("Gallery post", (x,1.65,upper+.48), (.13,.13,.96), trim, .012)
        cylinder("Gallery post finial", (x,1.65,upper+.986), .079,.04, gold)

# Individual books on the most visible row, grouped static scenery elsewhere.
book_parent = bpy.data.objects.new("PullBook", None)
bpy.context.scene.collection.objects.link(book_parent)


def add_book(x, y, z, w, h, depth, mat, selected=False):
    target = not selected
    parts = [
        box("Book block", (x,y+.014,z+h/2), (w-.009,depth-.024,h-.018), paper, 0, target),
        box("Book spine", (x,y-depth/2+.009,z+h/2), (w,.028,h), mat, .005 if selected else 0, target),
    ]
    for dx in (-w/2+.003, w/2-.003):
        parts.append(box("Book cover", (x+dx,y+.006,z+h/2), (.007,depth,h), mat, 0, target))
    if selected or rng.random() < .38:
        for zz in (z+h*.19, z+h*.77, z+h*.82):
            parts.append(box("Spine rule", (x,y-depth/2-.007,zz), (w*.75,.005,.007), gold_light, 0, target))
    if selected:
        book_parent.location = (x,y,z)
        bpy.context.view_layer.update()
        for part in parts:
            part.parent = book_parent
            part.location -= book_parent.location


def bookcase(x, base, height, arched=False, selection=False, y=3.82):
    width = 1.25
    top = base+height
    box("Bookcase recess", (x,y+.30,base+height/2), (width,.055,height), dark)
    for side in (-1,1):
        sx=x+side*width/2
        box("Bookcase pilaster", (sx,y,base+height/2), (.102,.60,height), trim, .010)
        box("Pilaster inset", (sx,y-.306,base+height/2), (.041,.03,height-.17), walnut, .006)
    levels = [base+.15+i*.556 for i in range(4)]
    for index, level in enumerate(levels):
        box("Book shelf", (x,y-.005,level), (width,.609,.065), walnut, .008)
        box("Shelf edge", (x,y-.328,level), (width,.04,.044), trim, .006)
        if index == 3 and not arched:
            continue
        cursor = x-width*.45
        while cursor < x+width*.39:
            w = rng.uniform(.065,.133)
            if selection and index == 2 and cursor < x+.045 < cursor+w:
                w = .134
                add_book(cursor+w/2, y-.158, level+.038, w, .445, .29, special, True)
            elif rng.random() > .12:
                add_book(cursor+w/2,y-rng.uniform(.073,.118),level+.038,w,rng.uniform(.265,.443),rng.uniform(.207,.29),rng.choice(leathers))
            cursor += w+rng.uniform(.008,.027)
    if arched:
        arch("Library arch","y",x,top-.62,.59,.10,y-.384,y-.24,trim)
        arch("Library arch bead","y",x,top-.62,.615,.026,y-.402,y-.366,gold)
    box("Bookcase cornice", (x,y-.06,top+.032), (width+.15,.70,.11), trim, .014)


for x in (-3.21,-1.93,-.65,.63,1.91,3.19):
    if x != -.65:
        bookcase(x,upper,2.70,True,x==.63)
for x in (-1.91,.65,1.93,3.21):
    bookcase(x,.03,2.15)

# Frame the aisle in the same molding as the original book wall.
passage_x = -.65
for x in (passage_x-.624, passage_x+.624):
    box("Aisle jamb", (x,3.69,upper+1.05), (.105,.61,2.10), trim, .012)
arch("Aisle arch", "y", passage_x, upper+2.08, .57,.12,3.438,4.04,trim)
arch("Aisle arch bead", "y", passage_x, upper+2.08, .588,.023,3.409,3.447,gold)
box("Aisle cornice", (passage_x,3.79,upper+2.78), (1.37,.74,.13), trim, .012)
box("Aisle oak threshold", (passage_x,3.78,upper+.008), (1.11,.66,.018), walnut, .006)

# Rows two and three flank the main aisle. Row three reserves its left bay for the bedroom.
for x in (-3.21,-1.93,.63,1.91,3.19):
    bookcase(x,upper,2.30,y=6.55)
    box("Paneled bookcase back", (x,6.894,upper+1.16), (1.12,.046,2.10), walnut, .014)
    for z in (upper+.65,upper+1.63):
        box("Bookcase back inset", (x,6.921,z), (.91,.028,.79), trim, .014)
for x in (-1.93,-.65,.63,1.91,3.19):
    bookcase(x,upper,2.42,True,y=9.05)

# A narrow glazed door occupies one bay under the gallery.
door_x = -.63
door_paint = material("Door enamel", "44655c", .68)
door_glass = material("Amber door glass", "d8af75", .49, emission=.55)
storage_door = box("StorageDoor", (door_x,3.78,1.035), (1.06,.09,2.05), door_paint, .012, False)
for side in (-1,1):
    box("Door jamb", (door_x+side*.577,3.75,1.06), (.102,.22,2.12), trim, .012)
box("Door lintel", (door_x,3.74,2.095), (1.26,.25,.115), trim, .014)
box("Door sill", (door_x,3.67,.023), (1.18,.29,.046), walnut, .008)
for z,h in ((.60,.78),(1.57,.53)):
    box("Raised door molding", (door_x,3.715,z), (.78,.054,h), dark, .014)
    box("Door inset", (door_x,3.683,z), (.70,.024,h-.082),
        door_paint if z < 1 else door_glass, .010)
for offset in (-.124,.124):
    box("Door glazing bar", (door_x+offset,3.660,1.57), (.022,.023,.46), trim)
box("Door glazing rail", (door_x,3.660,1.57), (.70,.023,.025), trim)
box("Door lock plate", (door_x+.408,3.704,1.01), (.079,.045,.19), gold, .013)
box("Door handle", (door_x+.362,3.659,1.035), (.144,.066,.032), gold_light, .012)
for x in (-3.93,-.01,3.94):
    sconce(x,3.40,3.95)
for x in (-1.28,1.29,3.86):
    sconce(x,3.45,1.68)

# Small reading station below the balcony, visible in the foreground.
rug_x, rug_y = .44, -2.34
box("Woven rug", (rug_x,rug_y,.008), (3.71,4.35,.012), rug)
for margin in (.12, .21):
    half_width, half_depth = 3.71 / 2 - margin, 4.35 / 2 - margin
    for side in (-1, 1):
        box("Rug border across", (rug_x,rug_y+side*half_depth,.014), (2*half_width,.018,.002), rug_border)
        box("Rug border along", (rug_x+side*half_width,rug_y,.014), (.018,2*half_depth,.002), rug_border)
for x in (2.14,3.32):
    for y in (-2.13,-.94):
        box("Desk leg", (x,y,.39), (.115,.115,.78), trim, .014)
box("Desk apron", (2.73,-1.535,.675), (1.37,1.35,.15), dark, .016)
box("Desk top", (2.73,-1.535,.792), (1.48,1.43,.098), walnut, .027)
box("Writing blotter", (2.58,-1.48,.850), (.55,.60,.016), leathers[3], .020)
box("Open linen cover", (2.58,-1.48,.865), (.462,.35,.012), leathers[0], .004)
for side in (-1,1):
    profile = [(0,.010),(.038,.034),(.108,.043),(.172,.031),(.221,.018),(.221,0),(0,0)]
    pages = [(2.58+side*x,y,.871+z) for y in (-1.642,-1.318) for x,z in profile]
    count = len(profile)
    faces = [tuple(reversed(range(count))), tuple(range(count,2*count))]
    for j in range(count):
        k = (j+1)%count
        faces.append((j,k,k+count,j+count))
    mesh_object("Curved book pages", pages, [f[::-1] for f in faces] if side<0 else faces, paper)
box("Ribbon bookmark", (2.60,-1.654,.874), (.014,.064,.003), leathers[0])
cylinder("Desk lamp base", (3.10,-1.25,.871), .145,.058, gold)
cylinder("Desk lamp stem", (3.10,-1.25,1.044), .030,.31, gold)
bpy.ops.mesh.primitive_cone_add(vertices=28,radius1=.232,radius2=.097,depth=.225,location=(3.10,-1.25,1.23))
place(bpy.context.object,"Warm desk shade",lampshade)
cylinder("Desk lamp crown", (3.10,-1.25,1.348), .058,.052, gold)
cylinder("Desk lamp light", (3.10,-1.25,1.121), .052,.035, bulb)
area("Desk pool", (3.10,-1.25,1.099), (2.69,-1.53,.84), "ffd6a0", 32, .32)
for x in (2.40,2.86):
    for y in (-3.04,-2.55):
        box("Chair leg", (x,y,.22), (.057,.059,.44), trim, .009)
box("Chair seat", (2.63,-2.79,.47), (.62,.58,.13), linen, .043)
arch("Chair crest", "y", 2.63, 1.055, .265, .042, -3.112, -3.054, walnut, .102)
for side in (-1,1):
    beam("Chair upright", (2.63+side*.245,-3.022,.48), (2.63+side*.286,-3.083,1.055),
         .044, walnut, .009)
for offset in (-.16,-.055,.055,.16):
    top = 1.055 + .102 * math.sqrt(1 - (offset/.265)**2)
    beam("Chair splat", (2.63+offset*.85,-3.022,.50), (2.63+offset,-3.084,top+.008),
         .027, trim, .006)

area("Amber light on lower room", (.30,-3.05,4.45), (-1.23,.05,1.22), "ffd0a6", 520, 3.2)
area("Gold on upper bookcase", (.75,2.20,4.88), (.78,3.6,3.48), "ffd3a3", 256, 3.1)
area("West bounce", (-3.06,-.90,3.76), (-2.23,.80,1.25), "ffc48d", 96, 2.0)
area("Cold room fill", (1.05,-5,3.10), (.44,.25,1.41), "b3c9ff", 86, 2.4)

# Save editable named objects, lights and cameras before joining the web mesh.
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("Overcast night")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.19,.24,.36,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .22
scene.render.engine = "CYCLES"
scene.cycles.samples = 18
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 3

scene.render.resolution_x = 1440
scene.render.resolution_y = 900
scene.cycles.use_denoising = True
for name, position, target in (
    ("Entry view", (.4,-5.92,1.66), (.66,2.5,2.56)),
    ("Upper gallery view", (-2.4,2.29,3.99), (.48,3.42,3.67)),
    ("Book view", (.68,2.24,3.97), (.66,3.52,3.72)),
):
    lens = bpy.data.cameras.new(name)
    lens.lens = 21 if name == "Entry view" else 27
    cam = bpy.data.objects.new(name, lens)
    scene.collection.objects.link(cam)
    cam.location = position
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    if name == "Entry view":
        scene.camera = cam
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "Reading room - illustrated.blend"))

# Join the static geometry for export, keeping the selected book movable.
bpy.ops.object.select_all(action="DESELECT")
for obj in static_objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = static_objects[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
room = bpy.context.object
room.name = "Reading room"
bpy.ops.object.select_all(action="DESELECT")
room.select_set(True)
sky.select_set(True)
storage_door.select_set(True)
book_parent.select_set(True)
for part in book_parent.children:
    part.select_set(True)
bpy.context.view_layer.objects.active = room
bpy.ops.export_scene.gltf(filepath=str(OUT / "room.glb"), export_format="GLB", use_selection=True,
                          export_apply=True, export_lights=False, export_animations=False)
