"""Three little festival lanterns. Paint coordinates are millimetres on the unrolled paper."""
from math import cos, pi, sin, tau

import numpy as np

from craft import bezier, ellipsoid, lathe, material, mesh_object, ring, rod, tube, wrap_print


INK = (0.205, 0.115, 0.153)
CREAM = (1, .94, .81)
GOLD = (1, .79, .31)
ROSE = (.97, .42, .46)


class Washi:
    """Draw on the folded paper itself so the artwork follows the shade from every angle."""

    def __init__(self, radius, height, color):
        self.radius = radius
        self.height = height
        self.pixels = np.ones((768, 2048, 4), dtype=np.float32)
        self.rgb = self.pixels[:, :, :3]
        self.rgb[:] = color
        h, w = self.pixels.shape[:2]
        # Blender's -Y is the front of the lantern, one quarter-turn from the UV seam.
        self.x = (((np.arange(w) + .5)/w + .25) % 1 - .5) * tau * radius
        self.y = (((np.arange(h) + .5)/h - .5) * height)[:, None]

    def oval(self, x, y, w, h, color, angle=0):
        dx, dy = self.x - x, self.y - y
        c, s = cos(angle), sin(angle)
        if angle:
            dx, dy = dx*c + dy*s, dy*c - dx*s
        self.rgb[(dx/w)**2 + (dy/h)**2 < 1] = color

    def stroke(self, x, y, span, rise, thickness, color=INK, slope=0):
        t = (self.x - x)/span
        curve = y + rise*(1 - t*t) + slope*t
        self.rgb[(np.abs(t) <= 1) & (np.abs(self.y-curve) < thickness*(1-.42*t*t))] = color

    def spark(self, x, y, size, color):
        self.rgb[(np.abs(self.x-x)/size)**.64 + (np.abs(self.y-y)/(size*1.28))**.64 < 1] = color

    def cheeks(self, x, y):
        for side in (-1, 1):
            self.oval(side*x, y, 19, 9, (1, .57, .53))
            for dx in (-7, 0, 7):
                self.oval(side*x+dx, y+.5, 1.45, 4.2, (1, .80, .67), -.32)

    def eyes(self, spacing, height, iris, night=False):
        for side in (-1, 1):
            x = side*spacing
            self.oval(x, height, 15, 18, INK)
            self.oval(x, height-6, 12, 10, iris)
            self.oval(x, height+2, 12.4, 13, (.10, .075, .16))
            self.oval(x+4, height-11, 3.8, 2.4, (.67, .95, 1) if night else GOLD, .36)
            self.oval(x+8, height+2, 2.4, 2.4, CREAM)
            if night:
                self.spark(x-4, height+5, 8, CREAM)
            else:
                self.oval(x-5, height+6, 5.4, 5.4, (1, .99, .95))

    def form(self, name, neck, bands, exponent):
        h, r = self.height/1000, self.radius/1000
        profile = [(0, .026)]
        for i in range(4*bands+1):
            t = i/(4*bands)
            width = neck + (r-neck)*sin(pi*t)**exponent
            fold = .0011 * sin(pi*t*bands)**2
            profile.append((width-fold, .026+h*t))
        shade_mat = material(name, "#fff1cc", .90, emission=.005)
        body = lathe(name, (0, 0, 0), profile + [(0, .026+h)], shade_mat, 96)
        phase = (self.y[:, 0]/self.height+.5)*bands
        ribs = np.abs(phase-np.round(phase))
        self.rgb[ribs < .049] *= (.90, .86, .83)
        self.rgb[(ribs >= .049) & (ribs < .085)] *= (.97, .95, .94)
        # The wooden rims screen the light at the two ends of the shade.
        rim = (np.abs(self.y)*2/self.height)**4
        self.rgb *= 1 - rim[:, :, None]*np.array([.08, .21, .27])
        wrap_print(body, name, self.pixels)


