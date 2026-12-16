"""Three Japanese teapots. Geometry is in metres, enamel motifs in millimetres."""
from math import cos, pi, sin, tau

import numpy as np

from craft import bezier, ellipsoid, lathe, material, ring, rod, tube, wrap_print


INK = (.16, .085, .145)
IVORY = (1, .95, .83)
HONEY = (1, .77, .28)
VERMILION = (.84, .15, .17)


class Enamel:
    """Unroll the wall of a thrown pot with the origin at the front of its foot."""

    def __init__(self, name, profile, ground):
        self.name = name
        self.body = lathe(name, (0, 0, 0), profile, material(name, "#fffaf0", .33), 96)
        h, w = 768, 3072
        self.pixels = np.ones((h, w, 4), dtype=np.float32)
        self.rgb = self.pixels[:, :, :3]
        self.rgb[:] = ground
        radius = max(r for r, z in profile)
        self.angle = (((np.arange(w, dtype=np.float32)+.5)/w+.25) % 1-.5)*tau
        self.x = self.angle*radius*1000
        self.z = ((np.arange(h, dtype=np.float32)[:, None]+.5)/h*(profile[-1][1]-profile[0][1])
                  + profile[0][1])*1000

    def oval(self, x, z, w, h, paint, angle=0):
        dx, dz = self.x-x, self.z-z
        if angle:
            c, s = cos(angle), sin(angle)
            dx, dz = c*dx+s*dz, c*dz-s*dx
        self.rgb[(dx/w)**2+(dz/h)**2 <= 1] = paint

    def stroke(self, x, z, span, rise, thickness, paint, slope=0):
        t = (self.x-x)/span
        centre = z+rise*(1-t*t)+slope*t
        self.rgb[(np.abs(t) < 1) & (np.abs(self.z-centre) < thickness*(1-.60*t*t))] = paint

    def band(self, lo, hi, paint):
        self.rgb[((self.z >= lo) & (self.z < hi))[:, 0]] = paint

    def fire(self):
        wrap_print(self.body, self.name, self.pixels)


def _gold():
    return material("Tea gilt", "#edac42", .32, .56)


def _foot(radius, glaze):
    lathe("Trimmed foot", (0, 0, 0), [(0, 0), (radius-.002, 0), (radius, .002),
          (radius, .006), (radius+.004, .010), (0, .010)], glaze, 72)
    ring("Foot pinstripe", (0, 0, .004), radius, .0009, _gold())


def _spout(curve, widths, glaze, rim):
    """Sweep a taper up from the belly. Roll the lip back into a dark recessed bore."""
    path = bezier(*curve, 28)
    radii = np.interp(np.linspace(0, 1, len(path)), [0, .3, .72, .92, 1], widths).tolist()
    sides = 36
    neck = tube("Pouring spout", path, radii, glaze, sides, bore=True)
    axis = (path[-1]-path[-2]).normalized()
    mesh = neck.data
    mesh.materials.append(material("Tea shadow", "#3c222a"))
    for vert in list(mesh.vertices)[-sides:]:
        vert.co -= axis*.010
    for face in list(mesh.polygons)[len(path)*sides:]:
        face.material_index = 1
    lip = ring("Rolled lip", path[-1], radii[-1]*.91, radii[-1]*.105, rim)
    lip.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()


def _cat_face(pot):
    ginger = (.97, .50, .14)
    tabby = (.69, .24, .12)
    charcoal = (.205, .18, .225)
    pot.oval(-46, 114, 45, 26, ginger, .25)
    pot.oval(54, 118, 42, 26, charcoal, -.24)
    pot.oval(173, 72, 55, 41, ginger, .30)
    pot.oval(-174, 44, 36, 28, charcoal)
    for x in (-52, -40, -28):
        pot.oval(x, 101, 2.8, 10, tabby, -.25)
    # One amber eye and a wink, with two fine sweeps of the brush on each cheek.
    pot.oval(-27, 72, 9.5, 11.6, INK)
    pot.oval(-27, 69, 7.5, 7.2, (.78, .36, .09))
    pot.oval(-27, 74, 7.8, 8.2, INK)
    pot.oval(-30, 76, 3.1, 3.4, (1, 1, 1))
    pot.oval(-23, 68, 1.8, 2, IVORY)
    pot.stroke(27, 69, 11, 6.8, 2.2, INK)
    pot.stroke(37, 72, 4, -.8, 1.1, INK, 1.5)
    for side in (-1, 1):
        pot.oval(side*28, 90, 5.8, 1.7, tabby, -.15*side)
        pot.oval(side*40, 59, 10.5, 5.3, (1, .56, .46))
        for i in (-1, 0, 1):
            pot.oval(side*40+i*4, 59.5, .87, 2.6, IVORY, -.38)
        for i in (-1, 1):
            pot.stroke(side*56, 63+i*4, 7.4, .5, 1.05, INK, side*i*2.5)
    pot.oval(0, 59, 5.4, 6.5, INK)
    pot.oval(0, 57.5, 3.7, 3.4, (.99, .46, .48))
    for side in (-1, 1):
        pot.stroke(side*5.5, 65, 6, -3, 1.25, INK)
    pot.oval(0, 66, 3.3, 2.1, (.57, .19, .17))
    pot.band(23, 36, VERMILION)
    pot.band(25, 26.5, HONEY)
    pot.fire()


