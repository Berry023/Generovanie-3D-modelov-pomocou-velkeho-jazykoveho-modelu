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
    name="sedenie",
    primitive="cube",
    location=(0.0, 0.0, 0.3),
    scale=(0.4, 0.075, 0.2),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.9, 0.8, 0.7),
)
add_part(
    name="zábranica_predna_lava",
    primitive="cube",
    location=(-0.425, 0.0, 0.3),
    scale=(0.025, 0.075, 0.2),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.9, 0.8, 0.7),
)
add_part(
    name="zábranica_predna_prava",
    primitive="cube",
    location=(0.425, 0.0, 0.3),
    scale=(0.025, 0.075, 0.2),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.9, 0.8, 0.7),
)
add_part(
    name="zábranica_zadna_lava",
    primitive="cube",
    location=(-0.425, 0.0, 0.3),
    scale=(0.025, 0.075, 0.2),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.9, 0.8, 0.7),
)
add_part(
    name="zábranica_zadna_prava",
    primitive="cube",
    location=(0.425, 0.0, 0.3),
    scale=(0.025, 0.075, 0.2),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.9, 0.8, 0.7),
)
add_part(
    name="opora_predna_lava",
    primitive="cone",
    location=(-0.38, -0.055, 0.05),
    scale=(0.02, 0.02, 0.05),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.6, 0.4, 0.3),
)
add_part(
    name="opora_predna_prava",
    primitive="cone",
    location=(0.38, -0.055, 0.05),
    scale=(0.02, 0.02, 0.05),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.6, 0.4, 0.3),
)
add_part(
    name="opora_zadna_lava",
    primitive="cone",
    location=(-0.38, 0.055, 0.05),
    scale=(0.02, 0.02, 0.05),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.6, 0.4, 0.3),
)
add_part(
    name="opora_zadna_prava",
    primitive="cone",
    location=(0.38, 0.055, 0.05),
    scale=(0.02, 0.02, 0.05),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.6, 0.4, 0.3),
)

bpy.ops.object.light_add(type="SUN", location=(5, -5, 8))
bpy.context.active_object.data.energy = 3.0
