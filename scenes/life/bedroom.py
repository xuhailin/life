"""Build the movable children's bedroom. The door sill is the module origin."""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "objects"))
from craft import bar, box, ellipsoid, lathe, material, rod


bpy.ops.wm.read_factory_settings(use_empty=True)
root = bpy.data.objects.new("Bedroom", None)
bpy.context.collection.objects.link(root)

# Downstream layouts can request the individual, metre-scale furniture assemblies.
parts_path = Path(sys.argv[sys.argv.index("--parts-blend")+1]) if "--parts-blend" in sys.argv else None
assigned_parts = set()


def finish_part(name):
    if parts_path:
        for obj in bpy.context.scene.objects:
            if obj.type in {"MESH", "LIGHT"} and obj not in assigned_parts:
                obj["bedroomPart"] = name
                assigned_parts.add(obj)


pine = material("Bedroom painted wood", "eae7e0", .76)
edge = material("Bedroom putty trim", "c9c3b8", .84)
plaster = material("Bedroom warm white plaster", "f0eee9", .94)
ash = material("Bedroom pale ash floor", "ded2bf", .87)
ash_light = material("Bedroom pale ash highlights", "e6dbc9", .87)
panel = material("Bedroom soft white panel", "e0e0db", .91)
ink = material("Bedroom slate accent", "637481", .92)
cream = material("Bedroom ivory cotton", "f2eee6", .96)
linen = material("Bedroom oatmeal linen", "d3ccbc", .95)
sage = material("Bedroom pale sage", "aab5a6", .95)
amber = material("Bedroom muted ochre", "c3a76e", .91)
rust = material("Bedroom muted terracotta", "b97a66", .9)
brass = material("Bedroom brushed brass", "baa27b", .52, .28)
rug_wool = material("Bedroom sage rug wool", "829485", .98)
rug_binding = material("Bedroom rug cotton binding", "ddd8c5", .96)
denim = material("Bedroom washed denim", "627e91", .95)
mist = material("Bedroom cloud blue cotton", "a2b8bd", .96)
beech = material("Bedroom natural beech", "b99b7a", .87)
drawing_paper = material("Warm sketch paper", "e3d9c5", .98)

# The shell has an open doorway and a real window reveal. The opening in the
# library only needs to align with the sill and face the module's front.
left, right, depth, height = -1.07, 3.57, 4.36, 2.78
width = right-left
center = (left+right)/2
box("Bedroom floor", (center,depth/2,-.092), (width+.12,depth,.163), edge, .01)
for i in range(14):
    x = left + (i+.5)*width/14
    joint = 1.05 + i % 4*.54
    for j, (near, far) in enumerate(((0,joint),(joint,depth))):
        wood = ash_light if (i+j*2) % 4 == 0 else ash
        box("Whitewashed floorboard", (x,(near+far)/2,-.011), (width/14-.006,far-near-.006,.022), wood, .003)
for x, paint in ((left,plaster),(right,panel)):
    box("Bedroom side wall", (x,depth/2,height/2), (.13,depth,height), paint)
    box("Bedroom skirting", (x+math.copysign(.083,center-x),depth/2,.09), (.07,depth,.18), edge, .008)
for lo, hi in ((left,-.58),(.58,right)):
    box("Bedroom front wall", ((lo+hi)/2,.07,height/2), (hi-lo,.14,height), plaster)
box("Bedroom door header", (0,.07,2.465), (1.18,.14,.63), plaster)
box("Bedroom ceiling", (center,depth/2,height), (width+.13,depth,.12), plaster)
for y in (1.12,3.33):
    box("Bedroom ceiling beam", (center,y,height-.09), (width,.10,.13), edge, .012)

for x in (-.58,.58):
    box("Bedroom door casing", (x,.015,1.08), (.092,.28,2.16), edge, .011)
box("Bedroom door lintel", (0,.015,2.17), (1.26,.26,.105), pine, .013)
box("Bedroom sill", (0,.008,.012), (1.16,.24,.024), pine, .007)
box("Open bedroom door", (-.575,.55,1.045), (.072,1.03,2.06), pine, .014)
for z,h in ((.55,.69),(1.50,.76)):
    box("Door panel", (-.533,.55,z), (.025,.76,h), panel, .013)
box("Bedroom door handle", (-.483,.97,1.04), (.09,.13,.046), brass, .015)
finish_part("old-shell")

# Pencil marks and dates on the narrow wall between the jamb and the desk.
box("Beech growth chart", (.708,.153,1.18), (.136,.024,1.04), ash, .007)
for cm in range(70,171,5):
    tick_width = .040 if cm%10 == 0 else .021
    box("Ruler tick", (.767-tick_width/2,.167,cm/100), (tick_width,.003,.0035), beech)