def maneki_pot():
    cream = material("Cat porcelain", "#fff2d8", .32)
    orange = material("Tiger glaze", "#f58629", .33)
    charcoal = material("Cat patches", "#40323e", .34)
    coral = material("Blush glaze", "#f68177")
    coral["lifeLinework"] = "paint"
    scarlet = material("Lucky red", "#bb2237", .34)
    gold = _gold()
    _foot(.047, scarlet)
    _cat_face(Enamel("Maneki enamel", [
        (0, .007), (.046, .007), (.056, .011), (.065, .019), (.073, .032),
        (.078, .046), (.080, .061), (.079, .074), (.075, .089), (.068, .101),
        (.058, .111), (.046, .117), (.040, .120), (0, .120)
    ], IVORY))
    _spout([(-.059, 0, .046), (-.117, -.006, .050), (-.112, -.016, .084),
            (-.132, -.041, .114)], [.026, .021, .013, .0135, .016], cream, gold)
    # The striped tail doubles back into the shoulder to make a continuous loop.
    arc = bezier((.057, .009, .029), (.143, .01, .011), (.159, .005, .129),
                 (.067, 0, .091), 48)
    handle = tube("Tiger tail handle", arc, [.012+.004*cos(pi*i/48)**6 for i in range(49)], orange, 28)
    handle.data.materials.append(charcoal)
    handle.data.materials.append(cream)
    for face in handle.data.polygons:
        t = face.index//28
        if t in (11, 12, 21, 22, 31, 32):
            face.material_index = 1
        elif t >= 38:
            face.material_index = 2
    for side, color in [(-1, orange), (1, charcoal)]:
        ear = lathe("Cat ear", (side*.050, -.016, .094), [
            (0, 0), (.022, .002), (.023, .009), (.019, .021), (.011, .036),
            (.006, .043), (.003, .045), (0, .046)
        ], color)
        ear.scale.y = .62
        ear.rotation_euler.y = side*.32
        lining = lathe("Pink ear", (side*.055, -.027, .105), [
            (0, 0), (.012, .001), (.012, .005), (.004, .022), (0, .026)
        ], coral)
        lining.scale.y = .33
        lining.rotation_euler.y = side*.32
    lathe("Lucky lid", (0, 0, .118), [(0, 0), (.042, 0), (.044, .004), (.042, .008),
          (.031, .013), (.014, .016), (0, .016)], scarlet, 72)
    ring("Gold rim", (0, 0, .123), .0436, .0013, gold)
    # A small oval koban stands upright on the lid.
    mint = material("Amber seal", "#ad4621")
    mint["lifeLinework"] = "paint"
    ellipsoid("Koban", (0, 0, .148), (.015, .005, .019), gold)
    rim = ring("Raised coin edge", (0, -.003, .148), .0128, .0011, gold)
    rim.scale.y = 1.25
    rim.rotation_euler.x = pi/2
    ellipsoid("Paw stamp", (0, -.005, .146), (.0064, .0008, .005), mint)
    for i in (-1, 0, 1):
        ellipsoid("Toe stamp", (i*.0056, -.0047, .155-.002*i*i), (.0024, .0008, .003), mint)
    # The raised paw sits in front of the handle joint.
    wrist = ellipsoid("Raised wrist", (.060, -.048, .051), (.016, .017, .032), cream)
    wrist.rotation_euler.y = .27
    ellipsoid("Beckoning paw", (.068, -.052, .079), (.018, .015, .018), cream)
    ellipsoid("Paw pad", (.068, -.066, .077), (.008, .002, .0065), coral)
    for i in (-1, 0, 1):
        ellipsoid("Toe bean", (.068+i*.007, -.064, .087-.002*i*i), (.003, .002, .0038), coral)
    ring("Suzu loop", (0, -.076, .034), .005, .0017, gold).rotation_euler.x = pi/2
    ellipsoid("Suzu", (0, -.078, .023), (.012, .012, .0115), gold)
    ring("Bell seam", (0, -.078, .023), .012, .0013, gold)
    ellipsoid("Bell hole", (0, -.089, .020), (.0025, .001, .0025), charcoal)
    rod("Bell slot", (0, -.089, .020), (0, -.085, .014), .0009, charcoal)


