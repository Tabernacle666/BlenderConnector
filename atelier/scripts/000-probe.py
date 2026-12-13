"""Test of the manual workshop round trip; not an OASIS production asset."""
import bpy
from math import radians

VIEWS = ["three_quarters"]
FRAME = 1

def build(output_dir):
    bpy.context.scene.unit_settings.system = "METRIC"
    mat = bpy.data.materials.new("Probe yellow")
    mat.diffuse_color = (0.8, 0.45, 0.04, 1)
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = "ATELIER_PROBE"
    obj.dimensions = (0.45, 0.08, 0.30)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = obj.modifiers.new("Machined corners", "BEVEL")
    mod.width = 0.012
    mod.segments = 6
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.materials.append(mat)
    for x in (-0.18, 0.18):
        for z in (-0.11, 0.11):
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.012, depth=0.012,
                                               location=(x, -0.045, z), rotation=(radians(90), 0, 0))
            bpy.context.object.name = "Bolt head"