for z, month in ((1.117,"03"),(1.149,"08"),(1.178,"12")):
    bar("Height pencil mark", (.662,.169,z), (.706,.169,z+.003), .003,.003,ink)
    bpy.ops.object.text_add(location=(.736,.170,z+.002), rotation=(math.pi/2,0,math.pi))
    note = bpy.context.object
    note.data.body = month
    note.data.size = .024
    note.data.materials.append(ink)
    bpy.ops.object.convert(target="MESH")
    bpy.context.object.name = "Pencilled month " + month
finish_part("growth-chart")

window_x, window_width = .54, 2.80
window_left, window_right = window_x-window_width/2, window_x+window_width/2
sill, window_top = .55, 1.77
window_height = window_top-sill
window_mid = (sill+window_top)/2
for lo, hi in ((left,window_left),(window_right,right)):
    box("Window side pier", ((lo+hi)/2,depth,height/2), (hi-lo,.15,height), plaster)
box("Wall beneath window", (window_x,depth,sill/2), (window_width,.15,sill), plaster)
box("Wall above window", (window_x,depth,(window_top+height)/2), (window_width,.15,height-window_top), plaster)
sky = material("Bedroom dusk sky", "9bb5c3", .88, emission=.36)
distant = material("Bedroom distant hills", "8199ad", .93, emission=.19)
hills = material("Bedroom near hills", "566f88", .96, emission=.13)
moon = material("Bedroom moon", "eee8ce", .95, emission=.56)
box("Blue dusk beyond window", (window_x,4.60,window_mid), (3.30,.045,1.64), sky)
ellipsoid("Moon beyond window", (1.43,4.565,1.48), (.106,.016,.106), moon)
for name, y, paint, ridge in (
    ("Distant ridge", 4.557, distant, ((-1.11,1.01),(-.52,1.14),(.12,1.43),(.55,1.31),(1.19,1.07),(2.19,1.20))),
    ("Near ridge", 4.547, hills, ((-1.11,1.08),(-.46,1.24),(.07,1.01),(.55,.87),(1.25,.96),(2.19,1.08))),
):
    profile = [(-1.11,.34),(2.19,.34),*reversed(ridge)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x,y,z) for x,z in profile], [], [tuple(range(len(profile)))])
    mesh.update()
    part = bpy.data.objects.new(name,mesh)
    part.data.materials.append(paint)
    bpy.context.collection.objects.link(part)
for x in (window_left,window_right):
    box("Low window lining", (x,4.274,window_mid), (.075,.17,window_height+.07), pine, .008)
for z in (sill,window_top):
    box("Low window head and sill", (window_x,4.271,z), (window_width+.074,.176,.072), pine, .008)
for x, y in ((window_x-.022,4.297),(window_x+.025,4.317)):
    box("Sliding sash meeting stile", (x,y,window_mid), (.045,.064,window_height-.07), edge, .004)
box("Sliding sash pull", (window_x-.022,4.257,window_mid-.12), (.025,.022,.094), edge, .004)
box("Low bedroom window ledge", (window_x,4.221,sill-.036), (window_width+.14,.25,.056), pine, .009)
finish_part("old-window")

# Each fold has a tuck and a soft lip. The same sewn panels extend to the sill at night.
box("Roman blind headrail", (window_x,4.208,1.891), (window_width+.104,.103,.052), ash_light, .010)
blind_width = window_width+.076
raised, lowered, quads = [], [], []
columns, folds = 17, 5
for row in range(folds*4+1):
    t = row/(folds*4)
    lip = (0,.62,1,.73)[row%4]
    for col in range(columns):
        u = col/(columns-1)
        x = window_x+(u-.5)*blind_width
        sag = math.sin(u*math.pi*4)**2*min(t*8,1)
        raised.append((x,4.166-.068*lip,1.884-.190*t-.009*sag))
        lowered.append((x,4.166-.020*lip,1.884-1.35*t-.013*sag))
        if row and col:
            i = row*columns+col
            quads.append((i-columns-1,i-1,i,i-columns))
mesh = bpy.data.meshes.new("Ivory linen Roman blind")
mesh.from_pydata(raised,[],quads)
mesh.materials.append(cream)
mesh.update()
blind = bpy.data.objects.new("BedroomRomanBlind",mesh)
bpy.context.collection.objects.link(blind)
blind.shape_key_add(name="Raised")
closed_blind = blind.shape_key_add(name="Lowered")
for point, co in zip(closed_blind.data,lowered):
    point.co = co
finish_part("blind")

# Paper cutouts on a picture rail. All coordinates on each sheet run from 0 to 1.
def circle(u, v, radius):
    return [(u+radius*math.cos(i*math.tau/20), v+radius*math.sin(i*math.tau/20)) for i in range(20)]


