"""Wooden pieces for the illustrated storeroom. Dimensions are in metres."""

from math import copysign, cos, pi, radians, sin

from mathutils import Matrix

from craft import bar, box, ellipsoid, lathe, material, ring, rod


def reading_stool():
    # Three flared feet leave the stretcher triangle visible under the saddle.
    feet = [(-.193, -.092), (.193, -.092), (0, .141)]
    for x, y in feet:
        bar("Tapered foot", (x, y, .0028), (.73*x, .71*y, .297),
            .046, .044, "walnut", .008)
    for i, (x, y) in enumerate(feet):
        u, v = feet[(i+1) % len(feet)]
        rod("Lower stretcher", (.90*x, .90*y, .106), (.90*u, .90*v, .106),
            .009, "oak")
    pan = lathe("Riverstone seat pan", (0, 0, .274),
                [(0, 0), (.212, 0), (.251, .011), (.270, .027),
                 (.265, .037), (.246, .044), (0, .044)], "cedar")
    pan.scale.y = .71
    cushion = lathe("Padded linen saddle", (0, 0, .306),
                    [(0, 0), (.235, 0), (.257, .018), (.249, .040),
                     (.204, .052), (.121, .057), (0, .053)], "moss")
    cushion.scale.y = .70
    seam = ring("Bound cushion edge", (0, 0, .329), .255, .0028, "linen")
    seam.scale.y = .70
    for x in (-.067, .067):
        ellipsoid("Covered tuft", (x, 0, .362), (.009, .0065, .0023), "moss")
    box("Linen pull tab", (.029, -.177, .316), (.037, .020, .009), "rust", .002)


def letter_chest():
    box("Lower plinth", (0, 0, .021), (.663, .292, .042), "walnut", .008)
    box("Oversailing top board", (0, 0, .374), (.680, .302, .027), "walnut", .006)
    box("Back", (0, .130, .204), (.634, .019, .328), "cedar", .003)
    for x in (-.313, .313):
        box("Case side", (x, .005, .203), (.022, .262, .326), "cedar", .004)
        box("Front stile", (x, -.131, .204), (.032, .035, .326), "walnut", .003)
    for z in (.049, .171, .277):
        box("Shelf", (0, .001, z), (.621, .265, .015), "walnut", .003)
    box("Drawer partition", (.065, 0, .163), (.013, .260, .221), "walnut")
    for x in (-.105, .106):
        box("Sorting pigeonhole divider", (x, .006, .321), (.012, .255, .083), "cedar")

    def drawer(x, z, w, h, mat, pull_y):
        box("Drawer front", (x, pull_y, z), (w, .026, h), mat, .004)
        for px in (x-.021, x+.021):
            rod("Pull mounting post", (px, pull_y-.012, z),
                (px, pull_y-.028, z-.010), .0056, "brass")
        rod("Dipped pull bar", (x-.021, pull_y-.028, z-.010),
            (x+.021, pull_y-.028, z-.010), .0045, "brass")

    for x, width, mat in [(-.120, .349, "ink"), (.182, .218, "walnut")]:
        drawer(x, .110, width, .103, mat, -.135)
        drawer(x, .224, width, .088, mat, -.135)
    for x, y, count in [(-.202, -.025, 3), (.001, -.038, 2), (.200, .005, 4)]:
        for i in range(count):
            box("Sorted stationery", (x+i*.0015, y+i*.003, .287+i*.005),
                (.158, .147, .0048), "ivory" if i % 2 == 0 else "linen", .001)
        top = .2896+(count-1)*.005
        for side in (-1, 1):
            bar("Envelope flap", (x+side*.072, y+.060, top), (x, y-.004, top),
                .002, .001, "clay")
    for x in (-.284, .284):
        for y in (-.107, .107):
            rod("End-grain top plug", (x, y, .3868), (x, y, .3883), .006, "cedar")