def frame(height, neck, handle_height, lacquer, binding):
    """Turned wooden rings and a curved cane bail with a wrapped grip and pivot pins."""
    gold = material("Lantern gilt", "#e9ae4d", .30, .57)
    wood = material("Split chestnut", "#593539", .69)
    foot = neck+.008
    lathe("Lacquered plinth", (0, 0, 0), [
        (0, 0), (foot-.005, 0), (foot, .004), (foot, .010), (foot-.006, .014),
        (foot-.006, .018), (foot+.001, .022), (foot+.001, .0265), (0, .0265)], lacquer, 72)
    ring("Foot pinstripe", (0, 0, .010), foot-.001, .0017, gold)
    z = .026 + height/1000
    lathe("Top ferrule", (0, 0, z), [
        (0, -.001), (neck+.005, -.001), (neck+.005, .005), (neck, .008),
        (neck-.003, .016), (neck-.007, .019), (neck-.017, .019),
        (neck-.018, .011), (0, .011)], lacquer, 72)
    ring("Gilt rim", (0, 0, z+.007), neck, .0018, gold)
    opening = neck-.017
    glow = material("Amber diffuser", "#ffcc68", .94, emission=1.25)
    lathe("Light below the grille", (0, 0, z+.011), [(0, 0), (opening, 0),
          (opening, .002), (0, .002)], glow, 64)
    ring("Vent fillet", (0, 0, z+.016), opening, .0016, gold)
    for i in range(8):
        a = tau*i/8
        rod("Vent spoke", (0, 0, z+.016), (opening*cos(a), opening*sin(a), z+.016), .0018, wood)
    lathe("Vent boss", (0, 0, z+.014), [(0, 0), (.013, 0), (.013, .004),
          (.009, .007), (0, .007)], lacquer)
    ellipsoid("Brass stud", (0, 0, z+.021), (.005, .005, .0025), gold)
    half = neck + .022
    def handle(t):
        return (half*cos(t), 0, z+.011+handle_height*sin(t))
    arc = [handle(pi*i/64) for i in range(65)]
    tube("Bent carrying bow", arc, [.0045]*len(arc), wood, 16)
    grip = [handle(pi*(.315+.37*i/32)) for i in range(33)]
    tube("Silk grip", grip, [.0063]*len(grip), binding, 16)
    for i in (0, 2, 29, 31):
        rod("Binding braid", grip[i], grip[i+1], .0067, gold)
    for side in (-1, 1):
        rod("Hinge pin", (side*(neck-.008), 0, z+.011), (side*(half+.003), 0, z+.011), .005, gold)
        ellipsoid("Pivot button", (side*half, 0, z+.011), (.008, .008, .008), gold)


def shaped_panel(name, rows, mat):
    """A soft paper form built from elliptical cross-sections (x, y, z, half-width, half-depth)."""
    verts, faces = [], []
    segments = 32
    for i, (x, y, z, w, d) in enumerate(rows):
        for j in range(segments):
            a = tau*j/segments
            verts.append((x+w*cos(a), y+d*sin(a), z))
            if i:
                p, q = (i-1)*segments+j, (i-1)*segments+(j+1)%segments
                faces.append((p, q, q+segments, p+segments))
    faces.append(tuple(reversed(range(segments))))
    faces.append(tuple(range(len(verts)-segments, len(verts))))
    return mesh_object(name, verts, faces, mat, True)