def _sakura(pot, x, z, size, color, turn=0):
    # Work on a small patch of enamel. Each petal has a cleft and a gold stamen.
    ix = np.where(abs(pot.x-x) <= size)[0]
    iz = np.where(abs(pot.z[:, 0]-z) <= size)[0]
    u = (pot.x[ix]-x)/size
    v = (pot.z[iz]-z)/size
    a = (np.arctan2(v, u)-turn+pi/5) % (tau/5)-pi/5
    r = np.hypot(u, v)
    extent = np.interp(abs(a), [0, .13, .23, .36, .48, .63], [.82, 1, .98, .89, .62, .25])
    tile = pot.rgb[np.ix_(iz, ix)]
    tile[r < extent] = color
    tile[r < extent*.6] = (.97, .34, .46)
    tile[(r < .46) & (abs(np.sin(a)*r) < .033)] = IVORY
    tile[(np.hypot(r*np.cos(a)-.45, r*np.sin(a)) < .08) | (r < .16)] = HONEY
    pot.rgb[np.ix_(iz, ix)] = tile


def _blossom_glaze(pot):
    berry = (.71, .10, .25)
    rose = (.99, .42, .53)
    leaf = (.29, .47, .30)
    # Scallops of colour gather over the foot. A branch sweeps up across the front.
    edge = 26+4*np.cos(4*pot.angle)+3*np.sin(8*pot.angle)
    pot.rgb[pot.z < edge+7] = (1, .61, .66)
    pot.rgb[pot.z < edge] = rose
    pot.rgb[pot.z < edge-5] = berry
    pot.band(13, 14.6, HONEY)
    pot.band(93, 104, rose)
    bark = (.41, .17, .21)
    pot.stroke(-49, 54, 68, 4, 2.4, bark, 25)
    pot.stroke(31, 76, 43, -4, 1.45, bark, 5)
    pot.stroke(-25, 70, 25, -2, 1.5, bark, 19)
    for x, z, a in [(-62, 42, -.47), (-36, 76, -.54), (-5, 59, .36), (51, 83, .6),
                    (133, 56, -.46), (-185, 57, .52)]:
        pot.oval(x, z, 10, 4.5, leaf, a)
        pot.oval(x, z, 9, .75, (.91, .82, .38), a)
    for x, z, size, color in [(-63, 58, 15, IVORY), (-31, 50, 11, rose),
                              (-22, 68, 19, berry), (11, 77, 13, rose), (21, 56, 15, IVORY),
                              (43, 68, 9, berry), (156, 51, 18, rose), (187, 68, 14, IVORY),
                              (-163, 68, 17, berry), (-196, 48, 14, rose)]:
        _sakura(pot, x, z, size, color, x*.23)
    for x, z, a in [(-88, 70, -.55), (-41, 35, .5), (-5, 43, -.37), (48, 38, .49),
                    (63, 50, -.78), (78, 66, -.30), (134, 79, .5), (-127, 46, .5)]:
        pot.oval(x, z, 5.5, 2.8, rose, a)
        pot.oval(x+7, z+6, 1.6, 1.6, HONEY)
    pot.fire()


