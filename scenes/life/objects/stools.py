"""Low stools for the study. Dimensions in metres, textile designs in millimetres."""
from math import cos, pi, radians, sin, tau

import bpy
import numpy as np
from mathutils import Matrix

from craft import apply_print, bezier, box, ellipsoid, lathe, material, mesh_object, ring, rod, tube, wrap_print


def _project(obj, project):
    mesh = obj.data
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        uv.data[loop.index].uv = project(mesh.vertices[loop.vertex_index].co)


def _turned_leg(x, y, inset, profile, wood, bands):
    """Rake the leg while keeping its foot and shoulders parallel to the floor."""
    leg = lathe("Turned leg", (x, y, 0), profile, wood, 32)
    height = profile[-1][1]
    for vertex in leg.data.vertices:
        t = inset * vertex.co.z / height
        vertex.co.x -= x*t
        vertex.co.y -= y*t
    for bottom, top, paint in bands:
        leg.data.materials.append(paint)
        for face in leg.data.polygons:
            if bottom < face.center.z < top:
                face.material_index = len(leg.data.materials)-1
    diameter = 2*profile[1][0]
    return [x, -y, diameter, diameter]


def _koi_linen(cushion):
    """Draw the linen flat before it is gathered over the elliptical seat."""
    size = 1024
    extent = .52
    axis = ((np.arange(size, dtype=np.float32)+.5)/size-.5)*extent
    x, y = axis*1000, axis[:, None]*1000
    cloth = np.ones((size, size, 4), dtype=np.float32)
    rgb = cloth[:, :, :3]
    rgb[:] = (.145, .415, .426)
    cream = (1, .91, .72)
    rust = (.99, .275, .142)
    jade = (.61, .81, .74)
    radius = np.hypot(x, y)
    rgb[radius > 207] = (.09, .34, .37)
    rgb[radius > 239] = (.095, .24, .30)
    # Running stitches turn with the piping. The covered buttons sit in two ripples.
    stitch = np.cos(76*np.arctan2(y, x)) > -.25
    rgb[(np.abs(radius-227) < 2.6) & stitch] = cream
    for side in (-1, 1):
        ripple = np.hypot(x-side*67, y)
        rgb[(np.abs(ripple-21) < 2.7) | ((np.abs(ripple-34) < 2) & (side*x < 77))] = jade

    # In millimetres along and across each fish, bend the spine around the buttons.
    for angle, offset, ground, patches in [(107, 139, rust, cream), (-100, 128, cream, rust)]:
        c, s = cos(radians(angle)), sin(radians(angle))
        u = c*x + s*y
        v = c*y - s*x - (offset-.0023*(u-25)**2)
        tail = np.clip((-u-18)/82, 0, 1)
        tail_width = 20*(4*tail*(1-tail))**.55
        for sign in (-1, 1):
            fin = sign*v
            rgb[((u-87+.35*fin)/17)**2 + ((fin-44)/17)**2 < 1] = cream
            fork = np.abs(fin-45*tail**1.2) < tail_width
            rgb[fork] = cream
        t = (u+39)/181
        width = np.interp(t, [0, .08, .25, .49, .68, .81, .92, .98, 1],
                          [0, 12, 24, 39, 47, 45, 33, 17, 0], left=0, right=0)
        body = np.abs(v) < width
        rgb[body] = ground
        rgb[body & (v < -.6*width)] = (.96, .66, .44) if ground == cream else (.76, .15, .16)
        for cx, cy, rx, ry in [(103, 0, 17, 16), (43, 20, 26, 21), (12, -22, 22, 20)]:
            rgb[body & (((u-cx)/rx)**2 + ((v-cy)/ry)**2 < 1)] = patches
        rgb[(u-111)**2 + (np.abs(v)-30)**2 < 7**2] = (.18, .12, .09)
        rgb[(u-112)**2 + (np.abs(v)-28)**2 < 2.6**2] = (1, .98, .88)
        for cx, cy, r in [(158, 5, 5), (174, 14, 8), (173, -12, 4)]:
            rgb[np.abs(np.hypot(u-cx, v-cy)-r) < 2.4] = jade

    apply_print(cushion.active_material, "Koi and ripples", cloth)
    _project(cushion, lambda p: (p.x/extent+.5, p.y/extent+.5))