def calico_lantern():
    paper = Washi(139, 212, CREAM)
    orange = (.94, .51, .21)
    charcoal = (.235, .215, .26)
    paper.oval(-90, 111, 90, 61, orange, .02)
    paper.oval(97, 102, 79, 55, charcoal, -.14)
    paper.oval(246, -34, 90, 59, orange, .18)
    paper.oval(-252, -46, 55, 65, charcoal)
    for x, y, a in [(-70, 72, .68), (-49, 81, .86), (264, -13, -.43)]:
        paper.oval(x, y, 5, 15, (.71, .29, .14), a)
    paper.eyes(49, 24, (.80, .40, .155))
    paper.cheeks(78, 1)
    for side in (-1, 1):
        paper.oval(side*51, 53, 8, 2.6, (.49, .27, .21), -side*.15)
        for i in (-1, 0, 1):
            paper.stroke(side*114, i*10+7, 16, 1, 1.7, slope=side*i*3.5)
    paper.oval(0, 3, 9, 11, INK)
    paper.oval(0, 2, 6, 7.5, ROSE)
    for side in (-1, 1):
        paper.stroke(side*9, 13, 9.8, -5.5, 2.2)
    paper.oval(0, 16, 5.5, 3.6, (.64, .255, .19))
    paper.rgb[(paper.y < -40)[:, 0]] = (.85, .18, .16)
    paper.rgb[(paper.y < -56)[:, 0]] = CREAM
    paper.rgb[np.abs(paper.y[:, 0]+53) < 1.15] = GOLD
    paper.form("Calico washi", .070, 14, .57)
    red = material("Vermilion urushi", "#b12e27", .48)
    frame(paper.height, .070, .102, red, red)
    ivory = material("Rice paper", "#ffedce", .82)
    ink = material("Sumi fur", "#3d3540")
    ginger = material("Ginger fur", "#ec8736")
    pink = material("Coral ear lining", "#f18c78")
    for side, fur in [(-1, ginger), (1, ink)]:
        ear = [(side*x, -.041, z, w, d) for x, z, w, d in [
            (.080, .187, .040, .022), (.088, .213, .039, .024), (.096, .241, .030, .019),
            (.106, .265, .017, .012), (.111, .276, .009, .007), (.112, .279, .003, .003)]]
        shaped_panel("Folded calico ear", ear, fur)
        shaped_panel("Ear lining", [
            (side*.090, -.063, .219, .012, .003),
            (side*.092, -.064, .224, .022, .004),
            (side*.097, -.061, .239, .017, .004),
            (side*.104, -.056, .253, .010, .003),
            (side*.108, -.054, .261, .003, .002)], pink)
        paw = ellipsoid("Tucked mitten", (side*.076, -.097, .072), (.026, .020, .022), ivory)
        paw.rotation_euler.y = side*.24
        for dx in (-.005, .005):
            rod("Toe line", (side*.076+dx, -.117, .072), (side*.076+dx, -.115, .063), .0013, ginger)
    brass = material("Suzu brass", "#f2ad36", .27, .56)
    rod("Bell tab", (0, -.125, .095), (0, -.140, .078), .004, brass)
    ellipsoid("Lucky bell", (0, -.143, .074), (.017, .017, .016), brass)
    ring("Bell seam", (0, -.143, .075), .0168, .00165, brass)
    ellipsoid("Bell slot", (0, -.159, .071), (.0035, .0014, .0035), ink)
    rod("Bell slit", (0, -.159, .070), (0, -.154, .062), .0014, ink)
    tail = bezier((.086, .033, .066), (.188, .052, .031),
                  (.196, .030, .119), (.165, .022, .144), 32)
    tube("Curled tail", tail, [.014]*len(tail), ginger, 20)
    for i in (15, 22):
        tube("Tail stripe", tail[i:i+4], [.01435]*4, ink, 20)
    ellipsoid("Tail tip", tail[-1], (.014, .014, .014), ivory)


def blossom(paper, x, y, size, color, tilt=0):
    for i in range(5):
        a = i*tau/5+tilt
        paper.oval(x+size*.56*cos(a), y+size*.56*sin(a), size*.50, size*.29, color, a)
    paper.oval(x, y, size*.20, size*.20, GOLD)