def _bamboo_handle(wood, cord, gold):
    # Split-cane arch with gold hinge pins and a spiral-wound silk grip.
    def arc(t):
        return (.073*cos(t), .007, .090+.124*sin(t))

    bail = [arc(pi*i/80) for i in range(81)]
    tube("Bamboo bail", bail, [.0065]*81, wood, 20)
    grip = [arc(pi*(.306+.388*i/40)) for i in range(41)]
    tube("Mulberry grip", grip, [.0085]*41, cord, 20)
    braid = []
    for i in range(241):
        u = i/240
        a, angle = pi*(.31+.38*u), tau*12*u
        x, y, z = arc(a)
        braid.append((x+.0084*cos(a)*cos(angle), y+.0084*sin(angle), z+.0084*sin(a)*cos(angle)))
    tube("Twisted wrap", braid, [.00086]*len(braid), material("Cherry braid", "#db485a"), 8)
    for t in (.31, .69):
        rod("Grip ferrule", arc(pi*(t-.009)), arc(pi*(t+.009)), .009, gold, 24)
    for side in (-1, 1):
        x = side*.073
        ellipsoid("Ear lug", (x*.94, .007, .087), (.015, .013, .015), cord)
        rod("Bail pin", (x, -.011, .096), (x, .018, .096), .0065, gold, 24)
        ellipsoid("Domed pin", (x, -.011, .096), (.0064, .003, .0064), gold)
        for i in (3, 5, 7):
            t = pi*i/80 if side > 0 else pi*(1-i/80)
            rod("Binding", arc(t-.017), arc(t+.017), .007, cord, 20)


def hanami_pot():
    rose = material("Cherry porcelain", "#f59eaf", .33)
    ruby = material("Beni enamel", "#be294e", .32)
    light = material("Petal tip", "#ffe1d6", .36)
    cord = material("Mulberry silk", "#83203b", .81)
    wood = material("Honey bamboo", "#bd7538", .78)
    gold = _gold()
    _foot(.047, ruby)
    pot = Enamel("Blossom enamel", [
        (0, .006), (.045, .006), (.060, .011), (.072, .020), (.083, .034),
        (.089, .049), (.090, .060), (.088, .071), (.082, .082), (.071, .091),
        (.056, .098), (.044, .1), (0, .1)
    ], (1, .785, .80))
    _blossom_glaze(pot)
    _spout([(-.064, -.009, .039), (-.135, -.021, .041), (-.104, -.032, .083),
            (-.145, -.036, .104)], [.027, .021, .012, .012, .016], rose, ruby)
    lathe("Stepped cherry lid", (0, 0, .097), [(0, 0), (.045, 0), (.048, .004),
          (.046, .007), (.039, .010), (.028, .014), (.017, .016), (0, .017)], rose, 80)
    ring("Lid reveal", (0, 0, .100), .047, .0017, ruby)
    ring("Gilt line", (0, 0, .104), .0457, .0011, gold)
    ellipsoid("Steam vent", (-.025, -.015, .1108), (.0018, .0018, .00085), "ink")
    lathe("Corolla stem", (0, 0, .112), [(0, 0), (.014, 0), (.009, .005),
          (.010, .012), (.014, .015), (0, .015)], ruby)
    for i in range(5):
        a = tau*i/5-pi/2
        petal = ellipsoid("Sakura petal", (.011*cos(a), .011*sin(a), .127),
                          (.012, .009, .0056), light)
        petal.rotation_euler = (0, -.32, a)
        ellipsoid("Anther", (.009*cos(a), .009*sin(a), .133), (.0017, .0017, .0016), gold)
    ellipsoid("Flower heart", (0, 0, .131), (.007, .007, .0058), gold)
    _bamboo_handle(wood, cord, gold)
    # A knotted pendant hangs from the right ear, clear of the painted wall.
    for side in (-1, 1):
        bow = bezier((.076, -.017, .101), (.076+side*.027, -.020, .126),
                     (.076+side*.029, -.023, .090), (.076, -.022, .100), 22)
        tube("Bow loop", bow, [.0019]*len(bow), ruby)
    rod("Silk tie", (.073, -.011, .096), (.076, -.023, .101), .0028, cord)
    ellipsoid("Bow knot", (.076, -.023, .101), (.005, .0047, .005), gold)
    drop = bezier((.076, -.022, .100), (.095, -.029, .092), (.096, -.032, .079),
                  (.098, -.032, .066))
    tube("Pendant cord", drop, [.0016]*len(drop), cord)
    ellipsoid("Enamel bead", drop[-1], (.006, .006, .007), light)
    lathe("Silk tassel", (.098, -.032, .032), [(0, 0), (.009, 0), (.008, .006),
          (.004, .022), (.005, .026), (0, .031)], cord)
    ring("Tassel clasp", (.098, -.032, .055), .0048, .0013, gold)
    for i in range(12):
        x, y = cos(i*tau/12), sin(i*tau/12)
        rod("Silk fringe", (.098+.008*x, -.032+.008*y, .031-.001*(i%2)),
            (.098+.0034*x, -.032+.0034*y, .054), .0012, ruby, 8)


