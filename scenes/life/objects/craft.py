"""Common shapes and finishes for the storeroom miniatures. Dimensions are metres."""
from math import cos, sin, tau

import bpy
from mathutils import Matrix, Vector


PALETTE = {
    "walnut": "#694332", "cedar": "#b67751", "oak": "#c69b69",
    "ink": "#393937", "moss": "#737d61", "linen": "#d7c8ab",
    "brass": "#b59257", "clay": "#a45b43", "ivory": "#eee3c8",
    "rust": "#99503a", "iron": "#4b4e4b",
}


def material(name, hexcolor, roughness=.65, metallic=0, emission=0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    channels = bytes.fromhex(hexcolor.lstrip("#"))
    rgb = [c / 255 for c in channels[:3]]
    rgba = tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb) + (1,)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = rgba
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if emission:
        shader.inputs["Emission Color"].default_value = rgba
        shader.inputs["Emission Strength"].default_value = emission
    return mat


def finish(obj, name, mat):
    obj.name = name
    if isinstance(mat, str):
        mat = material(mat, PALETTE[mat], metallic=.56 if mat in ("brass", "iron") else 0)
    obj.data.materials.append(mat)
    return obj


def box(name, loc, size, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.data.transform(Matrix.Diagonal((*size, 1)))
    if bevel:
        mod = obj.modifiers.new("Rounded joinery", "BEVEL")
        mod.width = min(bevel, min(size) * .45)
        mod.segments = 3
        mod.harden_normals = True
        normal = obj.modifiers.new("Flat faces", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return finish(obj, name, mat)


def rod(name, start, end, radius, mat, vertices=16):
    a, b = Vector(start), Vector(end)
    axis = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=axis.length,
                                        location=(a + b) / 2)
    obj = bpy.context.object
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4 and abs(face.normal.z) < .5
    return finish(obj, name, mat)


def bar(name, start, end, width, depth, mat, bevel=0):
    a, b = Vector(start), Vector(end)
    obj = box(name, (a + b) / 2, (width, depth, (b - a).length), mat, bevel)
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return obj


def ellipsoid(name, loc, radii, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=loc)
    obj = bpy.context.object
    obj.data.transform(Matrix.Diagonal((*radii, 1)))
    for face in obj.data.polygons:
        face.use_smooth = True
    return finish(obj, name, mat)


def ring(name, loc, major, minor, mat):
    bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=major, minor_radius=minor,
                                    major_segments=48, minor_segments=12)
    obj = bpy.context.object
    for face in obj.data.polygons:
        face.use_smooth = True
    return finish(obj, name, mat)


def lathe(name, loc, profile, mat, segments=48):
    profile = list(profile)
    closed = profile[0] == profile[-1]
    if closed:
        profile.pop()
    vertices, rows, faces = [], [], []
    for radius, z in profile:
        row = []
        for i in range(1 if radius == 0 else segments):
            row.append(len(vertices))
            angle = tau * i / segments
            vertices.append((radius * cos(angle), radius * sin(angle), z))
        rows.append(row)
    connections = list(zip(rows, rows[1:]))
    if closed:
        connections.append((rows[-1], rows[0]))
    for lower, upper in connections:
        for i in range(segments):
            j = (i + 1) % segments
            if len(lower) == 1 and len(upper) == 1:
                continue
            if len(lower) == 1:
                faces.append((lower[0], upper[j], upper[i]))
            elif len(upper) == 1:
                faces.append((lower[i], lower[j], upper[0]))
            else:
                faces.append((lower[i], lower[j], upper[j], upper[i]))
    if not closed:
        if len(rows[0]) > 1:
            faces.append(tuple(reversed(rows[0])))
        if len(rows[-1]) > 1:
            faces.append(tuple(rows[-1]))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = abs(face.normal.z) < .999
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return finish(obj, name, mat)