def reading_stool():
    chestnut = material("Roasted chestnut", "#934938")
    ink = material("Chestnut shadow", "#462334")
    honey = material("Chestnut cut", "#ce7342")
    gold = material("Koi gilt", "#efb34e", .33, .48)
    cream = material("Hemp braid", "#ffe8ae")
    # Four splayed feet. Tenons meet a high frame under the curved seat.
    profile = [(0, 0), (.021, 0), (.024, .005), (.024, .025), (.025, .029),
               (.024, .034), (.024, .040), (.032, .17), (.033, .174),
               (.033, .183), (.031, .187), (.031, .246), (0, .246)]
    contacts = []
    for side in (-1, 1):
        for end in (-1, 1):
            contacts.append(_turned_leg(
                side*.177, end*.122, .23, profile, chestnut,
                [(0, .025, ink), (.025, .034, gold), (.17, .187, honey), (.187, .246, ink)]))
            ellipsoid("Peg", (side*.143, end*.131, .205), (.008, .004, .008), gold)
        box("Side rail", (side*.138, 0, .214), (.03, .200, .047), ink, .006)
        box("Front rail", (0, side*.099, .214), (.281, .032, .051), chestnut, .006)
        box("Apron fillet", (0, side*.1, .194), (.254, .034, .005), honey, .002)
    for name, paint, profile in [
        ("Shadow under rim", ink, [(0, .224), (.224, .224), (.254, .238), (0, .238)]),
        ("Water's edge", honey, [(0, .237), (.253, .237), (.270, .249), (.270, .258),
                                (.262, .265), (0, .265)]),
        ("Lacquer lip", chestnut, [(0, .258), (.269, .258), (.263, .268), (0, .268)]),
    ]:
        lathe(name, (0, 0, 0), profile, paint, 80).scale.y = .75
    cushion = lathe("Padded linen saddle", (0, 0, 0), [
        (0, .263), (.215, .263), (.240, .268), (.253, .28), (.258, .292),
        (.259, .308), (.253, .326), (.242, .337), (.221, .345), (.202, .353),
        (.155, .360), (.106, .361), (.072, .355), (0, .359)
    ], material("Stream linen", "#28696d", .94), 96)
    _koi_linen(cushion)
    cushion.scale.y = .75
    ring("Bound cushion edge", (0, 0, .302), .259, .0036, cream).scale.y = .75
    for x in (-.067, .067):
        ellipsoid("Covered tuft", (x, 0, .355), (.010, .008, .004), cream)
    box("Scarlet fabric label", (.059, -.186, .28), (.034, .023, .023), "rust", .004)
    for x in (.054, .064):
        box("Woven thread", (x, -.198, .281), (.003, .0015, .012), cream)
    return contacts


def _shiba_face(body):
    # The cheek patches wrap onto the sides. Keep the UV seam at the back.
    h, w = 768, 4096
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgb = rgba[:, :, :3]
    x = np.abs((((np.arange(w)+.5)/w + .25) % 1 - .5)*tau*227)
    z = (np.arange(h)[:, None]+.5)/h*201+131
    ink, milk = (.215, .095, .14), (1, .935, .78)
    rgb[:] = (.97, .58, .215)
    rgb[z[:, 0] > 304] = (1, .685, .27)
    bib = 172 + 43*np.exp(-(x/58)**2) + 31*np.exp(-((x-135)/70)**2)
    rgb[z < bib] = milk
    rgb[z[:, 0] < 162] = (.97, .74, .50)

    def oval(cx, cz, rx, rz, color, slope=0):
        rgb[((x-cx)/rx)**2+((z-cz-(x-cx)*slope)/rz)**2 < 1] = color

    oval(79, 268, 18, 8, milk, -.17)
    oval(118, 194, 25, 11, (1, .50, .41))
    for dx in (-10, 0, 10):
        oval(118+dx, 194, 2, 5.4, (1, .81, .64), 2)
    oval(78, 230, 22.5, 26, ink)
    oval(78, 223, 18, 15, (.68, .28, .12))
    oval(78, 234, 18, 18, (.15, .07, .105))
    oval(70, 238, 7, 7.5, (1, 1, .98))
    oval(86, 219, 4, 3.6, (1, .90, .54))
    oval(90, 233, 2, 2, milk)
    oval(13, 184, 13.5, 10, ink)
    oval(13, 189, 16.5, 11, milk)
    oval(0, 174, 12, 11, ink)
    oval(0, 172, 9, 6.3, (1, .46, .45))
    # Scalloped smile.
    lip = 184 - 9*(1-((x-13)/13)**2)
    rgb[(x < 27) & (np.abs(z-lip) < 2.5)] = ink
    wrap_print(body, "Bean shiba", rgba)


