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
    name="body_base",
    primitive="sphere",
    location=(0.0, 0.0, 0.15),
    scale=(0.15, 0.15, 0.15),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.3, 0.2, 0.1),
)
add_part(
    name="body_middle",
    primitive="sphere",
    location=(0.0, 0.0, 0.35),
    scale=(0.1, 0.1, 0.1),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.3, 0.2, 0.1),
)
add_part(
    name="body_head",
    primitive="sphere",
    location=(0.0, 0.0, 0.475),
    scale=(0.05, 0.05, 0.05),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.3, 0.2, 0.1),
)
add_part(
    name="nose",
    primitive="cone",
    location=(0.0, -0.0625, 0.475),
    scale=(0.01, 0.01, 0.025),
    rotation_euler=(1.5708, 0.0, 0.0),
    color=(0.8, 0.6, 0.4),
)
add_part(
    name="eye_left",
    primitive="sphere",
    location=(-0.0472, 0.0, 0.4975),
    scale=(0.005, 0.005, 0.005),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.1, 0.1, 0.1),
)
add_part(
    name="eye_right",
    primitive="sphere",
    location=(0.0472, 0.0, 0.4975),
    scale=(0.005, 0.005, 0.005),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(0.1, 0.1, 0.1),
)
add_part(
    name="hat",
    primitive="cylinder",
    location=(0.0, 0.0, 0.5375),
    scale=(0.025, 0.025, 0.01),
    rotation_euler=(1.5708, 0.0, 0.0),
    color=(0.8, 0.8, 0.8),
)
add_part(
    name="pompom",
    primitive="sphere",
    location=(0.0, 0.0, 0.5725),
    scale=(0.01, 0.01, 0.01),
    rotation_euler=(0.0, 0.0, 0.0),
    color=(1, 1, 1),
)

bpy.ops.object.light_add(type="SUN", location=(5, -5, 8))
bpy.context.active_object.data.energy = 3.0
