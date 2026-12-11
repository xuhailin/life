"""Build the reading room and bake lighting: blender -b -t 8 --python build-room.py."""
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


walnut = material("Walnut", "84604b", .42)
trim = material("Wood molding", "774d35", .39)
dark = material("Wood recess", "54392c", .65)
floor = material("Floorboards", "ae8163", .56)
plaster = material("Plaster", "7f8983", .92)
ceiling = material("Ceiling", "72766c", .96)
gold = material("Brass", "987044", .43, .33)
gold_light = material("Book gold", "9f7b4b", .62)
glass = material("Night glass", "1d374c", .41, emission=.49)
glass_light = material("Night highlight", "43617a", .58, emission=.44)
leaves = material("Garden shadow", "17292e", .9)
lampshade = material("Lampshade", "d5a05b", .69, emission=1.22)
bulb = material("Filament", "ffbd73", .53, emission=3.0)
linen = material("Chair linen", "555c4e", .83)
rug = material("Rug", "ffffff", .93)
paper = material("Paper edges", "b19272", .84)
leathers = [material("Book leather " + str(i), color, .7) for i, color in enumerate(
    ("6b2e24", "492e27", "3a4946", "62634d", "7d6647", "4a515e", "785044", "4a4f37", "847358", "45372e")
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


def arch(name, axis, center, spring, radius, width, near, far, mat):
    verts = []
    segments = 24
    for depth in (near, far):
        for index in range(segments + 1):
            angle = math.pi * index / segments
            for r in (radius, radius + width):
                a = center + r * math.cos(angle)
                z = spring + r * math.sin(angle)
                verts.append((a, depth, z) if axis == "y" else (depth, a, z))
    stride = 2 * (segments + 1)
    faces = []
    for i in range(0, stride - 2, 2):
        faces.extend(((i,i+1,i+3,i+2), (stride+i,stride+i+2,stride+i+3,stride+i+1),
                      (i,i+2,stride+i+2,stride+i), (i+1,stride+i+1,stride+i+3,i+3)))
    faces.extend(((0,stride,stride+1,1),(stride-2,stride-1,2*stride-1,2*stride-2)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return place(obj, name, mat)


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
box("Ground", (0,-.7,-.12), (8.2,11.2,.22), floor)
box("Ceiling", (0,-.7,5.78), (8.2,11.2,.16), ceiling)
box("West wall", (-4.10,-.7,2.83), (.19,11.2,5.75), plaster)
box("North wall", (0,4.77,2.82), (8.3,.2,5.75), plaster)
box("South wall", (0,-6.25,2.84), (8.3,.17,5.75), plaster)

for x in (-3.99, 3.99):
    box("Side baseboard", (x,-.7,.115), (.10,11.1,.23), trim, .008)
    box("Side cornice", (x,-.7,5.50), (.18,11.1,.19), trim, .018)
for y in (-6.12, 4.63):
    box("End baseboard", (0,y,.115), (8.0,.12,.23), trim, .008)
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

# Cold daylight is confined to the two east arches.
for lo, hi in [(-6.2,-3.55),(-1.62,-.07),(1.86,4.76)]:
    box("East pier", (4.10,(lo+hi)/2,2.85), (.18,hi-lo,5.75), plaster)
for center in (-2.585,.895):
    r, spring, sill = .965, 3.73, .72
    box("Wall below arch", (4.10,center,sill/2), (.18,1.93,sill), plaster)
    box("Wall above arch", (4.10,center,5.235), (.18,1.93,1.04), plaster)
    positions = []
    for j in range(33):
        angle = math.pi * j / 32
        y = center + r * math.cos(angle)
        positions.extend(((4.008, y, spring + r * math.sin(angle)), (4.008, y, 4.74)))
    infill = bpy.data.meshes.new("Curved wall over arch")
    infill.from_pydata(positions, [], [(i,i+1,i+3,i+2) for i in range(0,64,2)])
    infill.update()
    uv = infill.uv_layers.new(name="UVMap")
    for corner in infill.loops:
        vertex = infill.vertices[corner.vertex_index].co
        uv.data[corner.index].uv = (vertex.y / 1.45, vertex.z / 1.45)
    arch_wall = bpy.data.objects.new("Curved wall over arch", infill)
    bpy.context.scene.collection.objects.link(arch_wall)
    place(arch_wall, "Curved wall over arch", plaster)
    arch("Window crown","x",center,spring,r,.098,3.94,4.14,trim)
    for y in (center-r, center+r):
        box("Arched window jamb", (3.98,y,(spring+sill)/2), (.18,.11,spring-sill), trim, .010)
    box("Stone window sill", (3.92,center,sill), (.36,2.16,.10), walnut, .016)
    box("Rainy night", (4.29,center,2.72), (.045,1.96,4.0), glass)
    box("Moonlit lower glass", (4.264,center,1.41), (.012,1.94,1.24), glass_light)
    for z in (1.57,2.48,3.39):
        box("Window transom", (4.018,center,z), (.08,1.87,.066), dark, .007)
    for y in (center-.47,center,center+.47):
        top = spring + math.sqrt(r*r-(y-center)**2) - .02
        box("Window mullion", (4.017,y,(top+sill)/2), (.078,.056,top-sill), walnut, .007)
    for i in range(9):
        y = center + rng.uniform(-.9,.9)
        z = rng.uniform(.90,1.30)
        beam("Tree silhouette", (4.25,y,.84), (4.24,y+rng.uniform(-.36,.36),z+rng.uniform(.3,1.3)), .032, leaves, 0)
    area("Blue reflection from arch", (3.75,center,2.8), (.05,center+.20,.65), "a3ccff", 324, 1.65, 2.64)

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


def bookcase(x, base, height, arched=False, selection=False):
    y = 3.82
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
    bookcase(x,upper,2.70,True,x==.63)
for x in (-1.91,-.63,.65,1.93,3.21):
    bookcase(x,.03,2.15)
for x in (-3.93,-.01,3.94):
    sconce(x,3.40,3.95)
for x in (-1.28,1.29,3.86):
    sconce(x,3.45,1.68)

# Small reading station below the balcony, visible in the foreground.
box("Woven rug", (.44,-2.34,.008), (3.71,4.35,.012), rug)
for x in (2.14,3.32):
    for y in (-2.13,-.94):
        box("Desk leg", (x,y,.39), (.115,.115,.78), trim, .014)
box("Desk apron", (2.73,-1.535,.675), (1.37,1.35,.15), dark, .016)
box("Desk top", (2.73,-1.535,.792), (1.48,1.43,.098), walnut, .027)
box("Writing blotter", (2.58,-1.48,.850), (.55,.60,.016), leathers[3], .020)
box("Left page", (2.48,-1.48,.867), (.19,.28,.018), paper, .006)
box("Right page", (2.66,-1.48,.869), (.186,.28,.018), paper, .006)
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
box("Chair back", (2.63,-3.04,.81), (.59,.09,.64), trim, .026)
box("Chair back upholstery", (2.63,-2.981,.82), (.47,.047,.47), linen, .031)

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
scene.render.bake.use_pass_color = False
scene.render.bake.margin = 4

scene.render.resolution_x = 1440
scene.render.resolution_y = 900
scene.cycles.use_denoising = True
for name, position, target in (
    ("Entry view", (0,-5.5,1.66), (-.24,2.5,2.63)),
    ("Upper gallery view", (-2.4,2.29,3.99), (.48,3.42,3.67)),
    ("Book view", (.68,2.24,3.97), (.66,3.52,3.72)),
):
    lens = bpy.data.cameras.new(name)
    lens.lens = 27
    cam = bpy.data.objects.new(name, lens)
    scene.collection.objects.link(cam)
    cam.location = position
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    if name == "Entry view":
        scene.camera = cam
texture_nodes = []
for mat, asset in ((walnut,"walnut"), (dark,"walnut"), (trim,"walnut"), (floor,"floor"), (plaster,"plaster")):
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    diffuse = tree.nodes.new("ShaderNodeTexImage")
    diffuse.image = bpy.data.images.load(str(OUT / (asset + "-diffuse.jpg")), check_existing=True)
    diffuse.image.pack()
    tint = tree.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = .44
    tint.inputs[2].default_value = mat.diffuse_color
    tree.links.new(diffuse.outputs["Color"], tint.inputs[1])
    tree.links.new(tint.outputs[0],shader.inputs["Base Color"])
    texture_nodes.append((tree, diffuse, tint))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "Reading room.blend"))
for tree, diffuse, tint in texture_nodes:
    tree.nodes.remove(diffuse)
    tree.nodes.remove(tint)
scene.cycles.samples = 42

# The static model shares a second UV channel for its baked lighting.
bpy.ops.object.select_all(action="DESELECT")
for obj in static_objects:
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for modifier in tuple(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=modifier.name)
bpy.context.view_layer.objects.active = static_objects[0]
bpy.ops.object.join()
room = bpy.context.object
room.name = "Reading room"
uv_layer = room.data.uv_layers.new(name="Lightmap")
room.data.uv_layers.active = uv_layer
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(64), island_margin=.0025, margin_method="FRACTION", correct_aspect=False)
bpy.ops.object.mode_set(mode="OBJECT")
image = bpy.data.images.new("Lighting atlas", width=2048, height=2048)
image.filepath_raw = str(OUT / "lightmap.png")
image.file_format = "PNG"
bake_nodes = {}
for mat in room.data.materials:
    if mat in bake_nodes:
        continue
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    mat.node_tree.nodes.active = node
    bake_nodes[mat] = node
bpy.ops.object.bake(type="DIFFUSE")
image.save()
for mat, node in bake_nodes.items():
    mat.node_tree.nodes.remove(node)
bpy.data.images.remove(image)
room.data.uv_layers.active = room.data.uv_layers[0]
room.data.uv_layers[0].active_render = True

bpy.ops.object.select_all(action="DESELECT")
room.select_set(True)
book_parent.select_set(True)
for part in book_parent.children:
    part.select_set(True)
bpy.context.view_layer.objects.active = room
bpy.ops.export_scene.gltf(filepath=str(OUT / "room.glb"), export_format="GLB", use_selection=True,
                          export_apply=True, export_lights=False, export_animations=False)