def _shiba_ear(side, fur, pink):
    outline = [(0, .030, .016), (.012, .055, .034), (.03, .055, .032), (.06, .044, .024),
               (.092, .029, .017), (.110, .016, .011), (.115, .010, .007), (.117, .002, .002)]
    points, faces = [], []
    n = 36
    for z, width, depth in outline:
        for j in range(n):
            a = tau*j/n
            points.append((side*(.148+.28*z)+width*sin(a), -.111-.13*z-depth*cos(a), .267+z))
            if z:
                i = len(points)-1-n
                k = i+1 if j+1 < n else i+1-n
                faces.append((i, k, k+n, i+n))
    faces += [tuple(reversed(range(n))), tuple(range(len(points)-n, len(points)))]
    ear = mesh_object("Padded ear", points, faces, fur, True)
    ear.modifiers.new("Soft edge", 'SUBSURF').levels = 1
    lining = lathe("Blush ear lining", (side*.161, -.145, .301), [
        (0, 0), (.022, 0), (.03, .013), (.015, .051), (.006, .065), (0, .068)
    ], pink)
    lining.modifiers.new("Soft edge", 'SUBSURF').levels = 2
    for v in lining.data.vertices:
        v.co.x += side*v.co.z*.29
        v.co.y = v.co.y*.29+v.co.z*.17


def shiba_stool():
    fur = material("Toasted honey", "#f69237")
    white = material("Vanilla fur", "#fff0ce")
    pink = material("Peach velvet", "#f58271")
    red = material("Beni ribbon", "#c92e40")
    umber = material("Shiba shadow", "#af5031")
    gold = material("Bell brass", "#ffb62f", .27, .72)
    dark = material("Bean nose", "#3b1b26")
    paws = [(0, 0), (.034, 0), (.043, .006), (.046, .020), (.045, .034),
            (.039, .046), (.035, .052), (.036, .129), (.041, .155),
            (.041, .18), (0, .18)]
    contacts = []
    for side in (-1, 1):
        for end in (-1, 1):
            x, y = (side*.135, -.119) if end < 0 else (side*.151, .092)
            contacts.append(_turned_leg(x, y, .25, paws, fur, [(0, .052, white), (.129, .18, umber)]))
            for dx in (-.012, .012):
                ellipsoid("Toe tuck", (x*.97+dx, y+end*.040, .021), (.0018, .002, .008), "oak")
    legs = set(bpy.context.scene.objects)
    for side in (-1, 1):
        _shiba_ear(side, fur, pink)
    body = lathe("Shiba cushion", (0, 0, 0), [
        (0, .131), (.170, .131), (.21, .148), (.230, .174), (.237, .203),
        (.236, .227), (.228, .257), (.213, .284), (.188, .308), (.155, .322),
        (.116, .330), (.072, .332), (0, .327)
    ], material("Honey plush", "#fdad56", .95), 112)
    _shiba_face(body)
    body.scale.y = .86
    ellipsoid("Button nose", (0, -.204, .197), (.018, .009, .012), dark)
    ellipsoid("Nose glint", (-.005, -.212, .201), (.005, .0017, .0025), white)
    # A separate padded collar sinks into the underside of the cushion.
    collar = lathe("Vermilion collar", (0, 0, 0), [
        (0, .115), (.196, .115), (.213, .121), (.217, .135),
        (.214, .147), (.207, .151), (0, .151)
    ], red, 80)
    collar.scale.y = .86
    ring("Collar stitch", (0, 0, .126), .216, .0022, "linen").scale.y = .86
    ring("Bell loop", (-.109, -.166, .129), .013, .0042, gold).rotation_euler.x = pi/2
    ellipsoid("Suzu bell", (-.109, -.169, .096), (.029, .029, .029), gold)
    ring("Bell lip", (-.109, -.169, .097), .029, .0028, gold)
    ellipsoid("Bell vent", (-.119, -.196, .090), (.006, .0025, .006), dark)
    rod("Bell slit", (-.119, -.196, .089), (-.116, -.188, .075), .002, dark)
    # The cream brush curls back into the honey spiral.
    path = bezier((-.132, .085, .15), (-.335, .08, .073),
                  (-.339, .087, .331), (-.236, .087, .294), 24)
    tube("Curled tail", path, [.042+.011*sin(pi*i/24) for i in range(25)], fur, 24)
    tip = bezier(path[-1], (-.174, .087, .276), (-.210, .087, .177), (-.257, .087, .217))
    tube("Cream tail tip", tip, [.043*(1-(i/16)**2)+.001 for i in range(17)], white, 24)
    # Bury the tops of the legs 10 mm inside the collar.
    for part in set(bpy.context.scene.objects) - legs:
        part.location.z += paws[-1][1]-.010-.115
    return contacts