def pin_drawing(name, x, z, width, height, tilt, paper, shapes):
    corners = [(0,.01),(.99,0),(1,.99),(.012,1)]
    layers = [(paper,corners), *shapes, (brass,circle(.5,.95,.024))]
    vertices, faces, pigments, indices = [], [], [], []
    for layer, (color, outline) in enumerate(layers):
        begin = len(vertices)
        vertices.extend([((u-.5)*width,-layer*.0008,(v-.5)*height) for u,v in outline])
        winding = sum(u*v2-u2*v for (u,v),(u2,v2) in zip(outline,outline[1:]+outline[:1]))
        face = tuple(range(begin,len(vertices)))
        faces.append(face if winding > 0 else face[::-1])
        if color not in pigments:
            pigments.append(color)
        indices.append(pigments.index(color))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for pigment in pigments:
        mesh.materials.append(pigment)
    for face, index in zip(mesh.polygons, indices):
        face.material_index = index
    sheet = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(sheet)
    sheet.location = (x,4.227,z)
    sheet.rotation_euler.y = tilt


box("Beech picture rail", (.54,4.258,2.439), (2.10,.057,.052), beech, .007)
pin_drawing("Drawing - windy regatta", -.13,2.221,.49,.49,-.074,drawing_paper,[
    (amber,circle(.24,.73,.103)),
    (denim,[(.49,.28),(.52,.29),(.54,.82),(.51,.80)]),
    (rust,[(.15,.40),(.48,.42),(.50,.76)]),
    (sage,[(.56,.42),(.83,.43),(.55,.69)]),
    (ink,[(.12,.35),(.88,.38),(.72,.23),(.31,.22)]),
    (mist,[(.05,.17),(.29,.20),(.48,.16),(.73,.20),(.95,.17),(.94,.12),(.72,.15),(.47,.11),(.27,.15),(.06,.13)]),
])
pin_drawing("Drawing - moon rocket", .54,2.215,.47,.52,.035,denim,[
    (amber,circle(.22,.72,.078)), (cream,circle(.78,.81,.027)),
    (cream,circle(.86,.53,.016)), (cream,circle(.28,.31,.019)),
    (amber,[(.36,.35),(.27,.10),(.42,.21),(.51,.40)]),
    (rust,[(.40,.56),(.28,.52),(.26,.35),(.43,.42)]),
    (rust,[(.48,.32),(.58,.27),(.64,.48),(.56,.48)]),
    (cream,[(.36,.39),(.50,.33),(.64,.59),(.65,.80),(.50,.68)]),
    (rust,[(.55,.72),(.65,.80),(.65,.66)]), (mist,circle(.53,.54,.061)),
])
pin_drawing("Drawing - camping in the hills", 1.21,2.223,.52,.47,.062,drawing_paper,[
    (amber,circle(.73,.74,.092)),
    (sage,[(.055,.20),(.055,.50),(.32,.66),(.50,.47),(.68,.59),(.94,.45),(.94,.18)]),
    (denim,[(.055,.18),(.055,.33),(.28,.41),(.55,.31),(.76,.42),(.94,.40),(.94,.17)]),
    (rust,[(.29,.22),(.55,.55),(.78,.24)]),
    (linen,[(.46,.235),(.55,.48),(.64,.24)]),
])

finish_part("drawing-rail")

# Bunk beds with a forward-facing ladder and a properly open lower berth.
bed_x, bed_y = 2.87, 2.64
for x in (2.30,3.42):
    for y in (1.53,3.75):
        box("Bunk corner post", (x,y,1.06), (.112,.112,2.12), edge, .018)
        box("Bunk post cap", (x,y,2.13), (.133,.133,.064), pine, .012)
for deck, quilt in ((.36,denim),(1.57,cream)):
    box("Bunk platform", (bed_x,bed_y,deck), (1.17,2.28,.16), pine, .022)
    box("Bunk mattress", (bed_x,bed_y,deck+.135), (1.05,2.10,.16), cream, .050)
    box("Rounded patchwork quilt", (bed_x,bed_y-.235,deck+.216), (1.074,1.61,.075), quilt, .033)
    box("Quilt foot stripe", (bed_x,bed_y-.83,deck+.253), (1.02,.19,.018), sage, .008)
    box("Soft pillow", (bed_x,bed_y+.76,deck+.232), (.68,.44,.138), cream, .061)
for x in (2.29,3.44):
    y = 2.83 if x < bed_x else bed_y
    length = 1.79 if x < bed_x else 2.20
    for z in (1.85,2.02):
        box("Upper bunk guardrail", (x,y,z), (.07,length,.09), pine, .012)
for y in (1.53,3.75):
    box("Upper bunk end board", (bed_x,y,1.90), (1.13,.065,.27), pine, .018)
for y in (1.49,1.86):
    bar("Bunk ladder stile", (2.07,y,.039), (2.28,y,1.93), .079,.079,edge,.012)
for z in (.22,.50,.78,1.06,1.34,1.62):
    box("Bunk ladder rung", (2.07+.21*z/1.93,1.675,z), (.09,.41,.064), pine, .009)

# A canvas book pocket loops over the upper guardrail.
for y in (2.50,2.84):
    box("Book pocket loop", (2.28,y,2.071), (.116,.053,.017), linen, .006)
    box("Book pocket strap", (2.229,y,1.981), (.018,.053,.18), linen, .005)
