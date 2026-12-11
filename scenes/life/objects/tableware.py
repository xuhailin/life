"""Small objects for the study, modelled in metres with the front facing -Y."""
from math import cos, exp, pi, sin, sqrt

import bpy
from mathutils import Vector

from craft import box, ellipsoid, lathe, material, ring, rod


def _mesh(name, verts, faces, mat, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    data.materials.append(mat)
    for face in data.polygons:
        face.use_smooth = smooth
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def _tube(name, points, radii, mat, sides=12, bore=False, smooth=True):
    """Sweep a profile; a bore folds the mesh inside the last ring for a hollow lip."""
    points = [Vector(point) for point in points]
    verts, faces = [], []
    normal = Vector((0, 1, 0))
    for i, center in enumerate(points):
        axis = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        normal -= axis * normal.dot(axis)
        if normal.length < .001:
            normal = axis.cross(Vector((1, 0, 0)))
        normal.normalize()
        tangent = axis.cross(normal)
        directions = [normal * cos(2 * pi * j / sides) + tangent * sin(2 * pi * j / sides)
                      for j in range(sides)]
        verts.extend(center + radii[i] * v for v in directions)
    if bore:
        verts.extend(points[-1] + radii[-1] * .74 * v for v in directions)
        inset = min(radii[-1] * 1.4, (points[-1] - points[-2]).length * .8)
        verts.extend(points[-1] - axis * inset + radii[-1] * .61 * v for v in directions)
    rings = len(verts) // sides
    for i in range(rings - 1):
        for j in range(sides):
            k = (j + 1) % sides
            faces.append((i*sides+j, i*sides+k, (i+1)*sides+k, (i+1)*sides+j))
    faces += [tuple(reversed(range(sides))), tuple(range((rings-1)*sides, rings*sides))]
    return _mesh(name, verts, faces, mat, smooth)


def _bezier(a, b, c, d, n=16):
    a, b, c, d = map(Vector, (a, b, c, d))
    return [(1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d
            for t in (i/n for i in range(n+1))]


def moon_lantern():
    paper = material("Apricot washi", "#FFE7AC", .87, emission=.36)
    fibre = material("Amber paper fold", "#DFC193", .84, emission=.15)
    bamboo = material("Smoke stained bamboo", "#4F392B")
    brass = material("Aged lantern pins", "#A68048", .43, .55)
    lathe("Stepped lantern foot", (0, 0, 0), [(0, 0), (.071, 0), (.079, .005),
          (.079, .012), (.068, .016), (.067, .024), (.08, .025), (.081, .031), (0, .031)], bamboo)
    ring("Foot inlay", (0, 0, .012), .0765, .0018, brass)
    # Each interval folds out over a bamboo hoop and in again between hoops.
    bands = 12
    radius = lambda t: .072 + .055 * sin(pi*t)**.79
    profile = [(0, .030), (.072, .030)]
    for i in range(bands):
        t = (i + .5) / bands
        profile.append((radius(t)-.002, .030 + .208*t))
        t = (i+1) / bands
        profile.append((radius(t), .030 + .208*t))
        if i < bands-1:
            ring("Bamboo hoop under washi", (0, 0, .030+.208*t), radius(t)-.0003, .00125, fibre)
    lathe("Pleated moon shade", (0, 0, 0), profile + [(0, .238)], paper, 64)
    lathe("Lacquer crown", (0, 0, .238), [(0, 0), (.076, 0), (.077, .006),
          (.066, .010), (.064, .017), (.052, .017), (.05, .011), (0, .011)], bamboo)
    points = [(.081*cos(pi*i/32), 0, .249+.11*sin(pi*i/32)) for i in range(33)]
    _tube("Bent bamboo bail", points, [.0038]*len(points), bamboo)
    for sign in (-1, 1):
        rod("Brass hinge", (sign*.065, 0, .247), (sign*.085, 0, .247), .0055, brass)


def persimmon_pot():
    glaze = material("Ripe persimmon glaze", "#A45239", .32)
    edge = material("Iron red glaze pool", "#774131", .34)
    bare = material("Unglazed stoneware foot", "#A27B5D", .86)
    lathe("Turning foot", (0, 0, 0), [(0, 0), (.038, 0), (.042, .003), (.042, .011), (0, .011)], bare)
    body = [(0, .006), (.041, .006), (.054, .012), (.066, .023), (.074, .04),
            (.076, .056), (.073, .071), (.065, .081), (.048, .091), (.04, .092),
            (.041, .096), (.033, .096), (0, .09)]
    lathe("Thrown teapot", (0, 0, 0), body, glaze)
    # Three tapered slip strokes follow the turned wall under the glaze.
    slip = material("Golden slip brushwork", "#D8AE7C", .62)
    slip["lifeLinework"] = "paint"
    for a, z, turn, rise, belly in [
        (-1.70, .040, .42, .017, .0010),
        (-1.57, .046, .16, .015, .0026),
        (-1.48, .050, .25, .003, .0023),
    ]:
        verts, faces = [], []
        for i in range(13):
            t = i / 12
            angle = a + turn*t
            height = z + rise*t + .0016*sin(pi*t)
            for side in (-1, 1):
                level = height + side*belly*(.045 + sin(pi*t)**.82)
                for (r0, z0), (r1, z1) in zip(body, body[1:]):
                    if z0 <= level < z1:
                        radius = r0 + (r1-r0)*(level-z0)/(z1-z0) + .00028
                        break
                verts.append((radius*cos(angle), radius*sin(angle), level))
            if i:
                n = 2*i
                faces.append((n-2, n, n+1, n-1))
        _mesh("Persimmon leaf brushstroke", verts, faces, slip, True)
    lathe("Lidded shoulder", (0, 0, .093), [(0, 0), (.041, 0), (.042, .003),
          (.039, .006), (.025, .012), (.012, .014), (0, .014)], glaze)
    ring("Lid rim", (0, 0, .096), .0405, .0012, edge)
    lathe("Thumb button", (0, 0, .105), [(0, 0), (.009, 0), (.008, .006),
          (.014, .008), (.015, .012), (.012, .016), (0, .016)], edge)
    ellipsoid("Steam vent", (.025, -.01, .1039), (.0016, .0016, .0009), "ink")
    _tube("Pinched pouring lip", [(-.052, -.019, .034), (-.068, -.023, .046),
          (-.085, -.026, .060), (-.1, -.028, .084), (-.112, -.030, .09)],
          [.022, .020, .014, .010, .0105], glaze, 28, bore=True)
    _tube("Hollow side grip", [(.049, -.024, .051), (.066, -.033, .057),
          (.091, -.046, .064), (.114, -.057, .069), (.131, -.065, .074)],
          [.023, .021, .013, .014, .016], edge, 32, bore=True)


def _leaf(name, start, control1, control2, end, width, mat):
    points = _bezier(start, control1, control2, end, 12)
    verts, faces = [], []
    for i, p in enumerate(points):
        wave = sin(pi*i/(len(points)-1))
        spread = Vector((0, width*wave, width*.38*wave))
        verts.extend([p-spread, p+Vector((0, 0, width*.24*wave)), p+spread])
        if i:
            k = 3*i
            faces.extend([(k-3, k, k+1, k-2), (k-2, k+1, k+2, k-1)])
    return _mesh(name, verts, faces, mat, True)


def reed_vase():
    glaze = material("Ash celadon", "#A5B7A4", .33)
    lip = material("Olive firing line", "#738775", .46)
    stems = material("Dry rush", "#9A9260")
    grass = material("Sage leaf", "#727F57")
    seed = material("Oat husk", "#BC9B66")
    lathe("Pear shaped bud vase", (0, 0, 0), [(0, 0), (.027, 0), (.029, .004),
          (.029, .008), (.04, .014), (.051, .032), (.054, .053), (.048, .075),
          (.035, .091), (.022, .105), (.012, .121), (.011, .138), (.014, .142),
          (.013, .146), (.009, .146), (.008, .133), (0, .130)], glaze)
    ring("Celadon mouth", (0, 0, .144), .012, .0016, lip)
    stems_data = [
        ((-.002, 0, .131), (-.016, .006, .224), (-.071, .012, .306), (-.113, .01, .329)),
        ((.003, 0, .132), (.007, -.02, .215), (.031, -.021, .281), (.068, -.014, .306)),
        ((0, .002, .130), (.013, -.002, .182), (.044, .014, .247), (.103, .025, .247)),
    ]
    for i, controls in enumerate(stems_data):
        pts = _bezier(*controls, 26)
        _tube("Arcing reed", pts, [.00145-.0009*j/26 for j in range(27)], stems, 7)
        if i < 2:
            for j in range(14, 26):
                side = -1 if j%2 else 1
                a = pts[j]
                b = a + Vector((side*.011, side*.004, .013))
                mid = a.lerp(b, .60)
                _tube("Rice shaped spikelet", [a, mid, b], [.0005, .0025, .0002], seed, 8)
    _leaf("Falling leaf", (.014, .001, .185), (.04, -.014, .218), (.086, -.009, .200),
          (.099, -.022, .175), .006, grass)
    _leaf("Twisted rush leaf", (-.016, .005, .203), (-.037, .003, .252), (-.077, -.013, .253),
          (-.092, -.022, .239), .0045, grass)


def pencil_tray():
    wood = material("Carved chestnut", "#956443", .73)
    pale = material("Sharpened cedar", "#D9AD78", .82)
    graphite = material("Graphite", "#404044", .35, .22)
    green = material("Moss pencil enamel", "#536553", .46)
    red = material("Oxblood brush lacquer", "#793C34", .42)
    hair = material("Brown brush hair", "#654B3F")
    # Vary X extents across Y to round the corners; carve three continuous channels.
    nx, ny = 36, 36
    verts, faces = [], []
    for j in range(ny+1):
        y = (j/ny-.5)*.112
        d = max(0, abs(y)-.041)
        xmax = .145 + sqrt(max(0, .015**2-d*d))
        for i in range(nx+1):
            x = (2*i/nx-1)*xmax
            fade = min(1, max(0, (xmax-abs(x))/.024))
            centers = [-.033 + .002*sin(22*x), .0015*sin(23*x), .033 + .002*sin(19*x+.6)]
            grooves = sum(exp(-((y-c)/.0085)**2) for c in centers)
            verts.append((x, y, .017 - .010*fade*grooves))
            if i and j:
                k = j*(nx+1)+i
                faces.append((k-nx-2, k-nx-1, k, k-1))
    contour = (list(range(nx+1)) + [j*(nx+1)+nx for j in range(1, ny+1)]
               + [ny*(nx+1)+i for i in reversed(range(nx))]
               + [j*(nx+1) for j in reversed(range(1, ny))])
    base = len(verts)
    verts.extend((verts[k][0]*.993, verts[k][1]*.988, 0) for k in contour)
    for j, k in enumerate(contour):
        q = (j+1)%len(contour)
        faces.append((k, base+j, base+q, contour[q]))
    faces.append(tuple(reversed(range(base, base+len(contour)))))
    _mesh("Three carved tide channels", verts, faces, wood, True)
    def pen(name, pts, radii, mat, sides=16):
        return _tube(name, pts, radii, mat, sides, smooth=sides>6)
    pen("Hexagonal pencil", [(-.086, -.032, .014), (.070, -.032, .014)], [.0044]*2, green, 6)
    pen("Exposed pencil wood", [(.070, -.032, .014), (.082, -.032, .014)], [.0044, .0012], pale, 6)
    pen("Graphite point", [(.082, -.032, .014), (.086, -.032, .014)], [.0012, .00015], graphite, 6)
    pen("Brush shaft", [(-.097, .033, .014), (-.085, .033, .014), (.052, .033, .014)],
        [.0022, .0032, .0045], red)
    rod("Brush ferrule", (.052, .033, .014), (.066, .033, .014), .0046, "brass")
    pen("Tapered brush", [(.066, .033, .014), (.072, .033, .014), (.092, .032, .013)],
        [.0042, .0045, .00035], hair)


def wind_chime():
    green = material("Rain washed bronze", "#477E79", .37, .49)
    patina = material("Oxidised bell lip", "#375951", .5, .42)
    brass = material("Brushed brass", "#A98752", .43, .56)
    thread = material("Braided indigo cord", "#424C55")
    paper = material("Mulberry paper", "#DAD8BA", .92)
    post = [(-.060, .003, .017), (-.060, .003, .247), (-.060, .003, .264)]
    post.extend([(-.043-.017*cos(pi*t/2), .003, .264+.017*sin(pi*t/2))
                 for t in (i/10 for i in range(1, 11))])
    post.append((.065, .003, .281))
    box("Oiled keyaki plinth", (0, 0, .009), (.18, .083, .018), "walnut", .008)
    lathe("Post socket", (-.060, .003, .018), [(0, 0), (.011, 0), (.012, .003),
          (.007, .006), (.007, .012), (0, .012)], brass)
    _tube("Bent brass standard", post, [.0037]*len(post), brass, 16)
    x, y = .037, .003
    rod("Bell hanger", (x, y, .282), (x, y, .254), .00115, thread, 8)
    lathe("Bell dome with hollow skirt", (x, y, .195), [(.041, 0), (.042, .004),
          (.039, .017), (.032, .036), (.021, .047), (.009, .051), (.005, .054),
          (0, .054), (0, .049), (.014, .045), (.027, .036), (.035, .017),
          (.038, .002), (.041, 0)], green)
    ring("Striking rim", (x, y, .198), .041, .0017, patina)
    ellipsoid("Top button", (x, y, .25), (.0045, .0045, .0058), brass)
    rod("Clapper thread", (x, y, .242), (x, y, .154), .00085, thread, 8)
    ellipsoid("Bell tongue", (x, y, .19), (.006, .006, .009), brass)
    pts = [(x-.009, y-.001, .155), (x+.010, y, .155), (x+.014, y-.004, .116),
           (x-.007, y-.009, .116), (x+.003, y-.012, .066), (x+.022, y-.004, .068)]
    _mesh("Bent paper tanzaku", pts, [(0, 3, 2, 1), (3, 4, 5, 2)], paper)
    for i in range(3):
        a = Vector(pts[3]).lerp(Vector(pts[4]), .62+.10*i)
        b = Vector(pts[2]).lerp(Vector(pts[5]), .67+.10*i)
        a.y -= .0007
        b.y -= .0007
        rod("Printed rain stripe", a, b, .00052, green, 6)


OBJECTS = {
    "moon-lantern": moon_lantern,
    "persimmon-pot": persimmon_pot,
    "reed-vase": reed_vase,
    "pencil-tray": pencil_tray,
    "wind-chime": wind_chime,
}