def rabbit_ear(path, ivory, pink):
    """Flattened paper ear with a tapered pink inset following the fold."""
    # Each section carries its own roll so the tip can fold past the vertical.
    verts, faces, inset = [], [], []
    sides = 40
    steps = 5*(len(path)-1)
    # Interpolate the section centres and radii through the fold, rounding both ends.
    sections = np.array(path)
    slopes = np.gradient(sections, axis=0)
    for i in range(steps+1):
        t = i/steps
        k = min(i//5, len(path)-2)
        u = i/5-k
        v = 1-u
        x, y, z, width, depth, tilt = (
            v*v*(1+2*u)*sections[k] + u*u*(1+2*v)*sections[k+1]
            + u*v*(v*slopes[k]-u*slopes[k+1])
        )
        # Follow the lining boundary with the mesh so the pink tapers at both tips.
        lining = .68*max(0, sin(pi*(t-.13)/.77))**.55
        edge = max(.045, lining)
        for j in range(sides):
            angle = np.interp(j, [0, 6, sides-6, sides], [0, edge, tau-edge, tau])
            across = width*sin(angle)
            verts.append(((x + across*cos(tilt))/1000, (y-depth*cos(angle))/1000,
                          (z - across*sin(tilt))/1000))
            if not i:
                continue
            a = (i-1)*sides+j
            b = (i-1)*sides+(j+1)%sides
            faces.append((a, b, b+sides, a+sides))
            if lining > 0 and (j < 6 or j >= sides-6):
                inset.append(len(faces)-1)
    faces.append(tuple(reversed(range(sides))))
    faces.append(tuple(range(len(verts)-sides, len(verts))))
    ear = mesh_object("Folded silk ear", verts, faces, ivory, True)
    ear.data.materials.append(pink)
    for i in inset:
        ear.data.polygons[i].material_index = 1


def rabbit_lantern():
    paper = Washi(143, 202, (1, .947, .897))
    # A narrow floral hem leaves the round cheeks and forehead in clear ivory.
    for limit, shade in [(-36, (1, .71, .73)), (-46, (.93, .40, .54)), (-75, (.70, .22, .35))]:
        paper.rgb[paper.y < limit+5*np.cos(12*paper.x/paper.radius)] = shade
    for i in range(14):
        x = (i-6.5)*tau*paper.radius/14
        blossom(paper, x, -54+5*sin(2*i), 15+4*cos(i), CREAM, i*.8)
        blossom(paper, x-24, -70, 7, (.99, .68, .72), .8)
    for x, y, a in [(-112, 59, -.65), (-121, 42, .74), (106, 51, .42),
                    (151, -12, -.48), (210, 67, .6), (-213, 6, -.22)]:
        paper.oval(x, y, 4, 9, (.98, .59, .67), a)
    paper.cheeks(73, 7)
    for side in (-1, 1):
        x = side*44
        paper.oval(x, 28, 16, 19, (.24, .105, .16))
        paper.oval(x, 23, 13.2, 11.4, (.69, .22, .32))
        paper.oval(x, 31, 12.8, 13.4, (.18, .073, .13))
        paper.oval(x-5, 35, 5.7, 5.7, (1, .99, .95))
        paper.oval(x+7, 29, 2.2, 2.2, CREAM)
        paper.oval(x+2, 15, 5, 2.3, (1, .61, .56), .12)
        paper.stroke(x+side*15, 38, 4.6, -1, 1.6, slope=side*3)
        paper.oval(x, 58, 8.7, 2.4, (.74, .43, .43), -side*.14)
        paper.stroke(side*7, 18, 7.2, -4.2, 1.9, slope=side*1.4)
    paper.oval(0, 22, 5.1, 3.6, (.66, .22, .30))
    paper.oval(-1, 23, 1.7, .85, (1, .79, .73))
    paper.form("Petal pink washi", .072, 12, .61)
    plum = material("Ume lacquer", "#992b49", .51)
    petal = material("Blossom pink", "#ff9ca5", .78)
    ivory = material("Bunny silk", "#fff1e1", .82)
    rose = material("Azalea braid", "#d84264", .65)
    gold = material("Gilded stamen", "#eab65e", .33, .57)
    frame(paper.height, .072, .122, plum, rose)
    rabbit_ear([
        (-55, -56, 191, 16, 9, -.26), (-62, -59, 213, 21, 13, -.27),
        (-69, -60, 238, 27, 16, -.28), (-76, -60, 261, 30, 17, -.28),
        (-82, -59, 285, 30, 17, -.24), (-87, -58, 303, 26, 15, -.20),
        (-89, -57, 316, 21, 13, -.15), (-90, -56, 325, 14, 10, -.10),
        (-90, -56, 330, 7, 6, -.08), (-90, -56, 331, 2, 2, 0),
    ], ivory, petal)
    rabbit_ear([
        (54, -49, 192, 15, 9, .18), (59, -52, 215, 21, 14, .22),
        (65, -50, 237, 25, 15, .26), (72, -49, 259, 28, 17, .34),
        (81, -51, 279, 29, 17, .55), (95, -57, 295, 28, 17, .92),
        (110, -67, 303, 25, 16, 1.39), (127, -79, 301, 21, 15, 1.96),
        (138, -87, 294, 15, 12, 2.26), (144, -91, 287, 9, 7, 2.44),
        (146, -93, 283, 2, 2, 2.54),
    ], ivory, petal)
    # A single blossom fastens the ear at the temple.
    for i in range(5):
        a = i*tau/5 + .18
        bud = ellipsoid("Kanzashi petal", (.074+.013*cos(a), -.085, .216+.013*sin(a)),
                        (.014, .007, .0095), rose)
        bud.rotation_euler.y = -a
        rod("Stamen", (.074, -.093, .216), (.074+.012*cos(a), -.093, .216+.012*sin(a)), .001, petal)
    ellipsoid("Flower centre", (.074, -.094, .216), (.006, .004, .006), gold)

    # A small tapered carrot rests between the two paws.
    orange = material("Mandarin silk", "#f98731", .72)
    leaves = material("Sprout green", "#76a055", .84)
    carrot = lathe("Carrot charm", (0, -.149, .094), [
        (0, -.039), (.004, -.037), (.011, -.023), (.018, .002), (.019, .014),
        (.016, .023), (.010, .026), (0, .026)], orange)
    carrot.rotation_euler.y = .57
    stripe = material("Tangerine stitches", "#c95728")
    for z, radius, length in [(-.019, .012, .005), (-.004, .0165, .007), (.011, .019, .006)]:
        x, y = z*sin(.57), -.149-radius
        level = .094+z*cos(.57)
        rod("Carrot stitch", (x-length, y, level+length*.64),
            (x+length, y, level-length*.64), .00125, stripe)
    for i in range(3):
        leaf = ellipsoid("Carrot leaf", (.017+.009*i, -.147, .124-.006*i),
                         (.006, .0045, .014), leaves)
        leaf.rotation_euler.y = .18+i*.65
    for side in (-1, 1):
        paw = ellipsoid("Hugging paw", (side*.032, -.144, .097), (.023, .019, .021), ivory)
        paw.rotation_euler.y = side*.38


def whale_lantern():
    paper = Washi(144, 201, (.19, .37, .66))
    sea = paper.y + 7*np.cos(5*paper.x/paper.radius)
    paper.rgb[sea < 45] = (.19, .56, .76)
    paper.rgb[sea < 6] = (.32, .75, .80)
    paper.rgb[sea < -19] = (.69, .89, .85)
    paper.rgb[sea < -26] = CREAM
    for i in range(25):
        x = (i+.5)*tau*paper.radius/25 - pi*paper.radius
        y = 56 + 26*sin(i*2.7)
        if abs(x) < 94 and y < 52:
            continue
        paper.spark(x, y, 5.5+3*cos(i), GOLD if i%2 else CREAM)
        paper.oval(x+12, y+6, 1.9, 1.9, CREAM)
    for x, y, a in [(-130, 4, .15), (143, 14, .1), (171, 0, .16), (-162, 20, .05)]:
        paper.oval(x, y, 10, 5, (.60, .87, .93), a)
    paper.eyes(55, 16, (.22, .70, .96), night=True)
    paper.cheeks(84, -7)
    paper.stroke(0, 13, 17, -10, 2.6)
    for x in (-17, 17):
        paper.oval(x, 13, 2.8, 2.8, INK)
    for x in range(-96, 97, 24):
        paper.oval(x, -70, 1.3, 22, (.80, .64, .51), x/335)
    paper.form("Sea of stars", .067, 13, .62)
    navy = material("Indigo lacquer", "#223559", .41)
    ocean = material("Ocean blue", "#327cb4", .71)
    lagoon = material("Lagoon silk", "#4fc1c9", .69)
    gold = material("Lantern gilt", "#e9ae4d", .30, .57)
    starlight = material("Star silk", "#ffce4f", .51, emission=.18)
    frame(paper.height, .067, .120, navy, lagoon)
    for side in (-1, 1):
        fin = ellipsoid("Side flipper", (side*.134, -.035, .092), (.048, .022, .016), ocean)
        fin.rotation_euler.y = side*.65
        tip = ellipsoid("Flipper glint", (side*.148, -.053, .086), (.016, .003, .003), lagoon)
        tip.rotation_euler.y = side*.65
    # The rising tail curves out from the back of the lantern, clear of the carrying bow.
    tail = bezier((.074, .069, .104), (.155, .094, .091),
                  (.192, .070, .158), (.183, .050, .193), 24)
    tube("Tail stock", tail, [.035-.023*i/24 for i in range(25)], ocean, 24)
    for side in (-1, 1):
        shaped_panel("Whale fluke", [
            (.184, .052, .182, .009, .006),
            (.184+side*.012, .052, .193, .017, .011),
            (.184+side*.020, .052, .203, .020, .012),
            (.184+side*.031, .052, .216, .017, .010),
            (.184+side*.045, .052, .229, .010, .007),
            (.184+side*.051, .052, .235, .001, .001)], lagoon)
    rod("Pendant thread", (0, 0, .357), (0, 0, .327), .0014, gold)
    ellipsoid("Pendant knot", (0, 0, .339), (.004, .004, .004), gold)
    verts = [(0, -.009, .308), (0, .009, .308)]
    for i in range(10):
        a = pi/2+pi*i/5
        r = .023 if i%2 == 0 else .012
        verts.append((r*cos(a), 0, .308+r*sin(a)))
    faces = []
    for i in range(10):
        j, k = i+2, (i+1)%10+2
        faces.extend([(0, j, k), (1, k, j)])
    mesh_object("Folding star", verts, faces, starlight)


OBJECTS = {
    "calico-lantern": calico_lantern,
    "sakura-lantern": rabbit_lantern,
    "whale-lantern": whale_lantern,
}
