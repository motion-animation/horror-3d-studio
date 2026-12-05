import bpy, math, os
from mathutils import Vector

# Horror 3D Studio — production character blockout v1
# Procedural, rig-ready Indian male character in a dark raincoat.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.armatures, bpy.data.materials):
    pass

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.Scene.bl_rna.properties["render"].fixed_type.bl_rna.properties else "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.render.filepath = os.path.abspath("output/render.png")
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 64

def mat(name, color, rough=0.75, metallic=0.0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color,1); m.roughness=rough; m.metallic=metallic
    return m
skin=mat("Skin | warm medium brown",(0.34,0.16,0.105),0.78)
skin_hi=mat("Skin highlights",(0.43,0.23,0.16),0.8)
coat=mat("Raincoat | charcoal black",(0.018,0.024,0.032),0.48)
coat_edge=mat("Raincoat seams",(0.055,0.065,0.075),0.55)
shirt=mat("Inner shirt",(0.012,0.016,0.022),0.9)
pants=mat("Trousers",(0.025,0.03,0.038),0.82)
boot=mat("Boot leather",(0.012,0.014,0.018),0.42)
hair=mat("Hair",(0.012,0.009,0.008),0.88)
eye=mat("Eyes",(0.012,0.008,0.006),0.3)
white=mat("Eye catchlight",(0.55,0.48,0.38),0.35)
groundmat=mat("Wet asphalt",(0.012,0.016,0.022),0.32)
def assign(o,m): o.data.materials.append(m); return o
def uv(name, loc, scale, material, seg=40, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; bpy.ops.object.shade_smooth(); return assign(o,material)
def cube(name,loc,scale,material, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new("Soft tailored edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return assign(o,material)
def link(name,a,b,r,material,r2=None):
    a,b=Vector(a),Vector(b); d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r, radius2=(r if r2 is None else r2), depth=d.length, location=(a+b)/2)
    o=bpy.context.object; o.name=name; o.rotation_euler=d.to_track_quat("Z","Y").to_euler()
    bevel=o.modifiers.new("Rounded edges","BEVEL"); bevel.width=min(r*0.22,0.025); bevel.segments=2
    o.modifiers.new("Normals","WEIGHTED_NORMAL")
    return assign(o,material)
# Shoes, legs, torso
for s,x in (("L",-0.16),("R",0.16)):
    uv(s+" boot",(x,-0.10,0.13),(0.14,0.29,0.13),boot)
    link(s+" trouser leg",(x,0,0.25),(x,0,1.22),0.105,pants,0.15)
    uv(s+" knee",(x,-0.005,0.88),(0.115,0.12,0.14),pants)
uv("Pelvis",(0,0,1.28),(0.30,0.19,0.25),pants)
uv("Torso jacket",(0,0,1.88),(0.43,0.235,0.60),coat)
uv("Shoulder silhouette",(0,0,2.28),(0.52,0.23,0.20),coat)
uv("Inner shirt",(0,-0.205,1.93),(0.19,0.045,0.43),shirt)
# neck and head
link("Neck",(0,0,2.28),(0,0,2.57),0.105,skin)
uv("Head",(0,-0.015,2.82),(0.235,0.215,0.315),skin)
uv("Jaw",(0,-0.045,2.68),(0.19,0.19,0.16),skin)
# ears
for s,x in (("L",-0.235),("R",0.235)):
    uv(s+" ear",(x,-0.015,2.82),(0.055,0.065,0.09),skin)
# facial planes: eyes face toward -Y
for s,x in (("L",-0.087),("R",0.087)):
    uv(s+" eye socket",(x,-0.211,2.86),(0.064,0.028,0.043),hair)
    uv(s+" eye",(x,-0.235,2.86),(0.038,0.014,0.022),eye)
    uv(s+" catchlight",(x-0.009,-0.249,2.87),(0.008,0.006,0.008),white,20,12)
    link(s+" eyebrow",(x-0.052,-0.235,2.925),(x+0.048,-0.235,2.94),0.014,hair,0.01)
uv("Nose bridge",(0,-0.235,2.79),(0.035,0.045,0.09),skin_hi)
uv("Nose tip",(0,-0.27,2.75),(0.045,0.035,0.027),skin)
link("Upper lip",(-0.045,-0.228,2.70),(0.045,-0.228,2.70),0.012,hair,0.012)
uv("Stubble chin",(0,-0.19,2.635),(0.13,0.025,0.045),hair)
# swept messy hair cap and locks
uv("Hair cap",(0,0.005,3.035),(0.24,0.22,0.13),hair)
for i in range(7):
    x=-0.18+i*0.06
    uv("Messy hair lock",(x,-0.105,3.075+0.025*math.sin(i)),(0.055,0.13,0.07),hair,24,16)
# hood resting behind head, collar and lapels
uv("Hood outer",(0,0.105,2.76),(0.29,0.17,0.32),coat)
uv("Hood inner",(0,-0.005,2.88),(0.22,0.04,0.24),coat_edge)
link("Left raised collar",(-0.19,-0.16,2.34),(-0.10,-0.20,2.58),0.065,coat_edge,0.04)
link("Right raised collar",(0.19,-0.16,2.34),(0.10,-0.20,2.58),0.065,coat_edge,0.04)
link("Left lapel",(-0.20,-0.205,2.36),(-0.04,-0.245,1.95),0.035,coat_edge,0.018)
link("Right lapel",(0.20,-0.205,2.36),(0.04,-0.245,1.95),0.035,coat_edge,0.018)
# arms, sleeves, hands
for s,sgn in (("L",-1),("R",1)):
    sh=(sgn*0.43,0,2.27); el=(sgn*0.59,-0.015,1.82); wr=(sgn*0.62,-0.06,1.43)
    uv(s+" shoulder",sh,(0.17,0.19,0.18),coat)
    link(s+" upper sleeve",sh,el,0.145,coat,0.115)
    uv(s+" elbow",el,(0.12,0.13,0.13),coat)
    link(s+" fore sleeve",el,wr,0.105,coat,0.075)
    uv(s+" cuff",wr,(0.085,0.09,0.07),coat_edge)
    uv(s+" hand",(sgn*0.62,-0.075,1.31),(0.075,0.055,0.12),skin)
    for j in range(4):
        xx=sgn*(0.57+j*0.032)
        link(s+" finger "+str(j),(xx,-0.09,1.28),(xx,-0.10,1.19),0.014,skin,0.011)
    link(s+" thumb",(sgn*0.57,-0.09,1.34),(sgn*0.52,-0.12,1.27),0.021,skin,0.014)
# coat zipper and pockets
link("Front zipper",(0,-0.242,1.48),(0,-0.245,2.31),0.009,coat_edge,0.009)
for s,x in (("L",-0.23),("R",0.23)):
    cube(s+" coat pocket",(x,-0.238,1.69),(0.13,0.025,0.18),coat_edge,0.018)
# Ground
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-0.015)); assign(bpy.context.object,groundmat)
# Simple skeleton for downstream animation: named deform bones; mesh remains separately editable.
arm_data=bpy.data.armatures.new("Character_Rig")
arm=bpy.data.objects.new("Character_Rig",arm_data); scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bones=[("root",(0,0,0),(0,0,1.25),None),("spine",(0,0,1.25),(0,0,2.25),"root"),("neck",(0,0,2.25),(0,0,2.58),"spine"),("head",(0,0,2.58),(0,0,3.0),"neck")]
for side,sgn in (("L",-1),("R",1)):
    bones += [(side+"_upper_arm",(sgn*0.35,0,2.25),(sgn*0.59,0,1.82),"spine"),(side+"_forearm",(sgn*0.59,0,1.82),(sgn*0.62,0,1.43),side+"_upper_arm"),(side+"_thigh",(sgn*0.16,0,1.28),(sgn*0.16,0,0.78),"root"),(side+"_shin",(sgn*0.16,0,0.78),(sgn*0.16,0,0.2),side+"_thigh")]