box("Canvas book pocket back", (2.232,2.67,1.787), (.029,.49,.32), rug_wool, .010)
for y, paint, angle in ((2.553,rust,-.09),(2.771,denim,.12)):
    book = box("Pocket picture book", (2.202,y,1.857), (.037,.166,.238), paint, .009)
    book.rotation_euler.x = angle
box("Canvas book pocket front", (2.175,2.67,1.736), (.045,.49,.219), rug_wool, .014)
box("Book pocket binding", (2.148,2.67,1.836), (.012,.475,.021), linen, .004)

# A pieced throw follows the top of the lower duvet and folds over its aisle side.
profile = [(-.575,.416),(-.573,.567),(-.55,.605),(-.505,.622),
           (-.252,.625),(0,.623),(.252,.626),(.505,.622)]
rows = (
    ((denim,mist),(mist,cream),(sage,denim),(mist,denim)),
    ((mist,denim),(cream,denim),(mist,sage),(denim,cream)),
    ((denim,sage),(mist,denim),(cream,mist),(denim,mist)),
)
vertices = [(bed_x+x,1.73+j*.31,z) for j in range(len(rows)+1) for x,z in profile]
faces, fabrics = [], []
for j, pattern in enumerate(rows):
    for i in range(len(profile)-1):
        a = j*len(profile)+i
        b, c, d = a+1, a+1+len(profile), a+len(profile)
        patches = ((a,b,c),(a,c,d)) if (i+j)%2 else ((a,b,d),(b,c,d))
        faces.extend(patches)
        fabrics.extend(pattern[i-3] if i >= 3 else (pattern[0][0],pattern[0][0]))
mesh = bpy.data.meshes.new("Pieced cotton throw")
mesh.from_pydata(vertices, [], faces)
mesh.update()
for fabric in (denim,mist,cream,sage):
    mesh.materials.append(fabric)
for face, fabric in zip(mesh.polygons,fabrics):
    face.material_index = mesh.materials.find(fabric.name)
throw = bpy.data.objects.new("Folded blue patchwork throw",mesh)
bpy.context.collection.objects.link(throw)

# A hooded reading light on the wall beside the lower pillow.
rod("Reading lamp wall plate", (3.478,3.39,1.17), (3.513,3.39,1.17), .095, beech, 24)
rod("Reading lamp elbow", (3.48,3.39,1.17), (3.32,3.39,1.26), .019, brass)
mouth = Vector((3.22,3.32,1.09))
axis = (Vector((3.32,3.39,1.26))-mouth).normalized()
shade = lathe("Reading lamp terracotta hood", mouth, [(.109,0),(.112,.014),(.048,.162),(.033,.18)],
              rust, 24)
shade.rotation_euler = axis.to_track_quat("Z","Y").to_euler()
glow = material("Reading lamp opal diffuser", "ffdda5", .78, emission=.58)
rod("Reading lamp opal lens", mouth-axis*.006, mouth-axis*.002, .103, glow, 24)
lamp_data = bpy.data.lights.new("Lower bunk reading light", "SPOT")
lamp_data.energy = .052
lamp_data.color = (1,.70,.42)
lamp_data.spot_size = math.radians(86)
lamp_data.spot_blend = .65
lamp_data.use_custom_distance = True
lamp_data.cutoff_distance = 1.35
lamp = bpy.data.objects.new("Lower bunk reading light",lamp_data)
bpy.context.collection.objects.link(lamp)
lamp.parent = root
lamp.location = mouth-axis*.06
lamp.rotation_euler = (-axis).to_track_quat("-Z","Y").to_euler()
finish_part("bunk")

# Star chart and the original toys.
box("Star chart frame", (2.57,4.271,1.67), (.87,.072,.96), edge, .016)
box("Star chart print", (2.57,4.229,1.67), (.76,.016,.85), ink, .006)
stars = ((2.29,1.44),(2.40,1.65),(2.57,1.72),(2.76,1.88),(2.83,1.71),(2.73,1.52))
for (x1,z1),(x2,z2) in zip(stars,stars[1:]):
    rod("Constellation line", (x1,4.216,z1), (x2,4.216,z2), .004, sage, 8)
for x,z in stars+((2.35,1.94),(2.60,1.45),(2.83,1.98)):
    ellipsoid("Printed star", (x,4.211,z), (.022,.007,.022), cream)
finish_part("star-chart")

# The entry wall faces the room (+Y). Sliding storage leaves the aisle at the foot of the bunk clear.
wardrobe_x = 2.78
wardrobe_top = 2.20
box("Wardrobe recessed plinth", (wardrobe_x,.46,.064), (1.04,.45,.128), edge, .012)
case_bottom, case_top = .11, wardrobe_top-.042
case_mid = (case_bottom+case_top)/2
box("Wardrobe back", (wardrobe_x,.203,case_mid), (1.10,.044,case_top-case_bottom), ash)
for x in (wardrobe_x-.548,wardrobe_x+.548):
    box("Wardrobe side", (x,.46,case_mid), (.044,.55,case_top-case_bottom), pine, .009)