def _moonlit_lake(pot):
    # The distant hills join at the back. The gate and its broken reflection share an axis.
    x, z = pot.x, pot.z
    dusk, water, ridge = (.08, .16, .32), (.085, .32, .46), (.05, .135, .23)
    pot.band(23, 64, (.26, .47, .67))
    pot.band(64, 71, (.125, .285, .52))
    pot.band(71, 74, (.10, .22, .40))
    pot.band(81, 82.5, HONEY)
    # Compress the disc on the steep part of the shoulder to keep it round in profile.
    pot.oval(-5, 56, 9.6, 8.0, (1, .85, .45))
    for cx, cz, span in [(-65, 60, 11), (-44, 68, 10), (21, 60, 12),
                         (69, 68, 15), (162, 61, 22), (-140, 63, 17)]:
        pot.oval(cx, cz, span, 1.4, IVORY)
        pot.oval(cx+span*.58, cz+3, span*.54, .8, HONEY)
    for cx, cz, r in [(-90, 66, 3), (-55, 73, 2), (7, 69, 2.5), (30, 72, 1.9),
                      (49, 64, 3), (85, 72, 2.5), (152, 70, 3), (-196, 64, 3.7)]:
        pot.rgb[(abs(x-cx)/r)**.63+(abs(z-cz)/(1.3*r))**.63 < 1] = HONEY
    far = 41+4*np.cos(5*pot.angle)+3*np.sin(9*pot.angle)
    pot.rgb[z < far] = (.25, .57, .62)
    peak = np.interp(x, [-108, -64, -41, -32, -16, 11, 42],
                     [34, 45, 62, 62, 47, 36, 34])
    pot.rgb[z < peak] = (.08, .27, .44)
    pot.rgb[(z < peak) & (x > -108) & (x < -37+(z-58)*.95)] = (.16, .40, .55)
    snow = np.interp(x, [-57, -44, -40, -33, -27, -22, -15],
                     [55, 49, 52, 48, 53, 49, 53])
    pot.rgb[(z < peak) & (z > snow)] = IVORY
    front = 35+4*np.cos(4*pot.angle+2)+2*np.sin(12*pot.angle)
    pot.rgb[z < front] = ridge
    pot.band(0, 32, water)
    pot.band(0, 17, dusk)
    pot.band(9, 10.7, HONEY)
    for dx, level, length in [(-2, 31, 13), (.2, 28, 8), (-2, 25, 5), (1, 22, 3)]:
        pot.oval(-5+dx, level, length, .79, HONEY)
    for i in range(24):
        pot.oval(-252+i*22, 19+10*((i*7)%11)/11, 4+i%5, .67, (.38, .72, .77))

    # Vermilion torii rising from the blue lake, with a dark upturned cap.
    gate = (.98, .27, .13)
    for side in (-1, 1):
        dx = x-25-side*(10-.056*(z-27))
        pot.rgb[(abs(dx) < 1.85) & (z > 27) & (z < 52)] = gate
        pot.rgb[(abs(dx) < 2.3) & (z > 26) & (z < 30)] = INK
        for i in range(3):
            pot.oval(25+side*10+(-1)**i, 25-2.4*i, 3.4-.45*i, .75, gate)
    pot.rgb[(abs(x-25) < 14) & (abs(z-44.5) < 1.6)] = gate
    pot.rgb[(abs(x-25) < 2) & (abs(z-47) < 3)] = HONEY
    eaves = 50+.009*(x-25)**2
    pot.rgb[(abs(x-25) < 16) & (abs(z-eaves) < 1.9)] = gate
    pot.rgb[(abs(x-25) < 17.5) & (abs(z-eaves-2.5) < 1.1)] = INK
    pot.fire()


