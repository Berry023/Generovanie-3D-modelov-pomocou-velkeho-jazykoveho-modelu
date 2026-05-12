import bpy

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()


def add_part(name, primitive, location, scale, rotation_euler, color):
    if primitive == "cube":
        bpy.ops.mesh.primitive_cube_add(location=location)
    elif primitive == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(location=location)
    elif primitive == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(location=location)
    elif primitive == "cone":
        bpy.ops.mesh.primitive_cone_add(location=location)

    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rotation_euler

    mat = bpy.data.materials.new(name=name + "_mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    r, g, b = color
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    obj.data.materials.append(mat)



add_part(
    name="noha_predna_lava",
    primitive="cylinder",
    location=(-0.6, -0.375, 0.4),
    scale=(0.02, 0.02, 0.8),
    rotation_euler=(0, 0, 0),
    color=(0.4, 0.2, 0.06),
)
add_part(
    name="noha_predna_prava",
    primitive="cylinder",
    location=(0.6, -0.375, 0.4),
    scale=(0.02, 0.02, 0.8),
    rotation_euler=(0, 0, 0),
    color=(0.4, 0.2, 0.06),
)
add_part(
    name="noha_zadna_lava",
    primitive="cylinder",
    location=(-0.6, 0.375, 0.4),
    scale=(0.02, 0.02, 0.8),
    rotation_euler=(0, 0, 0),
    color=(0.4, 0.2, 0.06),
)
add_part(
    name="noha_zadna_prava",
    primitive="cylinder",
    location=(0.6, 0.375, 0.4),
    scale=(0.02, 0.02, 0.8),
    rotation_euler=(0, 0, 0),
    color=(0.4, 0.2, 0.06),
)
add_part(
    name="sedak",
    primitive="cube",
    location=(0, 0, 0.375),
    scale=(1.2, 0.75, 0.04),
    rotation_euler=(0, 0, 0),
    color=(0.5, 0.25, 0.08),
)
add_part(
    name="hlavná_ľudovodnica",
    primitive="cube",
    location=(0, 0, 0.45),
    scale=(0.1, 0.6, 0.04),
    rotation_euler=(0, 0, 0),
    color=(0.3, 0.3, 0.3),
)
add_part(
    name="vedľajší_ľudovodník",
    primitive="cube",
    location=(-0.15, 0, 0.45),
    scale=(0.08, 0.6, 0.04),
    rotation_euler=(0, 0, 0),
    color=(0.3, 0.3, 0.3),
)

bpy.ops.object.light_add(type="SUN", location=(5, -5, 8))
bpy.context.active_object.data.energy = 3.0