box("Wardrobe beech cap", (wardrobe_x,.46,wardrobe_top-.021), (1.16,.57,.042), beech, .012)
for z in (.121,.535,1.545):
    box("Wardrobe shelf", (wardrobe_x,.46,z), (1.11,.55,.043), pine, .008)
for z in (.221,.421):
    box("Clothing drawer", (wardrobe_x,.721,z), (1.065,.054,.186), pine, .009)
    box("Drawer finger pull", (wardrobe_x,.751,z+.042), (.145,.015,.028), beech, .007)
for z in (.566,1.506):
    box("Sliding door track", (wardrobe_x,.712,z), (1.08,.053,.020), edge)
box("Wardrobe sliding panel", (3.048,.725,1.034), (.524,.042,.927), sage, .010)
box("Sliding panel grip", (2.842,.749,1.025), (.034,.022,.135), beech, .007)
mirror_frame = box("Beech dressing mirror rim", (3.077,.752,1.036), (.358,.14,.801), beech, .057)
mirror_frame.scale.y = .13
silver = material("Wardrobe silvered glass","ecf2f3",.065,.96)
mirror = box("WardrobeMirrorGlass", (3.077,.763,1.036), (.333,.14,.776), silver, .051)
mirror.scale.y = .045
rod("Child-height hanging rail", (2.505,.222,1.359), (2.505,.649,1.359), .017, brass)
rod("Hanging rail end support", (2.505,.627,1.359), (2.505,.627,1.524), .014, brass)

# The seasonal cupboard sits above the child's rail. Linens share a separate open bay.
box("Seasonal cupboard partition", (wardrobe_x,.448,1.862), (.034,.49,.592), pine, .006)
box("Seasonal cupboard door", (3.049,.719,1.862), (.512,.041,.579), pine, .009)
box("Seasonal cupboard pull", (2.844,.751,1.665), (.026,.027,.091), beech, .006)
box("Upper linen shelf", (2.51,.46,1.838), (.507,.514,.026), ash, .005)
for i, cloth in enumerate((mist,cream,sage)):
    box("Folded bed linen", (2.508+i%2*.013,.492,1.599+i*.063), (.401-i*.017,.387,.064), cloth, .024)
box("Canvas storage bin", (2.512,.478,1.953), (.414,.373,.205), linen, .016)
box("Canvas bin bound rim", (2.512,.478,2.048), (.421,.38,.027), cream, .007)
box("Linen bin label holder", (2.512,.667,1.966), (.117,.009,.051), beech, .004)
box("Linen bin label", (2.512,.673,1.966), (.095,.004,.031), drawing_paper)