def _moon_rabbit(gold, blue):
    snow = material("Snow rabbit", "#fff1df", .35)
    blush = material("Moon rose", "#ef8390")
    eye = material("Garnet eye", "#552032", .28)
    blush["lifeLinework"] = "paint"
    eye["lifeLinework"] = "paint"
    lathe("Moon seat", (0, 0, .096), [(0, 0), (.024, 0), (.022, .004),
          (.019, .006), (0, .006)], blue)
    ring("Moon seat gilt", (0, 0, .101), .019, .0011, gold)
    arc, radii = [], []
    for i in range(57):
        t = i/56
        a = (.52+1.26*t)*pi
        arc.append((-.009+.024*cos(a), .004, .124+.024*sin(a)))
        radii.append(.00045+.0056*sin(pi*t)**.86)
    tube("Crescent moon", arc, radii, gold, 20)
    ellipsoid("Rabbit haunch", (.009, -.003, .111), (.014, .012, .012), snow)
    ellipsoid("Cotton tail", (.023, -.003, .107), (.006, .005, .006), snow)
    ring("Beni collar", (.006, -.007, .116), .011, .0017, material("Rabbit ribbon", "#ca2b40"))
    ellipsoid("Moon bell", (.006, -.019, .114), (.0027, .0026, .0027), gold)
    ellipsoid("Rabbit head", (.004, -.007, .125), (.0145, .0135, .013), snow)
    for side in (-1, 1):
        x = .006+side*.0068
        ear = ellipsoid("Rabbit ear", (x, -.004, .143), (.0046, .004, .0145), snow)
        ear.rotation_euler.y = .18+side*.19
        inside = ellipsoid("Blush", (x+.0004, -.0076, .144), (.0023, .0012, .010), blush)
        inside.rotation_euler.y = ear.rotation_euler.y
        ellipsoid("Ruby eye", (.004+side*.006, -.0195, .126), (.0017, .0012, .0021), eye)
        ellipsoid("Star glint", (.0037+side*.006, -.02055, .1267), (.00064, .00035, .00064), snow)
        ellipsoid("Cheek", (.004+side*.0083, -.0179, .1225), (.0026, .0011, .0013), blush)
        ellipsoid("Paw", (.006+side*.005, -.0145, .107), (.0042, .0046, .0056), snow)
    ellipsoid("Pink nose", (.004, -.0206, .123), (.0014, .0008, .001), blush)


def tsukimi_pot():
    blue = material("Midnight glaze", "#143659", .32)
    jade = material("Lake glaze", "#256780", .35)
    wood = material("Smoked walnut", "#693336", .85)
    cane = material("Bound rattan", "#c58847", .84)
    gold = _gold()
    _foot(.052, blue)
    _moonlit_lake(Enamel("Moonlit lake", [
        (0, .006), (.052, .006), (.066, .011), (.079, .022), (.085, .034),
        (.087, .045), (.086, .052), (.082, .061), (.075, .068), (.062, .075),
        (.048, .080), (.046, .085), (0, .085)
    ], (.055, .135, .26)))
    _spout([(-.067, -.016, .037), (-.111, -.018, .046), (-.111, -.037, .070),
            (-.125, -.057, .088)], [.024, .019, .012, .010, .012], blue, gold)
    lathe("Indigo lid", (0, 0, .083), [(0, 0), (.047, 0), (.050, .004), (.048, .007),
          (.037, .011), (.021, .015), (0, .015)], blue, 96)
    ring("Lid edge", (0, 0, .087), .0498, .001, gold)
    ring("Celadon line", (0, 0, .092), .043, .0015, jade)
    ellipsoid("Steam vent", (-.021, -.025, .095), (.0018, .0018, .001), "ink")
    _moon_rabbit(gold, blue)
    # Turn the socket, brass collars and rattan-bound grip on one common axis.
    def turned(name, profile, mat):
        part = lathe(name, (.055, -.032, .042), profile, mat)
        part.rotation_euler = (0, 1.32, -.69)
    turned("Socket", [(0, 0), (.024, 0), (.025, .022), (.019, .037),
                      (.017, .045), (0, .045)], jade)
    turned("Side grip", [(0, .042), (.017, .042), (.014, .061), (.0145, .090),
                         (.018, .121), (.0175, .125), (.015, .128), (0, .128)], wood)
    for z, r in [(.041, .018), (.048, .0168), (.118, .0185)]:
        turned("Brass ferrule", [(0, z), (r, z), (r, z+.003), (0, z+.003)], gold)
    turned("End grain", [(0, .127), (.012, .127), (.011, .129), (0, .129)],
           material("Walnut end grain", "#995133"))
    turned("Brass plug", [(0, .128), (.005, .128), (.004, .130), (0, .131)], gold)
    for i in range(9):
        z = .055+i*.004
        turned("Winding", [(0, z), (.0147, z), (.0156, z+.001),
                           (.0157, z+.0026), (.0148, z+.004), (0, z+.004)], cane)


OBJECTS = {
    "maneki-pot": maneki_pot,
    "hanami-pot": hanami_pot,
    "tsukimi-pot": tsukimi_pot,
}