def _sakura_cushion():
    # Gather the cushion at five seams and tuft the centre down into the filling.
    segments = 160
    rings = [(0, .198), (.17, .198), (.208, .201), (.234, .217), (.244, .234),
             (.247, .252), (.245, .269), (.238, .284), (.222, .298),
             (.195, .309), (.164, .314), (.128, .317), (.085, .314),
             (.06, .307), (.033, .293), (.018, .284), (0, .281)]
    cushion = lathe("Five gathered petals", (0, 0, 0), rings,
                    material("Sakura silk", "#f698ac", .96), segments)

    def lobe(a):
        return ((1+np.sin(5*a))/2)**2.4

    for vertex in cushion.data.vertices:
        p = vertex.co
        groove = lobe(np.arctan2(p.y, p.x))
        if p.z > .27:
            p.z -= .025*groove*min(1, p.xy.length/.055)
        p.x *= 1-.19*groove
        p.y *= 1-.19*groove
    # A cream welt and a dark pink return around each lobe.
    border = []
    for i in range(segments+1):
        a = tau*i/segments
        r = .247*(1-.19*lobe(a))
        border.append((cos(a)*r, sin(a)*r, .252))
    tube("Petal piping", border, [.0038]*len(border), material("Rice cream", "#fff2d3"), 10)
    cloth = np.ones((1024, 1024, 4), dtype=np.float32)
    rgb = cloth[:, :, :3]
    axis = (np.arange(1024, dtype=np.float32)+.5)/2-256
    x, y = axis, axis[:, None]
    a = np.arctan2(y, x)
    fold = lobe(a)
    r = np.hypot(x, y)/(1-.19*fold)
    rgb[:] = (1, .61, .66)
    rgb[(fold > .71) | (r > 213)] = (.96, .43, .56)
    rgb[(r < 63) | (fold > .95) | (r > 241)] = (.80, .24, .40)
    rgb[(r > 90) & (r < 187) & (fold < .015)] = (1, .71, .73)
    # Each petal has a fan of three stamens tipped with pollen.
    for i in range(5):
        for j in (-1, 0, 1):
            t = tau*i/5 - pi/2 + j*.205
            u, v = x*cos(t)+y*sin(t), y*cos(t)-x*sin(t)
            end = 164-32*abs(j)
            rgb[(u > 0) & (u < end) & (np.abs(v) < 2.8)] = (1, .92, .73)
            rgb[(u-end)**2 + v**2 < 10**2] = (.93, .40, .27)
            rgb[(u-end)**2 + v**2 < 7**2] = (1, .84, .29)
    apply_print(cushion.active_material, "Petal silk", cloth)
    _project(cushion, lambda p: (p.x/.512+.5, p.y/.512+.5))
    ellipsoid("Flower centre", (0, 0, .288), (.032, .032, .013), material("Pollen", "#ffc452"))


