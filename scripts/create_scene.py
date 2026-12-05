
import bpy
import math
import os
from mathutils import Vector

# RESET
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100

# MATERIALS
def material(name, color, roughness=0.65):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.roughness = roughness
    return m

skin = material("Natural Skin", (0.48, 0.25, 0.16))
shirt = material("Dark Charcoal Clothing", (0.025, 0.035, 0.05))
pants = material("Dark Trousers", (0.035, 0.045, 0.06))
shoes = material("Black Shoes", (0.012, 0.015, 0.02))
ground_mat = material("Ground", (0.025, 0.03, 0.04))

# SMOOTH SPHERE
def sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=48, ring_count=32, location=loc
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    return obj

# CONNECTED CAPSULE
def bone(name, start, end, radius, mat):
    a = Vector(start)
    b = Vector(end)
    mid = (a + b) / 2
    length = (b - a).length

    obj = sphere(
        name, mid,
        (radius, radius, length / 2 + radius * 0.5),
        mat
    )
    obj.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler()
    return obj

# GROUND
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-0.08))
bpy.context.object.name = "Ground"
bpy.context.object.data.materials.append(ground_mat)

# LEGS
for side, x in [("Left",-0.16),("Right",0.16)]:
    bone(side+" Thigh",(x,0,1.45),(x,-0.015,0.83),0.145,pants)
    sphere(side+" Knee",(x,-0.015,0.82),(0.145,0.15,0.16),pants)
    bone(side+" Shin",(x,-0.015,0.78),(x,-0.015,0.22),0.095,pants)
    sphere(side+" Foot",(x,-0.12,0.13),(0.13,0.29,0.12),shoes)

# TORSO
sphere("Pelvis",(0,0,1.43),(0.29,0.19,0.25),pants)
sphere("Chest",(0,0,2.02),(0.43,0.22,0.57),shirt)
sphere("Shoulders",(0,0,2.43),(0.48,0.21,0.18),shirt)

# NECK AND HEAD
bone("Neck",(0,0,2.42),(0,0,2.77),0.105,skin)
sphere("Head",(0,-0.005,3.02),(0.235,0.22,0.31),skin)

# EARS
for x in [-0.235,0.235]:
    sphere("Ear",(x,-0.005,3.03),(0.055,0.065,0.09),skin)

# ARMS AND HANDS
for side, sign in [("Left",-1),("Right",1)]:
    shoulder=(sign*0.43,0,2.40)
    elbow=(sign*0.59,-0.015,1.95)
    wrist=(sign*0.62,-0.04,1.55)
    hand=(sign*0.62,-0.07,1.40)

    sphere(side+" Shoulder",shoulder,(0.17,0.18,0.18),shirt)
    bone(side+" Upper Arm",shoulder,elbow,0.12,shirt)
    sphere(side+" Elbow",elbow,(0.115,0.12,0.12),shirt)
    bone(side+" Forearm",elbow,wrist,0.085,shirt)
    sphere(side+" Wrist",wrist,(0.075,0.075,0.09),skin)
    sphere(side+" Palm",hand,(0.095,0.065,0.13),skin)

    # Five fingers
    for i in range(4):
        fx = sign*(0.56 + i*0.04)
        length = 0.14 - abs(i-1.5)*0.018
        bone(
            side+" Finger",
            (fx,-0.075,1.34),
            (fx,-0.08,1.34-length),
            0.018,skin
        )

    bone(
        side+" Thumb",
        (sign*0.55,-0.07,1.43),
        (sign*0.49,-0.10,1.34),
        0.025,skin
    )

# LIGHTING
world = bpy.data.worlds.new("Studio World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (
    0.035,0.045,0.07,1
)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.4

bpy.ops.object.light_add(type='AREA', location=(1,-5,6))
key = bpy.context.object
key.data.energy = 850
key.data.shape = 'DISK'
key.data.size = 5

bpy.ops.object.light_add(type='AREA', location=(-4,2,4))
fill = bpy.context.object
fill.data.energy = 1100
fill.data.color = (0.35,0.48,1)
fill.data.size = 4

# CAMERA
bpy.ops.object.camera_add(location=(5,-10,4))
camera = bpy.context.object
target = Vector((0,0,1.65))
camera.rotation_euler = (
    target-camera.location
).to_track_quat('-Z','Y').to_euler()
camera.data.lens = 55
scene.camera = camera

# RENDER
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.abspath("output/render.png")
scene.render.film_transparent = False

os.makedirs("output",exist_ok=True)
bpy.ops.render.render(write_still=True)

print("HUMANOID MODEL RENDER COMPLETED")
