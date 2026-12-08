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
    location=(0.0, 0.0, 0.525),
    scale=(0.2, 0.225, 0.025),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.4, 0.3, 0.2),
)
add_part(
    name="leg_front_left",
    primitive="cylinder",
    location=(-0.175, -0.2, 0.25),
    scale=(0.025, 0.025, 0.25),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.4, 0.3, 0.2),
)
add_part(
    name="leg_front_right",
    primitive="cylinder",
    location=(0.175, -0.2, 0.25),
    scale=(0.025, 0.025, 0.25),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.4, 0.3, 0.2),
)
add_part(
    name="leg_back_left",
    primitive="cylinder",
    location=(-0.175, 0.2, 0.25),
    scale=(0.025, 0.025, 0.25),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.4, 0.3, 0.2),
)
add_part(
    name="leg_back_right",
    primitive="cylinder",
    location=(0.175, 0.2, 0.25),
    scale=(0.025, 0.025, 0.25),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.4, 0.3, 0.2),
)
add_part(
    name="backrest",
    primitive="cube",
    location=(0.0, 0.21, 1.0),
    scale=(0.2, 0.015, 0.45),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.4, 0.3, 0.2),
)
add_part(
    name="spindle_left",
    primitive="cylinder",
    location=(-0.1, 0.21, 1.465),
    scale=(0.015, 0.015, 0.1),
    rotation_euler=(0.0, -1.5708, 0.0),
    color=(0.4, 0.3, 0.2),
)
add_part(
    name="spindle_right",
    primitive="cylinder",
    location=(0.1, 0.21, 1.465),
    scale=(0.015, 0.015, 0.1),
    rotation_euler=(0.0, 1.5708, 0.0),
    color=(0.4, 0.3, 0.2),
)

bpy.ops.object.light_add(type="SUN", location=(5, -5, 8))
bpy.context.active_object.data.energy = 3.0