def _leaf(angle, span, lift, paint, vein):
    # The leaf curls over the outside of the mochi and folds along the midrib.
    def point(t, across):
        a = angle+span*t
        spread = across*sin(pi*t)**.76
        r = .211+.046*min(1, t*4)+.014*t-.013*abs(spread)
        z = .196 + lift*t + .031*spread
        return (r*cos(a), r*sin(a), z)
    verts, faces = [], []
    for i in range(21):
        for j in range(5):
            verts.append(point(i/20, j/2-1))
            if i and j:
                k = i*5+j
                faces.append((k-6, k-1, k, k-5))
    leaf = mesh_object("Shiso leaf", verts, faces, paint, True)
    leaf.modifiers.new("Leaf thickness", 'SOLIDIFY').thickness = .004
    tube("Leaf vein", [point(i/20, 0) for i in range(2, 20)], [.0024]*18, vein, 8)
    for side in (-1, 1):
        for t in (.39, .55, .70):
            rod("Side vein", point(t, 0), point(t+.15, side*.8), .0013, vein)


def sakura_stool():
    wood = material("Sakura lacquer", "#9d3344")
    root = material("Mulberry", "#541e35")
    gold = material("Hanami gold", "#f6b342", .32, .50)
    silk = material("Beni cord", "#ce2540")
    leaf = material("Shiso", "#638646")
    vein = material("Leaf fold", "#afbc5e")
    profile = [(0, 0), (.021, 0), (.029, .004), (.035, .014), (.035, .024),
               (.030, .035), (.023, .041), (.023, .048), (.019, .055), (.016, .100),
               (.018, .145), (.023, .176), (.023, .183), (.032, .188), (.036, .201),
               (.036, .209), (.031, .223), (0, .223)]
    contacts = []
    for x in (-.131, .131):
        for y in (-.123, .123):
            contacts.append(_turned_leg(x, y, .27, profile, wood, [
                (0, .035, root), (.041, .048, gold), (.176, .183, gold), (.188, .223, root)]))
    legs = set(bpy.context.scene.objects)
    lathe("Lacquer tray", (0, 0, 0), [(0, .157), (.162, .157), (.187, .168),
          (.209, .186), (.213, .197), (.207, .204), (0, .204)], wood, 80)
    ring("Gilt fillet", (0, 0, .189), .210, .0028, gold)
    for angle in (-1.35, pi-1.35):
        _leaf(angle, .60, .09, leaf, vein)
        _leaf(angle+.24, .71, .037, leaf, vein)
    _sakura_cushion()
    # A pair of silk loops and a little wrapped tassel, tied to the tray lip.
    tray = set(bpy.context.scene.objects)
    for side in (-1, 1):
        loop = bezier((0, -.218, .185), (side*.079, -.221, .249),
                      (side*.084, -.23, .151), (0, -.222, .18), 24)
        tube("Bow", loop, [.005]*len(loop), silk)
    ellipsoid("Knot", (0, -.226, .183), (.014, .010, .013), gold)
    rod("Silk tie", (0, -.224, .181), (0, -.225, .15), .003, silk)
    lathe("Tassel", (0, -.225, .096), [(0, 0), (.019, .001), (.012, .037), (.008, .043),
          (.011, .048), (.008, .055), (0, .058)], silk)
    for i in range(12):
        a = tau*i/12
        rod("Silk fringe", (.018*cos(a), -.225+.018*sin(a), .096-.003*(i%2)),
            (.009*cos(a), -.225+.009*sin(a), .136), .0023, wood, 8)
    ring("Tassel band", (0, -.225, .138), .009, .002, gold)
    # Tie the bow at the leaf stems, clear of the back leg in the aisle view.
    for part in set(bpy.context.scene.objects) - tray:
        part.matrix_world = Matrix.Rotation(.32, 4, 'Z') @ part.matrix_world
    for part in set(bpy.context.scene.objects) - legs:
        part.location.z += profile[-1][1]-.179
    return contacts


