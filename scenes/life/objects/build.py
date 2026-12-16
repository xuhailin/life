"""Rebuild all original GLBs or the object IDs supplied after Blender's '--'."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy


HERE = Path(__file__).resolve().parent
DEST = HERE.parents[2] / "docs" / "life" / "assets" / "storage" / "originals"
sys.path.insert(0, str(HERE))


def export_object(key, build):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    footprints = build()
    bpy.ops.object.select_all(action="SELECT")
    pieces = list(bpy.context.selected_objects)
    if not pieces:
        raise ValueError(f"{key} has no geometry")
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.convert(target="MESH")

    # An identity transform keeps the edited piece's origin and axes consistent on export.
    anchor = bpy.data.objects.new(key, bpy.data.meshes.new(key))
    anchor["lifeFinish"] = "cel"
    if footprints:
        # Contact patches in glTF's horizontal XZ plane, before the gallery scales the mesh.
        anchor["lifeFootprints"] = footprints
    bpy.context.collection.objects.link(anchor)
    anchor.select_set(True)
    bpy.context.view_layer.objects.active = anchor
    bpy.ops.object.join()
    with TemporaryDirectory(dir=DEST) as stage:
        output = Path(stage) / f"{key}.glb"
        result = bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB",
                                          use_selection=True, export_extras=True, export_animations=False,
                                          export_cameras=False, export_lights=False)
        if "FINISHED" not in result:
            raise RuntimeError(f"GLB export failed for {key}")
        os.replace(output, DEST / output.name)


bpy.ops.wm.read_factory_settings(use_empty=True)
from woodcraft import OBJECTS as woodcraft
from stools import OBJECTS as stools
from tableware import OBJECTS as tableware
from lanterns import OBJECTS as lanterns
from teapots import OBJECTS as teapots

objects = {**woodcraft, **stools, **tableware, **lanterns, **teapots}
requested = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
unknown = set(requested) - objects.keys()
if unknown:
    raise ValueError("Unknown object IDs: " + ", ".join(sorted(unknown)))
DEST.mkdir(parents=True, exist_ok=True)
for key in requested or objects:
    export_object(key, objects[key])
