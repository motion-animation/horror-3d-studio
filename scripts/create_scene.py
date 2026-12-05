import bpy
import math
import os
from mathutils import Vector

# Reset scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Render settings
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100

# World lighting
world = bpy.data.worlds.new("Night World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.008, 0.012, 0.025, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.4

# Ground
bpy.ops.mesh.primitive_plane_add(size=30)
ground = bpy.context.object
ground.name = "Environment Ground"
ground.location.z = -1

# Material
mat = bpy.data.materials.new("Dark Stone")
mat.diffuse_color = (0.035, 0.045, 0.06, 1)
ground.data.materials.append(mat)

# Human-like test character
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=32, ring_count=24,
    radius=0.55, location=(0, 0, 0)
)
body = bpy.context.object
body.name = "Character Body"
body.scale = (0.65, 0.4, 1.5)

# Head
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=32, ring_count=24,
    radius=0.42, location=(0, 0, 1.55)
)
head = bpy.context.object
head.name = "Character Head"

# Lighting
bpy.ops.object.light_add(type='AREA', location=(0, -4, 5))
light = bpy.context.object
light.data.energy = 1000
light.data.shape = 'DISK'
light.data.size = 5

# Camera
bpy.ops.object.camera_add(location=(5, -9, 4))
camera = bpy.context.object
camera.rotation_euler = (
    Vector((0, 0, 0.8)) - camera.location
).to_track_quat('-Z', 'Y').to_euler()

scene.camera = camera
camera.data.lens = 50

# Output
os.makedirs("output", exist_ok=True)
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.abspath("output/render.png")

# Render
bpy.ops.render.render(write_still=True)

print("3D RENDER COMPLETED")