def book_rest():
    angle = radians(57)
    incline = Matrix.Rotation(angle, 3, 'X')
    fold = radians(6)

    def point(x, along, lift):
        return (x, -.088+along*cos(angle)-lift*sin(angle),
                .061+along*sin(angle)+lift*cos(angle))

    def panel(name, x, along, lift, size, mat, tilt=0, bevel=.0015):
        obj = box(name, point(x, along, lift), size, mat, bevel)
        obj.rotation_euler = (incline @ Matrix.Rotation(tilt, 3, 'Y')).to_euler()

    for x in (-.125, .125):
        box("Runner", (x, .008, .010), (.031, .217, .020), "walnut", .005)
        bar("Easel prop", (x, .105, .017), point(x, .216, -.012),
            .016, .017, "cedar", .003)
    box("Runner crossbar", (0, -.078, .038), (.292, .039, .043), "walnut", .004)
    for side in (-1, 1):
        x = side*.096
        panel("Folding board", x, .119, -.004, (.184, .246, .014), "cedar")
        panel("Book cover", x, .129, .019, (.184, .251, .009), "ink", -side*fold)
        panel("Cream leaves", x, .129, .027, (.176, .242, .013), "linen", -side*fold)
        panel("Open page", x, .129, .0342, (.171, .236, .002), "ivory", -side*fold)
        # Broken strokes suggest vertical lines of type at miniature scale.
        for column in range(4):
            px = side*(.045+column*.023)
            lift = .036+(abs(px)-.096)*sin(fold)
            for line in range(8-column%3):
                t = .196-line*.015
                weight = .0035 if (line+column)%3 else .0052
                panel("Printed type", px, t, lift, (weight, .0085, .0008),
                      "walnut", -side*fold, 0)
    panel("Brick-red ribbon", .030, .111, .032, (.009, .237, .002), "rust")
    panel("Rounded lower ledge", 0, .002, .032, (.400, .020, .066), "walnut", bevel=.005)
    for x in (-.172, .172):
        rod("Ledge pin", point(x, .001, .063), point(x, .001, .067), .0037, "brass")


def tea_cart():
    for x in (-.251, .251):
        rod("Wheel axle", (x, -.188, .068), (x, .188, .068), .010, "iron")
        for side in (-1, 1):
            y = side*.177
            rod("Dark tyre", (x, y-.012, .068), (x, y+.012, .068), .068, "ink", 40)
            rod("Wheel face", (x, y+side*.012, .068), (x, y+side*.016, .068),
                .052, "cedar", 36)
            rod("Hubcap", (x, y+side*.016, .068), (x, y+side*.020, .068), .012, "brass")
    for x in (-.267, .267):
        for y in (-.145, .145):
            box("Corner upright", (x, y, .300), (.028, .032, .444), "walnut", .005)
    for i in range(8):
        box("Lower shelf slat", (0, -.139+i*.040, .150), (.565, .032, .014), "cedar", .003)
    for y in (-.151, .151):
        box("Lower shelf bearer", (0, y, .134), (.569, .031, .024), "walnut", .004)
    box("Tea tray base", (0, 0, .519), (.626, .380, .025), "cedar", .007)
    for y in (-.182, .182):
        box("Low tray rim", (0, y, .541), (.626, .016, .028), "walnut", .004)
    for x in (-.304, .304):
        box("Tray end", (x, 0, .541), (.016, .350, .028), "walnut", .004)
    for y in (-.143, .143):
        bar("Sloping handle arm", (.267, y, .445), (.421, y, .624),
            .020, .020, "walnut", .004)
    rod("Push grip", (.421, -.164, .624), (.421, .164, .624), .017, "oak", 24)

    cx, cy, z = -.112, .003, .532
    lathe("Iron tea kettle", (cx, cy, z),
          [(.043, 0), (.077, .016), (.088, .065), (.078, .112),
           (.059, .131), (.043, .135), (0, .135)], "iron")
    lathe("Bronze kettle lid", (cx, cy, z+.134),
          [(0, 0), (.055, 0), (.049, .006), (.023, .012), (0, .012)], "brass")
    ellipsoid("Lid button", (cx, cy, z+.153), (.012, .012, .009), "ink")
    # One continuous wrapped bow rises clear of the removable lid.
    prev = None
    for i in range(15):
        a = pi*i/14
        pos = (cx+.072*cos(a), cy+.008, z+.099+.112*sin(a))
        if prev is not None:
            rod("Wrapped handle", prev, pos, .006, "walnut", 12)
        prev = pos
    bar("Kettle spout", (cx-.049, cy-.040, z+.045),
        (cx-.104, cy-.074, z+.110), .033, .029, "iron", .007)
    for x, y in ((.089, -.048), (.181, .049)):
        lathe("Celadon teacup", (x, y, z), [(.027, 0), (.035, .007), (.039, .052),
              (.039, .060), (.034, .060), (.031, .019), (0, .016)], "moss", 32)
        ring("Cup rim", (x, y, z+.060), .0365, .0025, "linen")
    for i in range(3):
        box("Folded tea cloth", (.105, -.015, .165+i*.011), (.179, .17, .012),
            "linen" if i != 1 else "rust", .004)