def hang_shirt(name, y, width, length, cloth):
    x, shoulder = 2.505, 1.23
    rod("Hanger hook", (x,y,shoulder+.015), (x,y,1.36), .008, brass, 10)
    for side in (-1,1):
        rod("Beech hanger shoulder", (x,y,shoulder+.045), (x+side*width*.37,y,shoulder-.06), .013, beech, 10)
    # The neckline and both sleeves are part of the same garment silhouette.
    outline = [(-.14,0),(-.31,-.045),(-.50,-.28),(-.37,-.40),(-.28,-.29),
               (-.29,-.98),(.29,-1),(.28,-.29),(.37,-.40),(.50,-.28),
               (.31,-.045),(.14,0),(.068,-.075),(-.055,-.075)]
    n = len(outline)
    verts = [(x+u*width,layer,shoulder+v*length) for layer in (y-.011,y+.011) for u,v in outline]
    faces = [tuple(range(n)),tuple(reversed(range(n,2*n)))]
    faces += [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(cloth)
    garment = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(garment)


hang_shirt("Hanging denim pullover", .416,.487,.549,denim)
hang_shirt("Hanging striped tee", .605,.402,.394,cream)
for z in (.952,.993,1.034):
    box("Tee chest stripe", (2.505,.618,z), (.219,.003,.015), sage)
finish_part("wardrobe")

# Child's writing desk with a clear knee opening and a separate backed chair.
desk_x = 1.425
for x in (desk_x-.514,desk_x+.514):
    box("Desk sled foot", (x,.476,.045), (.091,.50,.066), edge, .012)
    box("Desk lower upright", (x,.415,.232), (.074,.089,.367), sage, .010)
    box("Desk upper upright", (x,.415,.505), (.054,.071,.341), edge, .008)
    box("Desk top support", (x,.478,.651), (.075,.49,.044), edge, .007)
box("Desk back stretcher", (desk_x,.368,.358), (1.036,.044,.084), sage, .007)
box("Study desk beech edge", (desk_x,.475,.692), (1.25,.61,.050), beech, .018)
box("Study desk surface", (desk_x,.475,.718), (1.245,.604,.015), pine, .007)
box("Pencil drawer", (1.025,.59,.632), (.346,.334,.078), pine, .012)
box("Pencil drawer pull", (1.025,.76,.633), (.098,.017,.018), beech, .005)
box("Desk writing mat", (1.39,.535,.729), (.684,.377,.006), mist, .003)
box("Exercise book cover", (1.39,.526,.737), (.345,.226,.009), denim, .003)
for side in (-1,1):
    page_x = 1.39+side*.084
    box("Ruled notebook page", (page_x,.526,.745), (.163,.213,.008), cream, .003)
    for line_y in (.476,.502,.528,.554,.580):
        box("Notebook ruling", (page_x,line_y,.750), (.131,.002,.001), mist)
pencil = box("Desk pencil", (1.634,.52,.743), (.012,.147,.012), rust, .003)
pencil.rotation_euler.z = -.20
for i, paint in enumerate((denim,rust,sage)):
    book_height = (.181,.211,.192)[i]
    box("School workbook", (.928+i*.037,.297,.727+book_height/2), (.031,.176,book_height), paint, .004)
for x in (.901,1.027):
    box("Workbook bookend", (x,.299,.784), (.013,.185,.113), beech, .004)

# A shallow hutch stands on the rear edge so the notebook and lamp fit below it.
for x in (.847,2.003):
    box("Desk hutch side", (x,.297,1.306), (.031,.211,1.161), pine, .008)
rod("Schoolbag beech peg", (.839,.328,.950), (.749,.328,.970), .017, beech)
ellipsoid("Schoolbag peg end", (.747,.328,.974), (.018,.024,.026), beech)
for y in (.267,.389):
    bar("Schoolbag hanging loop", (.758,.328,.980), (.741,y,.845), .017,.019,ink,.003)
box("Blue canvas schoolbag", (.716,.334,.665), (.146,.287,.371), denim, .053)
box("Schoolbag top flap", (.699,.334,.792), (.141,.294,.122), mist, .042)
box("Schoolbag front pocket", (.638,.334,.607), (.050,.211,.148), denim, .021)
box("Schoolbag pocket piping", (.614,.334,.646), (.008,.187,.011), mist, .003)
box("Schoolbag name patch", (.625,.334,.787), (.011,.078,.031), drawing_paper, .004)
box("Hutch upper back", (desk_x,.205,1.668), (1.126,.023,.394), panel)
box("Desk bookshelf", (desk_x,.304,1.468), (1.182,.239,.03), beech, .006)
box("Hutch top", (desk_x,.304,1.887), (1.201,.247,.031), pine, .007)
box("Textbook bay divider", (1.492,.300,1.677), (.025,.218,.388), pine, .004)
box("Atlas pigeonhole shelf", (1.746,.300,1.644), (.484,.218,.023), ash, .004)
spine_x = .873
for thickness, book_height, cover in (
    (.047,.292,denim),(.037,.263,mist),(.058,.320,rust),(.043,.301,cream),
    (.033,.247,sage),(.052,.314,rug_wool),(.046,.273,amber),
):
    x = spine_x+thickness/2
    box("Illustrated schoolbook", (x,.315,1.483+book_height/2), (thickness,.184,book_height), cover, .003)
    box("Book spine title block", (x,.408,1.483+book_height*.72), (thickness*.69,.004,.036), drawing_paper)
    box("Book spine foot band", (x,.408,1.515), (thickness*.78,.004,.005), cream)
    spine_x += thickness+.003
box("Book display rest", (1.369,.275,1.569), (.18,.085,.17), ash, .004)
box("Face-out sky atlas", (1.369,.33,1.627), (.200,.028,.288), denim, .004)
rod("Atlas cover moon", (1.396,.344,1.659), (1.396,.346,1.659), .040, amber, 32)
for x,z in ((1.307,1.686),(1.333,1.722),(1.425,1.585)):
    rod("Atlas cover star", (x,.344,z), (x,.346,z), .006, cream, 8)
for z,w in ((1.546,.110),(1.533,.075)):
    box("Atlas cover lettering", (1.368,.345,z), (w,.003,.004), cream)
stack_z = 1.483
for x,width,thickness,cover in ((1.74,.376,.033,mist),(1.758,.34,.027,rust),(1.734,.352,.030,sage)):
    box("Sketchpad pages", (x,.307,stack_z+thickness/2), (width-.014,.177,thickness-.006), cream)
    for z in (stack_z+.002,stack_z+thickness-.002):
        box("Sketchpad cover", (x,.309,z), (width,.186,.004), cover)
    stack_z += thickness

# A miniature ringed planet on a stand sits above the sketchpads.
box("Planet model plinth", (1.748,.309,1.665), (.145,.115,.019), beech, .006)
rod("Planet model post", (1.748,.309,1.673), (1.748,.309,1.755), .009, brass, 12)
ellipsoid("Planet model", (1.748,.309,1.757), (.059,.056,.056), amber)
bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=8, location=(1.748,.309,1.757),
                                rotation=(.30,-.32,0), major_radius=.077, minor_radius=.007)
planet_ring = bpy.context.object
planet_ring.name = "Planet model ring"
planet_ring.data.materials.append(cream)