made={}
for name,head,tail,parent in bones:
    b=arm_data.edit_bones.new(name); b.head=head; b.tail=tail; made[name]=b
for name,head,tail,parent in bones:
    if parent: made[name].parent=made[parent]
bpy.ops.object.mode_set(mode="OBJECT"); arm.show_in_front=True; arm.display_type="WIRE"
# Lighting and camera
world=bpy.data.worlds.new("Night studio"); world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.006,0.009,0.016,1)
world.node_tree.nodes["Background"].inputs[1].default_value=0.25; scene.world=world
def area(name,loc,power,color,size,target):
    bpy.ops.object.light_add(type="AREA",location=loc); l=bpy.context.object; l.name=name
    l.data.energy=power; l.data.color=color; l.data.shape="DISK"; l.data.size=size
    l.rotation_euler=(Vector(target)-l.location).to_track_quat("-Z","Y").to_euler()
area("Warm key",(2,-4,5),700,(1.0,0.72,0.52),4,(0,0,1.8))
area("Cold rim",(-3,1,3.8),1100,(0.22,0.38,1.0),3,(0,0,2))
area("Soft front",(-1,-4,2.6),250,(0.7,0.78,1.0),3,(0,0,2))
bpy.ops.object.camera_add(location=(4.4,-8.5,3.25))
cam=bpy.context.object; cam.rotation_euler=(Vector((0,0,1.62))-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.lens=58; scene.camera=cam
scene.view_settings.view_transform="AgX"
scene.camera.data.dof.use_dof=False
os.makedirs("output",exist_ok=True)
# Save editable scene and render
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("output/character_scene.blend"))
bpy.ops.render.render(write_still=True)
print("CHARACTER SCENE GENERATED")