def _fuji_cloth():
    # One folded tenugui. The print continues from the seat over the rounded edge.
    indigo = material("Aizome", "#294564", .95)
    profile = [(-.180, .125), (-.180, .134), (-.178, .19), (-.173, .256),
               (-.171, .291), (-.169, .302), (-.163, .309), (-.156, .313),
               (-.14, .314), (-.06, .314), (.02, .314), (.08, .314), (.139, .314)]
    steps = 56
    verts, faces = [], []
    for i, (y, z) in enumerate(profile):
        for j in range(steps+1):
            t = j/steps
            crease = .0037*sin(tau*(3*t+.12))+.002*sin(tau*5*t)
            x = .220*(t-.5)
            drop = max(0, (.30-z)/.175)
            verts.append((x, y+crease*drop, z+.6*crease*drop+.010*x))
            if i and j:
                k = i*(steps+1)+j
                faces.append((k-steps-2, k-steps-1, k, k-1))
    cloth = mesh_object("Draped tenugui", verts, faces, indigo, True)
    cloth.modifiers.new("Cotton hem", 'SOLIDIFY').thickness = .006
    h, w = 2048, 864
    data = np.ones((h, w, 4), dtype=np.float32)
    rgb = data[:, :, :3]
    x = ((np.arange(w, dtype=np.float32)+.5)/w-.5)*220
    y = ((np.arange(h, dtype=np.float32)[:, None]+.5)/h)*540-12
    navy, blue, mint = (.09, .18, .32), (.12, .31, .50), (.37, .69, .73)
    cream, gold = (1, .91, .73), (1, .7, .26)
    rgb[:] = blue
    rgb[y[:, 0] < 165] = (.44, .76, .79)
    # Coral sun, kasumi cloud bars, then three planes of snow-capped Fuji.
    rgb[(x+46)**2+(y-112)**2 < 32**2] = (1, .29, .18)
    for cx, cy, length in [(-84, 110, 24), (-63, 103, 32), (83, 129, 31),
                           (61, 121, 30), (83, 114, 17)]:
        rgb[(x-np.clip(x, cx-length, cx+length))**2+(y-cy)**2 < 3.7**2] = cream
    for cx, cy in [(21, 146), (49, 154)]:
        u = np.abs(x-cx)/11
        rgb[(u < 1) & (np.abs(y-cy-6*u*(2-u)) < 1.8)] = navy
    peak = np.interp(x, [-110, -66, -29, 0, 27, 50, 78, 110], [48, 69, 95, 128, 128, 96, 76, 59])
    snow = np.interp(x, [-42, -18, -13, -5, 3, 16, 26, 32, 38, 55],
                     [109, 104, 91, 102, 96, 106, 96, 102, 89, 104])
    rgb[y < peak] = (.12, .37, .61)
    rgb[(y < peak) & (x > 13+.52*(126-y))] = navy
    rgb[(y < peak) & (y > snow)] = cream
    rgb[(y < peak) & (y > snow) & (x > 14+.52*(126-y))] = (.71, .85, .90)
    rgb[y < 43+.16*np.abs(x+12)] = navy
    # Overlapping seigaiha rows and an onsen mark along the flat top.
    for row, level in enumerate([39, 26, 13, 178, 165, 462, 449]):
        u = (x+row*19)%38-19
        r = np.hypot(u, y-level)
        arc = (r < 20) & (y > level)
        rgb[arc] = blue
        rgb[arc & (r%6 < 2.2)] = mint
    r = np.hypot(x, y-321)
    rgb[(r < 79) & (r > 75)] = gold
    rgb[r < 70] = cream
    red = (.87, .20, .15)
    bowl = np.hypot(x, (y-300)*2)
    rgb[(bowl < 51) & (bowl > 39) & (y < 304)] = red
    for cx in (-24, 0, 24):
        t = (y-334)/28
        rgb[(np.abs(t) < 1) & (np.abs(x-cx+5*np.sin(pi*t)) < 6*np.clip(1-t*t, 0, 1)**.6)] = red
    rgb[(np.abs(y-8) < 2) | (np.abs(y-492) < 2) | (np.abs(x) > 104)] = cream
    rgb[np.abs(y[:, 0]-15) < 1.8] = gold
    apply_print(indigo, "First bath at sunrise", data)
    _project(cloth, lambda p: (p.x/.22+.5, (p.y+p.z+.067)/.54))
    cloth.location.x = -.123
    cloth.scale.x = .92
    for vertex in cloth.data.vertices:
        if vertex.co.z < .28:
            vertex.co.z += (.28 - vertex.co.z)*.26