# A small pinboard keeps the weekly timetable above the writing surface.
box("Desk pinboard frame", (1.42,.160,1.243), (.79,.038,.376), ash, .010)
box("Desk pinboard cork", (1.42,.181,1.243), (.754,.016,.341), beech, .004)
box("Weekly timetable paper", (1.55,.193,1.242), (.385,.006,.250), cream)
for col in range(6):
    box("Timetable column", (1.39+col*.063,.198,1.233), (.003,.002,.167), linen)
for row in range(5):
    box("Timetable rule", (1.547,.198,1.150+row*.041), (.316,.002,.003), linen)
for col, row, paint in ((0,2,mist),(1,0,sage),(2,3,rust),(3,1,amber),(4,2,sage)):
    box("Timetable lesson", (1.422+.063*col,.200,1.170+.041*row), (.052,.002,.025), paint)
box("Geometry card", (1.195,.193,1.237), (.165,.006,.199), drawing_paper)
for a,b in (((1.144,1.191),(1.240,1.191)),((1.240,1.191),(1.219,1.274)),((1.219,1.274),(1.144,1.191))):
    rod("Pencilled triangle", (a[0],.199,a[1]), (b[0],.199,b[1]), .003, denim, 6)
for x,z in ((1.55,1.351),(1.195,1.319)):
    rod("Pinboard tack", (x,.196,z), (x,.208,z), .009, brass, 10)

# An articulated writing light shines onto the notebook.
rod("Task lamp base", (1.881,.326,.726), (1.881,.326,.75), .083, sage, 24)
rod("Task lamp arm", (1.881,.326,.75), (1.90,.302,1.058), .015, beech)
rod("Task lamp upper arm", (1.90,.302,1.058), (1.766,.435,1.126), .012, brass)
box("Task lamp hood", (1.701,.437,1.118), (.232,.071,.043), sage, .012)
box("Task lamp diffuser", (1.701,.437,1.095), (.208,.058,.008), glow, .003)
desk_light = lamp.copy()
desk_light.data = lamp_data.copy()
desk_light.name = "Study desk light"
desk_light.data.energy = .017
desk_light.data.cutoff_distance = .80
bpy.context.collection.objects.link(desk_light)
desk_light.location = (1.701,.437,1.083)
desk_light.rotation_euler = (Vector((1.42,.54,.73))-desk_light.location).to_track_quat("-Z","Y").to_euler()
finish_part("desk")

chair_x, chair_y = 1.26, .99
for side in (-1,1):
    x = chair_x+side*.174
    bar("Desk chair front leg", (x,chair_y-.181,.027),(x,chair_y-.138,.382), .046,.046,beech,.006)
    bar("Desk chair rear upright", (x,chair_y+.18,.027),(x,chair_y+.215,.712), .047,.047,beech,.006)
box("Desk chair seat", (chair_x,chair_y,.389), (.423,.404,.054), beech, .023)
box("Desk chair seat pad", (chair_x,chair_y,.425), (.389,.368,.037), rug_wool, .016)
box("Desk chair back", (chair_x,chair_y+.206,.655), (.423,.047,.159), sage, .019)
finish_part("chair")

box("Toy trunk", (-.46,2.35,.263), (1.01,.59,.515), panel, .036)
box("Toy trunk lid", (-.46,2.35,.541), (1.08,.65,.09), pine, .026)
box("Toy trunk handle", (-.46,2.033,.43), (.19,.065,.06), brass, .014)
for i,(x,paint) in enumerate(((-.13,rust),(-.36,sage),(-.59,amber))):
    box("Train chassis", (x,2.27,.64), (.196,.123,.057), edge, .007)
    box("Toy train car", (x,2.27,.704), (.172,.122,.10 if i else .14), paint, .014)
    for dx in (-.061,.061):
        rod("Train wheel axle", (x+dx,2.185,.633), (x+dx,2.355,.633), .038, ink, 12)
rod("Toy engine chimney", (-.08,2.27,.761), (-.08,2.27,.819), .022, edge)
for x,y,z,paint in ((-.80,2.45,.65,amber),(-.65,2.49,.65,rust),(-.77,2.46,.77,sage)):
    block = box("Painted building block", (x,y,z), (.124,.124,.124), paint, .011)
    block.rotation_euler.z = x*4

finish_part("trunk")
rug_x, rug_y = .98, 2.10
sand_wool = material("Play rug sand wool","c9b28d",.98)
blue_wool = material("Play rug cobalt yarn","25488d",.98)
box("Sand wool play rug", (rug_x,rug_y,.016), (1.80,1.64,.03), sand_wool, .014)
half_width, half_depth, stripe = .84,.76,.020
for side in (-1,1):
    box("Inlaid cobalt rug border", (rug_x+side*half_width,rug_y,.0315),
        (stripe,2*half_depth+stripe,.002),blue_wool)
    box("Inlaid cobalt rug border", (rug_x,rug_y+side*half_depth,.0315),
        (2*half_width-stripe,stripe,.002),blue_wool)
    for i in range(23):
        box("Rug fringe", (rug_x-.83+i*.075,rug_y+side*.842,.013), (.022,.061,.015), rug_binding)