def rain_clock():
    # The dial drum rests on an open pendulum arch above a stepped foot.
    box("Clock foot", (0, 0, .011), (.290, .134, .022), "walnut", .006)
    box("Plinth bead", (0, 0, .026), (.271, .121, .012), "cedar", .003)
    box("Pendulum well back", (0, .047, .105), (.227, .014, .155), "ink", .004)
    for x in (-.102, .102):
        box("Clock pillars", (x, 0, .115), (.035, .105, .175), "walnut", .006)
        box("Front fluting", (x, -.053, .106), (.009, .004, .128), "cedar", .0015)
    dial_z = .247
    rod("Round crown", (0, -.056, dial_z), (0, .054, dial_z), .131, "walnut", 64)
    rod("Crown inlay", (0, -.060, dial_z), (0, -.054, dial_z), .121, "brass", 64)
    rod("Dial", (0, -.065, dial_z), (0, -.059, dial_z), .112, "ivory", 64)
    for hour in range(12):
        a = hour*pi/6
        outer = .100
        inner = .081 if hour % 3 == 0 else .091
        bar("Hour index", (inner*sin(a), -.067, dial_z+inner*cos(a)),
            (outer*sin(a), -.067, dial_z+outer*cos(a)),
            .005 if hour % 3 == 0 else .003, .002, "walnut")
    for a, length, thick, y, mat in [(radians(-52), .057, .009, -.070, "iron"),
                                       (radians(50), .084, .006, -.074, "walnut")]:
        bar("Clock hand", (-.010*sin(a), y, dial_z-.010*cos(a)),
            (length*sin(a), y, dial_z+length*cos(a)), thick, .003, mat, .001)
    rod("Pinion", (0, -.078, dial_z), (0, -.074, dial_z), .0062, "brass")
    bar("Pendulum stem", (-.012, -.007, .073), (0, -.007, .170),
        .006, .005, "brass", .001)
    ellipsoid("Pendulum bob", (-.012, -.007, .073), (.025, .010, .032), "brass")


def tatami_window_seat():
    # Floor centre is the origin, so the original bedroom seat can be placed anywhere.
    edge = material("Bedroom putty trim", "c9c3b8", .84)
    pine = material("Bedroom painted wood", "eae7e0", .76)
    straw = material("Tatami unbleached straw", "cdc8aa", .96)
    weave = material("Tatami warp fibers", "bfb99e", .98)
    weave["lifeLinework"] = "paint"
    border = material("Tatami greige fabric binding", "a8a78e", .96)
    sage = material("Bedroom pale sage", "aab5a6", .95)
    ink = material("Bedroom slate accent", "637481", .92)
    cream = material("Bedroom ivory cotton", "f2eee6", .96)
    amber = material("Bedroom muted ochre", "c3a76e", .91)
    rust = material("Bedroom muted terracotta", "b97a66", .9)

    box("Tatami recessed toe kick", (0, 0, .046), (1.30, .57, .092), edge, .010)
    box("Tatami platform", (0, 0, .191), (1.40, .66, .216), pine, .015)
    box("Tatami mat", (0, 0, .316), (1.368, .634, .044), straw, .008)
    for side in (-1, 1):
        box("Tatami stitched edge", (side*.663, 0, .338), (.032, .634, .006), border, .002)
    for i in range(21):
        box("Tatami woven row", (0, -.30+i*.030, .339), (1.286, .003, .002), weave)
    cushion = box("Tatami seat cushion", (-.255, .015, .380), (.455, .408, .082), sage, .036)
    cushion.rotation_euler.z = -.08

    book_x, book_y = .395, -.020
    box("Picture book cover", (book_x, book_y, .352), (.33, .232, .023), ink, .006)
    for side in (-1, 1):
        page = box("Open picture book page", (book_x+side*.078, book_y, .373),
                   (.155, .215, .016), cream, .004)
        page.rotation_euler.y = -side*.11
    for offset, paint in ((-.078, sage), (.045, amber), (.096, rust)):
        slope = .11 if offset < 0 else -.11
        height = .383-(offset-copysign(.078, offset))*sin(slope)
        mark = box("Picture book illustration", (book_x+offset, book_y+.012, height),
                   (.039, .074, .003), paint, .001)
        mark.rotation_euler.y = slope


OBJECTS = {
    "reading-stool": reading_stool,
    "letter-chest": letter_chest,
    "book-rest": book_rest,
    "tea-cart": tea_cart,
    "rain-clock": rain_clock,
    "tatami-window-seat": tatami_window_seat,
}
