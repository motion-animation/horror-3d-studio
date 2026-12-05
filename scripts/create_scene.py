import bpy, os, sys, math, importlib
from mathutils import Vector

OUT=os.path.abspath("output")
os.makedirs(OUT,exist_ok=True)
mpfb_source=os.environ.get("MPFB_SOURCE","/tmp/mpfb2/src")
if not os.path.isdir(os.path.join(mpfb_source,"mpfb")):
    raise RuntimeError("MPFB source package missing: "+mpfb_source)

# Clean scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene

# Enable Blender's bundled Rigify before MPFB registration.
try:
    bpy.ops.preferences.addon_enable(module="rigify")
except Exception as exc:
    print("Rigify enable note:",exc)

bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
import bl_ext.user_default.mpfb as mpfb

def dynamic_import(package,key):
    for module_name in list(sys.modules):
        if module_name.endswith(package):
            module=importlib.import_module(module_name)
            if hasattr(module,key):
                return getattr(module,key)
    raise RuntimeError("MPFB service not found: "+package+"."+key)

HumanService=dynamic_import("mpfb.services.humanservice","HumanService")
TargetService=dynamic_import("mpfb.services.targetservice","TargetService")
RigService=dynamic_import("mpfb.services.rigservice","RigService")
SystemService=dynamic_import("mpfb.services.systemservice","SystemService")

if not SystemService.check_for_rigify():
    raise RuntimeError("Rigify is unavailable in this Blender build")

# Actual MPFB basemesh with adult male phenotype.
macro=TargetService.get_default_macro_info_dict()
macro["race"]["african"]=0.0
macro["race"]["asian"]=0.78
macro["race"]["caucasian"]=0.22
macro["gender"]=0.96
macro["age"]=0.48
macro["muscle"]=0.58
macro["weight"]=0.46
macro["height"]=0.52
macro["proportions"]=0.52

human=HumanService.create_human(
    mask_helpers=True,
    detailed_helpers=True,
    extra_vertex_groups=True,
    feet_on_ground=True,
    scale=0.1,
    macro_detail_dict=macro
)
human.name="Vikram_Rathore_Body"
print("MPFB HUMAN CREATED:",human.name,"vertices:",len(human.data.vertices))

# Add MPFB's fitted Rigify metarig, import MPFB weights, then generate control rig.
metarig=HumanService.add_builtin_rig(human,"rigify.human",import_weights=True)
if metarig is None:
    raise RuntimeError("MPFB could not fit the Rigify metarig")
rig=RigService.generate_rigify_rig(metarig,meta_rig_action="delete")
if rig is None:
    raise RuntimeError("Rigify failed to generate the final control rig")
rig.name="Vikram_Rigify_Control_Rig"
print("RIG GENERATED:",rig.name,"bones:",len(rig.data.bones))

# Keep a clear, editable neutral pose.
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
for pb in rig.pose.bones:
    pb.rotation_mode="XYZ"

# Studio ground and dark cinematic world.
def make_mat(name,color,rough=0.75,metal=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value=(*color,1)
        bs.inputs["Roughness"].default_value=rough
        bs.inputs["Metallic"].default_value=metal
    return m

# Preserve MPFB's body material; add dark studio floor only.
floor_mat=make_mat("Studio | wet charcoal",(0.018,0.022,0.03),0.32)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-0.025))
floor=bpy.context.object; floor.name="Studio_Ground"; floor.data.materials.append(floor_mat)

world=bpy.data.worlds.new("Horror Character Studio") if not bpy.data.worlds else bpy.data.worlds[0]
world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.004,0.006,0.012,1)
world.node_tree.nodes["Background"].inputs[1].default_value=0.22
scene.world=world

def area(name,loc,power,color,size,target):
    bpy.ops.object.light_add(type="AREA",location=loc)
    obj=bpy.context.object; obj.name=name; obj.data.energy=power
    obj.data.color=color; obj.data.shape="DISK"; obj.data.size=size
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
area("Key_Warm",(3,-4,5),850,(1.0,0.72,0.55),4,(0,0,1))
area("Rim_Cold",(-3,2,3.5),1200,(0.22,0.38,1.0),3,(0,0,1))
area("Fill_Soft",(-2,-4,2.4),320,(0.65,0.76,1.0),3,(0,0,1))

# Orthographic turntable cameras. Character faces local -Y.
def camera(name,loc,target):
    bpy.ops.object.camera_add(location=loc)
    cam=bpy.context.object; cam.name=name
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"; cam.data.ortho_scale=2.15
    cam.data.lens=55
    return cam

cams={
 "front":camera("Camera_Front",(0,-6,1.0),(0,0,0.98)),
 "side":camera("Camera_Side",(6,0,1.0),(0,0,0.98)),
 "back":camera("Camera_Back",(0,6,1.0),(0,0,0.98))
}
scene.render.engine="BLENDER_EEVEE_NEXT"
scene.render.resolution_x=1200
scene.render.resolution_y=1600
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.film_transparent=False
scene.eevee.taa_render_samples=64 if hasattr(scene, "eevee") else 64
scene.view_settings.view_transform="AgX"
scene.render.image_settings.color_mode="RGBA"

# Save native scene before rendering.
scene.camera=cams["front"]
scene.render.filepath=os.path.join(OUT,"character_front.png")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"character_mpFB_rigify.blend"))

for view,cam in cams.items():
    scene.camera=cam
    scene.render.filepath=os.path.join(OUT,"character_"+view+".png")
    bpy.ops.render.render(write_still=True)

# FBX export: body + generated rig only (studio cameras/lights excluded).
bpy.ops.object.select_all(action="DESELECT")
human.select_set(True); rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.fbx(
    filepath=os.path.join(OUT,"character_rigged.fbx"),
    use_selection=True,
    object_types={"ARMATURE","MESH"},
    add_leaf_bones=False,
    bake_anim=False,
    apply_unit_scale=True
)
print("MPFB PRODUCTION CHARACTER COMPLETE")