finish_part("rug")

# A tufted oval fits between the wardrobe plinth and the foot of the bunk.
mat_x, mat_y = wardrobe_x, 1.095
mat_rx, mat_ry = .55, .287
mat_profile = [(0,.003),(1,.003),(1,.012),(.977,.021),(.944,.023),(.923,.020),
               (.904,.023),(.858,.025),(.84,.028),(0,.032)]
dressing_mat = lathe("Wardrobe mat with bound edge", (mat_x,mat_y,0), mat_profile, rug_binding, 96)
dressing_mat.data.materials.append(sage)
for v in dressing_mat.data.vertices:
    angle = math.atan2(v.co.y,v.co.x)
    scallop = 1+.022*math.cos(12*angle)
    v.co.x *= mat_rx*scallop
    v.co.y *= mat_ry*scallop
for face in dressing_mat.data.polygons:
    if 5 <= face.index//96 < 7:
        face.material_index = 1

# Bake the short, brushed yarn into the GLB so the nap is visible in the room viewer.
tile_size = 256
grain = np.random.default_rng(24).normal(size=(tile_size,tile_size))
fibers = sum(np.roll(grain,(i,i//3),axis=(0,1)) for i in range(7))/math.sqrt(7)
v,u = np.indices(grain.shape)*math.tau/tile_size
nap = .047*fibers+.024*grain+.021*np.cos(5*v+.7*np.sin(u))
pixels = np.ones((tile_size,tile_size,4),dtype=np.float32)
pixels[:,:,:3] = np.clip(np.array([.85,.824,.766])+nap[:,:,None],0,1)
swatch = bpy.data.images.new("Ivory brushed yarn",width=tile_size,height=tile_size,alpha=False)
swatch.pixels.foreach_set(pixels.ravel())
swatch.pack()
pile = material("Wardrobe mat ivory pile","d9d2c3",1)
texture = pile.node_tree.nodes.new("ShaderNodeTexImage")
texture.image = swatch
pile.node_tree.links.new(texture.outputs["Color"],pile.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
dressing_mat.data.materials.append(pile)
uv_map = dressing_mat.data.uv_layers.new(name="UVMap")
for face in dressing_mat.data.polygons:
    if face.index//96 == 8:
        face.material_index = 2
    for i in face.loop_indices:
        point = dressing_mat.data.vertices[dressing_mat.data.loops[i].vertex_index].co
        uv_map.data[i].uv = (point.x/.38,point.y/.38)

finish_part("wardrobe-mat")
rod("Wooden rocket foot", (.91,2.30,.034), (.91,2.30,.078), .108, rust)
ellipsoid("Wooden rocket hull", (.91,2.30,.184), (.084,.084,.176), cream)
ellipsoid("Wooden rocket nose", (.91,2.30,.299), (.062,.062,.073), rust)
rod("Rocket porthole", (.91,2.217,.199), (.91,2.198,.199), .031, ink)
for offset in (-.081,.081):
    fin = box("Rocket fin", (.91+offset,2.30,.102), (.043,.052,.125), rust, .008)
    fin.rotation_euler.y = math.copysign(.32,-offset)

finish_part("rocket")

# Navigation bounds in local x and depth, including space for the walker.
root["walkBounds"] = [-.84,3.33,.29,4.08]
root["doorBounds"] = [-.42,.42,0,.29]
root["bunkBounds"] = [1.91,3.33,1.29,3.99]
root["trunkBounds"] = [-.84,.25,1.85,2.85]
root["wardrobeBounds"] = [2.02,3.33,.29,.94]
root["deskBounds"] = [.45,2.23,.29,.96]
root["chairBounds"] = [chair_x-.393,chair_x+.393,chair_y-.383,chair_y+.421]
pieces = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
for obj in pieces:
    obj.parent = root
sign = bpy.data.objects.new("BedroomSign", None)
bpy.context.collection.objects.link(sign)
sign.parent = root
sign.location = (0,-.117,2.28)

bpy.context.preferences.filepaths.save_version = 0
if parts_path:
    bpy.ops.wm.save_as_mainfile(filepath=str(parts_path.resolve()))
    sys.exit(0)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Children's bedroom.blend"))
bpy.ops.object.select_all(action="DESELECT")
fixed_pieces = [obj for obj in pieces if obj not in (blind,mirror)]
for obj in fixed_pieces:
    obj.select_set(True)
bpy.context.view_layer.objects.active = fixed_pieces[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
bpy.context.object.name = "Bedroom shell and furnishings"
blind.select_set(True)
mirror.select_set(True)
root.select_set(True)
sign.select_set(True)
lamp.select_set(True)
desk_light.select_set(True)
output = HERE.parents[1] / "docs" / "life" / "assets" / "children-bedroom.glb"
bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB", use_selection=True,
                          export_extras=True, export_lights=True, export_animations=False)
