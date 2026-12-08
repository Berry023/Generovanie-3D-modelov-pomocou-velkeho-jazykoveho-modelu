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
    name="seat",
    primitive="cube",
    location=(0.0, 0.0, 0.48),
    scale=(0.6, 0.15, 0.03),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.5, 0.3, 0.2),
)
add_part(
    name="support_left_front",
    primitive="cylinder",
    location=(-0.58, -0.13, 0.225),
    scale=(0.02, 0.02, 0.225),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.3, 0.2, 0.1),
)
add_part(
    name="support_right_front",
    primitive="cylinder",
    location=(0.58, -0.13, 0.225),
    scale=(0.02, 0.02, 0.225),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.3, 0.2, 0.1),
)
add_part(
    name="support_left_back",
    primitive="cylinder",
    location=(-0.58, 0.13, 0.225),
    scale=(0.02, 0.02, 0.225),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.3, 0.2, 0.1),
)
add_part(
    name="support_right_back",
    primitive="cylinder",
    location=(0.58, 0.13, 0.225),
    scale=(0.02, 0.02, 0.225),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.3, 0.2, 0.1),
)
add_part(
    name="top",
    primitive="cube",
    location=(0.0, 0.0, 0.525),
    scale=(0.6, 0.15, 0.015),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.5, 0.3, 0.2),
)

bpy.ops.object.light_add(type="SUN", location=(5, -5, 8))
bpy.context.active_object.data.energy = 3.0