def _bath_legs(side, wood, shade, panel):
    # A U-shaped opening sawn from each end board leaves two broad, flat feet.
    arch = [(-.150, 0), (-.086, 0), (-.074, .091)]
    for i in range(17):
        a = pi*(1-i/16)
        arch.append((.074*cos(a), .092+.066*sin(a)))
    arch.extend([(.074, .091), (.086, 0), (.150, 0), (.129, .273), (-.129, .273)])
    n = len(arch)
    verts = [(side*(.196-.122*z)+offset, y, z) for offset in (-.022, .022) for y, z in arch]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1)%n
        faces.append((i, j, n+j, n+i))
    board = mesh_object("Arched hinoki end", verts, faces, wood)
    board.data.materials.append(shade)
    board.data.materials.append(panel)
    board.data.polygons[int(side > 0)].material_index = 2
    board.data.polygons[int(side < 0)].material_index = 1
    for face in list(board.data.polygons)[3:-4]:
        face.material_index = 1
    _project(board, lambda p: (p.y/.32+.5, p.z/.28))
    bevel = board.modifiers.new("Chamfer", 'BEVEL')
    bevel.width, bevel.segments = .0045, 3
    board.modifiers.new("Hard planes", 'WEIGHTED_NORMAL')
    return [[side*.196, z, .044, .064] for z in (-.118, .118)]


def fuji_stool():
    pine = material("Hinoki", "#e4a359")
    warm = material("Heartwood", "#bf6935")
    dark = material("Cut shadow", "#88432d")
    brass = material("Onsen rivet", "#eca949", .32, .55)
    panel = material("Quartersawn hinoki", "#e8a858")
    grain = np.ones((512, 512, 4), dtype=np.float32)
    rgb = grain[:, :, :3]
    y = ((np.arange(512)+.5)/512-.5)*320
    z = (np.arange(512)[:, None]+.5)/512*280
    rgb[:] = (.89, .59, .29)
    for cy, cz, length, curve in [(-117, 84, 67, -4), (-110, 63, 34, -3),
                                   (110, 98, 76, 6), (119, 125, 39, 1), (47, 209, 37, 3)]:
        u = (z-cz)/length
        rgb[np.abs(y-cy-curve*u*u) < 1.7*(1-u*u)] = (.76, .43, .23)
    rgb[(z > 230+.07*y) | (z < 9)] *= (.77, .63, .59)
    rgb[(z > 248+.05*y)] *= (.84, .73, .70)
    apply_print(panel, "Hinoki grain", grain)
    contacts = []
    for side in (-1, 1):
        contacts.extend(_bath_legs(side, pine, dark, panel))
        for y in (-.085, .085):
            box("Through tenon", (side*.192, y, .223), (.021, .043, .043), warm, .005)
            rod("Pin", (side*.200, y, .223), (side*.205, y, .223), .009, brass)
        box("Stretchers", (0, side*.085, .226), (.345, .032, .043), warm, .004)
        box("Seat shadow", (side*.166, 0, .264), (.064, .287, .018), dark, .006)
    box("Hinoki seat", (0, 0, .286), (.504, .328, .044), pine, .017)
    for side in (-1, 1):
        for i in range(3):
            box("End grain", (side*.252, 0, .280+i*.006), (.001, .287, .0017), warm)
        for x in (-.173, .177):
            ellipsoid("Inset dowel", (x, side*.096, .308), (.010, .010, .0008), warm)
    _fuji_cloth()
    return contacts


OBJECTS = {
    "reading-stool": reading_stool,
    "shiba-stool": shiba_stool,
    "sakura-stool": sakura_stool,
    "fuji-stool": fuji_stool,
}
