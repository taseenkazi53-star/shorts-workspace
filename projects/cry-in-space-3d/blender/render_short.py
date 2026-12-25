"""
CRY IN SPACE — Blender 5.3 EEVEE animated short (1080×1920 @ 30fps)
Coordinate system: Standard Blender Z-up (+Y forward/into scene, -Y toward camera, +Z up).
Run all frames:   blender --background --python render_short.py
Run test frames:  blender --background --python render_short.py -- --test-frames 1,120,270,380,480,620,760,900
"""

import bpy, bmesh, json, math, os, sys, random
from mathutils import Vector, Euler, Matrix

# ─── CONFIG ───────────────────────────────────────────────────────────────────
PROJ   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H   = 1080, 1920
FPS    = 30
OUT    = os.path.join(PROJ, 'renders', 'frames', '')

# Parse optional --test-frames arg after '--'
TEST_FRAMES = None
if '--' in sys.argv:
    args = sys.argv[sys.argv.index('--') + 1:]
    if '--test-frames' in args:
        idx = args.index('--test-frames')
        if idx + 1 < len(args):
            TEST_FRAMES = [int(x.strip()) for x in args[idx + 1].split(',') if x.strip()]

# ─── LOAD TIMING ─────────────────────────────────────────────────────────────
with open(os.path.join(PROJ, 'data', 'lines.json')) as f:
    ld = json.load(f)
LINES   = ld['lines']
DUR     = ld['duration']
TOTAL_F = int(math.ceil(DUR * FPS)) + 1

def L(i):   return LINES[i]['start']
def Le(i):  return LINES[i]['end']
def cut(i): return L(i) - 0.08 if i > 0 else 0.0
def sec2f(s): return max(1, min(TOTAL_F, int(round(s * FPS)) + 1))

# ─── UTILITY ──────────────────────────────────────────────────────────────────
def cleanup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for block in [bpy.data.meshes, bpy.data.materials, bpy.data.textures,
                  bpy.data.images, bpy.data.cameras, bpy.data.lights]:
        for item in block:
            block.remove(item)

def new_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col

def move_to_col(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj

def hex2rgb(h):
    h = h.lstrip('#')
    return tuple(pow(int(h[i:i+2], 16) / 255.0, 2.2) for i in (0, 2, 4))

def smooth_obj(obj):
    if obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True

# ─── MATERIALS ────────────────────────────────────────────────────────────────
def mat_pbr(name, color, roughness=0.5, metallic=0.0, emission=None, emission_strength=0.0,
            subsurface=0.0, coat=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*hex2rgb(color), 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if subsurface > 0:
        bsdf.inputs['Subsurface Weight'].default_value = subsurface
        bsdf.inputs['Subsurface Scale'].default_value = 0.02
    if coat > 0:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.1
    if emission:
        bsdf.inputs['Emission Color'].default_value = (*hex2rgb(emission), 1.0)
        bsdf.inputs['Emission Strength'].default_value = emission_strength
    if alpha < 1.0:
        m.surface_render_method = 'BLENDED'
        bsdf.inputs['Alpha'].default_value = alpha
    return m

def mat_glass(name, color='#B8EAFF', roughness=0.04, ior=1.33, alpha=0.38, transmission=0.85):
    m = bpy.data.materials.new(name)
    m.surface_render_method = 'BLENDED'
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*hex2rgb(color), 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['IOR'].default_value = ior
    bsdf.inputs['Alpha'].default_value = alpha
    bsdf.inputs['Transmission Weight'].default_value = transmission
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = 0.02
    return m

def mat_visor(name='Visor_Glass'):
    """Crystal-clear glossy glass for helmet visor so face inside is 100% visible."""
    m = bpy.data.materials.new(name)
    m.surface_render_method = 'BLENDED'
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*hex2rgb('#CFE8FF'), 1.0)
    bsdf.inputs['Roughness'].default_value = 0.03
    bsdf.inputs['Metallic'].default_value = 0.05
    bsdf.inputs['Specular IOR Level'].default_value = 0.9
    bsdf.inputs['Alpha'].default_value = 0.14
    bsdf.inputs['Transmission Weight'].default_value = 0.0
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = 0.02
    return m

# ─── EEVEE SETUP ─────────────────────────────────────────────────────────────
def setup_render():
    cleanup()
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = TOTAL_F
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = OUT

    # Color management: AgX for cinematic look
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'

    eevee = scene.eevee
    eevee.taa_render_samples = 16
    eevee.use_shadows = True
    eevee.use_raytracing = True

    # World: deep space black
    world = bpy.data.worlds.new('SpaceWorld')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.005, 0.008, 0.015, 1.0)
    bg.inputs['Strength'].default_value = 0.25

    return scene

# ─── BUILD ISS INTERIOR (Z-up, corridor along Y axis) ─────────────────────────
def build_iss(col):
    """Cylindrical ISS module running along Y axis, astronaut standing near origin."""
    # Main cylindrical hull along Y
    bpy.ops.mesh.primitive_cylinder_add(
        radius=1.85, depth=12.0, vertices=48,
        location=(0, 0, 0.2), rotation=(math.radians(90), 0, 0)
    )
    hull = move_to_col(bpy.context.active_object, col)
    hull.name = 'ISS_Hull'
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.flip_normals()
    bpy.ops.object.mode_set(mode='OBJECT')
    smooth_obj(hull)
    hull.data.materials.append(mat_pbr('ISS_Wall', '#C9CDD4', roughness=0.55, metallic=0.15))

    # Flat deck floor at z = -1.25
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -1.30))
    floor = move_to_col(bpy.context.active_object, col)
    floor.name = 'ISS_Floor'
    floor.scale = (2.2, 12.0, 0.1)
    floor.data.materials.append(mat_pbr('ISS_FloorMat', '#4B5563', roughness=0.45, metallic=0.35))

    # Structural ribs (torus rings along Y)
    rib_mat = mat_pbr('ISS_RibMat', '#8C95A2', roughness=0.4, metallic=0.5)
    for y in [-4.5, -3.0, -1.5, 0.0, 1.5, 3.0, 4.5]:
        bpy.ops.mesh.primitive_torus_add(
            major_radius=1.78, minor_radius=0.055,
            major_segments=40, minor_segments=12,
            location=(0, y, 0.2), rotation=(math.radians(90), 0, 0)
        )
        rib = move_to_col(bpy.context.active_object, col)
        rib.name = f'ISS_Rib_{y}'
        smooth_obj(rib)
        rib.data.materials.append(rib_mat)

    # Blue/gold handrails along Y on both walls
    rail_mat = mat_pbr('ISS_RailMat', '#3B82F6', roughness=0.3, metallic=0.7)
    for side in [-1, 1]:
        for z_h in [-0.3, 0.6]:
            bpy.ops.mesh.primitive_cylinder_add(
                radius=0.022, depth=10.0, vertices=12,
                location=(side * 1.38, 0, z_h), rotation=(math.radians(90), 0, 0)
            )
            rail = move_to_col(bpy.context.active_object, col)
            rail.name = f'ISS_Rail_{side}_{z_h}'
            smooth_obj(rail)
            rail.data.materials.append(rail_mat)

    # Equipment racks / panels along the back walls (behind astronaut at +Y)
    rack_mat1 = mat_pbr('ISS_Rack1', '#525B68', roughness=0.5, metallic=0.25)
    rack_mat2 = mat_pbr('ISS_Rack2', '#3B424D', roughness=0.5, metallic=0.35)
    accent_mat = mat_pbr('ISS_Accent', '#22D3EE', roughness=0.2, emission='#22D3EE', emission_strength=3.0)
    for i, y in enumerate([-2.5, -1.0, 0.5, 2.0, 3.5]):
        for side in [-1, 1]:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 1.48, y, 0.15))
            box = move_to_col(bpy.context.active_object, col)
            box.name = f'ISS_Rack_{i}_{side}'
            box.scale = (0.28, 1.1, 1.5)
            box.data.materials.append(rack_mat1 if i % 2 == 0 else rack_mat2)

            # Small status LED bar on rack
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 1.33, y, 0.65))
            led = move_to_col(bpy.context.active_object, col)
            led.name = f'ISS_StatusLED_{i}_{side}'
            led.scale = (0.02, 0.25, 0.03)
            led.data.materials.append(accent_mat)

    # Overhead LED light strips along Y
    led_mat = mat_pbr('ISS_CeilingLED', '#FFFFFF', roughness=0.1,
                      emission='#EBF5FF', emission_strength=10.0)
    for x_off in [-0.45, 0.45]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_off, 0, 1.82))
        strip = move_to_col(bpy.context.active_object, col)
        strip.name = f'ISS_LED_{x_off}'
        strip.scale = (0.14, 10.0, 0.04)
        strip.data.materials.append(led_mat)

    # End bulkhead hatch behind astronaut (at +Y = 4.5) so camera never sees empty void
    bpy.ops.mesh.primitive_cylinder_add(
        radius=1.85, depth=0.2, vertices=48,
        location=(0, 4.8, 0.2), rotation=(math.radians(90), 0, 0)
    )
    endcap = move_to_col(bpy.context.active_object, col)
    endcap.name = 'ISS_EndBulkhead'
    endcap.data.materials.append(mat_pbr('ISS_BulkheadMat', '#6B7280', roughness=0.5, metallic=0.3))

    # Circular hatch door on bulkhead
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.55, minor_radius=0.06,
        location=(0, 4.68, 0.15), rotation=(math.radians(90), 0, 0)
    )
    hatch = move_to_col(bpy.context.active_object, col)
    hatch.name = 'ISS_Hatch'
    smooth_obj(hatch)
    hatch.data.materials.append(mat_pbr('ISS_HatchMat', '#9CA3AF', roughness=0.35, metallic=0.6))

    # Interior lights (key + fill + rim)
    for y, e in [(-1.5, 70), (1.0, 60), (3.2, 50)]:
        bpy.ops.object.light_add(type='AREA', location=(0, y, 1.65))
        l = move_to_col(bpy.context.active_object, col)
        l.name = f'ISS_AreaLight_{y}'
        l.data.energy = e
        l.data.size = 1.6
        l.data.color = (0.95, 0.97, 1.0)

    # Warm face key light from front-left so skin & eyes look great
    bpy.ops.object.light_add(type='AREA', location=(-0.9, -1.4, 0.7))
    key = move_to_col(bpy.context.active_object, col)
    key.name = 'ISS_FaceKey'
    key.data.energy = 45
    key.data.size = 0.9
    key.data.color = (1.0, 0.94, 0.88)
    key.rotation_euler = (math.radians(75), 0, math.radians(-35))

    # Cool cyan rim light from behind-right
    bpy.ops.object.light_add(type='AREA', location=(0.9, 1.2, 0.9))
    rim = move_to_col(bpy.context.active_object, col)
    rim.name = 'ISS_RimLight'
    rim.data.energy = 55
    rim.data.size = 0.8
    rim.data.color = (0.65, 0.85, 1.0)
    rim.rotation_euler = (math.radians(110), 0, math.radians(145))

# ─── BUILD ASTRONAUT (Z-up, facing -Y toward camera) ─────────────────────────
def build_astronaut(col, name='Astro', suit=False):
    """
    Z-up astronaut centered at origin, facing -Y (toward camera).
    Head center is around z = +0.42, eyes face -Y.
    """
    root = bpy.data.objects.new(f'{name}_Root', None)
    root.empty_display_size = 0.1
    col.objects.link(root)

    skin_mat  = mat_pbr(f'{name}_Skin', '#E5A98A', roughness=0.48, subsurface=0.25)
    shirt_mat = mat_pbr(f'{name}_Shirt', '#2563EB' if not suit else '#F1F5F9', roughness=0.55)
    pants_mat = mat_pbr(f'{name}_Pants', '#1E293B' if not suit else '#E2E8F0', roughness=0.55)
    trim_mat  = mat_pbr(f'{name}_Trim', '#DC2626' if suit else '#1D4ED8', roughness=0.4, metallic=0.2)

    parts = {'root': root}

    # Torso
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.24, segments=32, ring_count=24, location=(0, 0, 0.02))
    torso = move_to_col(bpy.context.active_object, col)
    torso.name = f'{name}_Torso'
    torso.scale = (1.05, 0.72, 1.32) if not suit else (1.25, 0.95, 1.4)
    smooth_obj(torso)
    torso.data.materials.append(shirt_mat)
    torso.parent = root
    parts['torso'] = torso

    # Neck
    bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.14, vertices=24, location=(0, 0, 0.28))
    neck = move_to_col(bpy.context.active_object, col)
    neck.name = f'{name}_Neck'
    smooth_obj(neck)
    neck.data.materials.append(skin_mat)
    neck.parent = root

    # Head Pivot (so head can tilt/nod cleanly)
    head_piv = bpy.data.objects.new(f'{name}_HeadPiv', None)
    head_piv.location = (0, 0, 0.34)
    col.objects.link(head_piv)
    head_piv.parent = root
    parts['head_piv'] = head_piv

    # Cranium / Face
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.125, segments=40, ring_count=32, location=(0, 0, 0.11))
    head = move_to_col(bpy.context.active_object, col)
    head.name = f'{name}_Head'
    head.scale = (0.92, 0.98, 1.12)
    smooth_obj(head)
    head.data.materials.append(skin_mat)
    head.parent = head_piv
    parts['head'] = head

    # Ears
    for side in [-1, 1]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.026, segments=16, ring_count=12,
                                             location=(side * 0.114, 0.005, 0.105))
        ear = move_to_col(bpy.context.active_object, col)
        ear.name = f'{name}_Ear_{side}'
        ear.scale = (0.45, 0.75, 1.15)
        smooth_obj(ear)
        ear.data.materials.append(skin_mat)
        ear.parent = head_piv

    # Nose (facing -Y)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, segments=16, ring_count=12, location=(0, -0.122, 0.095))
    nose = move_to_col(bpy.context.active_object, col)
    nose.name = f'{name}_Nose'
    nose.scale = (0.7, 1.0, 0.9)
    smooth_obj(nose)
    nose.data.materials.append(skin_mat)
    nose.parent = head_piv

    # Mouth (subtle sculpted line)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.005, depth=0.045, vertices=12,
                                        location=(0, -0.115, 0.045), rotation=(0, math.radians(90), 0))
    mouth = move_to_col(bpy.context.active_object, col)
    mouth.name = f'{name}_Mouth'
    smooth_obj(mouth)
    mouth.data.materials.append(mat_pbr(f'{name}_MouthMat', '#8B4A4A', roughness=0.6))
    mouth.parent = head_piv

    # Eyes (facing -Y, positioned on front surface of head)
    eye_white = mat_pbr(f'{name}_EyeWhite', '#F8FAFC', roughness=0.06, coat=1.0)
    iris_mat  = mat_pbr(f'{name}_Iris', '#3B6E8C', roughness=0.25, coat=0.5)
    pupil_mat = mat_pbr(f'{name}_Pupil', '#050507', roughness=0.1)
    brow_mat  = mat_pbr(f'{name}_BrowMat', '#3B2618', roughness=0.7)

    for side in [-1, 1]:
        ex, ey, ez = side * 0.042, -0.104, 0.122
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.021, segments=24, ring_count=16, location=(ex, ey, ez))
        eye = move_to_col(bpy.context.active_object, col)
        eye.name = f'{name}_Eye_{side}'
        smooth_obj(eye)
        eye.data.materials.append(eye_white)
        eye.parent = head_piv

        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0115, segments=20, ring_count=12,
                                             location=(ex, ey - 0.014, ez))
        iris = move_to_col(bpy.context.active_object, col)
        iris.name = f'{name}_Iris_{side}'
        iris.scale = (1.0, 0.55, 1.0)
        smooth_obj(iris)
        iris.data.materials.append(iris_mat)
        iris.parent = head_piv

        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, segments=16, ring_count=10,
                                             location=(ex, ey - 0.019, ez))
        pupil = move_to_col(bpy.context.active_object, col)
        pupil.name = f'{name}_Pupil_{side}'
        pupil.scale = (1.0, 0.4, 1.0)
        smooth_obj(pupil)
        pupil.data.materials.append(pupil_mat)
        pupil.parent = head_piv

        # Eyebrow (gentle natural arch)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=0.038, vertices=10,
                                            location=(ex, ey - 0.006, ez + 0.033),
                                            rotation=(0, math.radians(90 + side * 4), 0))
        brow = move_to_col(bpy.context.active_object, col)
        brow.name = f'{name}_Brow_{side}'
        smooth_obj(brow)
        brow.data.materials.append(brow_mat)
        brow.parent = head_piv

    # Hair cap (positioned BACK and UP (+Y, +Z) so it NEVER covers the face at -Y!)
    hair_mat = mat_pbr(f'{name}_HairMat', '#3A2618', roughness=0.72)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.128, segments=32, ring_count=24, location=(0, 0.022, 0.142))
    hair = move_to_col(bpy.context.active_object, col)
    hair.name = f'{name}_Hair'
    hair.scale = (0.94, 0.96, 1.04)
    smooth_obj(hair)
    hair.data.materials.append(hair_mat)
    hair.parent = head_piv

    # Front quiff
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, segments=20, ring_count=16, location=(0.015, -0.04, 0.235))
    quiff = move_to_col(bpy.context.active_object, col)
    quiff.name = f'{name}_Quiff'
    quiff.scale = (1.2, 1.0, 0.55)
    smooth_obj(quiff)
    quiff.data.materials.append(hair_mat)
    quiff.parent = head_piv

    # EVA Backpack (PLSS) + Chest Control Unit (DCM) if suit=True
    if suit:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.28, 0.06))
        plss = move_to_col(bpy.context.active_object, col)
        plss.name = f'{name}_PLSS'
        plss.scale = (0.42, 0.24, 0.55)
        plss.data.materials.append(shirt_mat)
        plss.parent = root

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.23, 0.08))
        dcm = move_to_col(bpy.context.active_object, col)
        dcm.name = f'{name}_DCM'
        dcm.scale = (0.22, 0.08, 0.18)
        dcm.data.materials.append(mat_pbr(f'{name}_DCMMat', '#94A3B8', roughness=0.35, metallic=0.6))
        dcm.parent = root

        # Red NASA-style shoulder stripes
        for side in [-1, 1]:
            bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.012,
                                             location=(side * 0.26, 0, 0.18),
                                             rotation=(0, math.radians(90), 0))
            st = move_to_col(bpy.context.active_object, col)
            st.name = f'{name}_Stripe_{side}'
            smooth_obj(st)
            st.data.materials.append(trim_mat)
            st.parent = root

    # Arms (pivoted at shoulder so we can animate wiping!)
    for side in [-1, 1]:
        tag = 'L' if side < 0 else 'R'
        sh_piv = bpy.data.objects.new(f'{name}_ShPiv_{tag}', None)
        sh_piv.location = (side * (0.29 if not suit else 0.34), 0, 0.20)
        col.objects.link(sh_piv)
        sh_piv.parent = root
        parts[f'sh_{tag}'] = sh_piv

        bpy.ops.mesh.primitive_cylinder_add(radius=0.052 if not suit else 0.075, depth=0.28, vertices=20,
                                            location=(0, 0, -0.14))
        uarm = move_to_col(bpy.context.active_object, col)
        uarm.name = f'{name}_UArm_{tag}'
        smooth_obj(uarm)
        uarm.data.materials.append(shirt_mat)
        uarm.parent = sh_piv

        el_piv = bpy.data.objects.new(f'{name}_ElPiv_{tag}', None)
        el_piv.location = (0, 0, -0.28)
        col.objects.link(el_piv)
        el_piv.parent = sh_piv
        parts[f'el_{tag}'] = el_piv

        bpy.ops.mesh.primitive_cylinder_add(radius=0.042 if not suit else 0.068, depth=0.26, vertices=20,
                                            location=(0, 0, -0.13))
        farm = move_to_col(bpy.context.active_object, col)
        farm.name = f'{name}_FArm_{tag}'
        smooth_obj(farm)
        farm.data.materials.append(skin_mat if not suit else shirt_mat)
        farm.parent = el_piv

        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.042 if not suit else 0.065, segments=16, ring_count=12,
                                             location=(0, 0, -0.28))
        hand = move_to_col(bpy.context.active_object, col)
        hand.name = f'{name}_Hand_{tag}'
        hand.scale = (0.7, 1.0, 1.25)
        smooth_obj(hand)
        hand.data.materials.append(skin_mat if not suit else mat_pbr(f'{name}_Glove_{tag}', '#CBD5E1', roughness=0.45))
        hand.parent = el_piv

    # Legs
    for side in [-1, 1]:
        lx = side * (0.105 if not suit else 0.13)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.068 if not suit else 0.095, depth=0.42, vertices=20,
                                            location=(lx, 0, -0.44))
        thigh = move_to_col(bpy.context.active_object, col)
        thigh.name = f'{name}_Thigh_{side}'
        smooth_obj(thigh)
        thigh.data.materials.append(pants_mat)
        thigh.parent = root

        bpy.ops.mesh.primitive_cylinder_add(radius=0.055 if not suit else 0.082, depth=0.40, vertices=20,
                                            location=(lx, 0.01, -0.84))
        shin = move_to_col(bpy.context.active_object, col)
        shin.name = f'{name}_Shin_{side}'
        smooth_obj(shin)
        shin.data.materials.append(pants_mat)
        shin.parent = root

        bpy.ops.mesh.primitive_cube_add(size=0.14, location=(lx, -0.04, -1.07))
        boot = move_to_col(bpy.context.active_object, col)
        boot.name = f'{name}_Boot_{side}'
        boot.scale = (0.75, 1.35, 0.55)
        boot.data.materials.append(mat_pbr(f'{name}_BootMat', '#F1F5F9' if not suit else '#64748B', roughness=0.4))
        boot.parent = root

    return root, parts

# ─── TEAR BLOB ────────────────────────────────────────────────────────────────
def build_tear_blob(col, parent, name='TearBlob'):
    """Wobbling liquid sphere over the astronaut's right eye (side +1, facing -Y)."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.032, segments=48, ring_count=32,
                                         location=(0.042, -0.128, 0.122))
    blob = move_to_col(bpy.context.active_object, col)
    blob.name = name
    smooth_obj(blob)
    blob.data.materials.append(mat_glass(f'{name}_Water', color='#93E5FF', roughness=0.02, ior=1.333, alpha=0.42))
    blob.parent = parent

    # Displacement modifier for organic surface-tension wobble
    mod = blob.modifiers.new('Wobble', 'DISPLACE')
    tex = bpy.data.textures.new(f'{name}_WobbleTex', 'CLOUDS')
    tex.noise_scale = 0.25
    mod.texture = tex
    mod.strength = 0.008
    mod.mid_level = 0.5
    return blob, mod

# ─── HELMET & FOAM BLOCK ─────────────────────────────────────────────────────
def build_helmet(col, parent):
    """EVA helmet shell (strictly behind head), neck ring, and clear glass visor."""
    # Glass visor sphere around head_piv (z = 0.45)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.225, segments=48, ring_count=32, location=(0, -0.02, 0.45))
    visor = move_to_col(bpy.context.active_object, col)
    visor.name = 'Helmet_Visor'
    visor.scale = (1.0, 1.05, 1.08)
    smooth_obj(visor)
    visor.data.materials.append(mat_visor('Visor_Glass'))
    visor.parent = parent

    # Neck disconnect ring
    bpy.ops.mesh.primitive_torus_add(major_radius=0.195, minor_radius=0.032,
                                     major_segments=40, minor_segments=16, location=(0, 0, 0.27))
    ring = move_to_col(bpy.context.active_object, col)
    ring.name = 'Helmet_Ring'
    smooth_obj(ring)
    ring.data.materials.append(mat_pbr('Helmet_RingMat', '#CBD5E1', roughness=0.35, metallic=0.75))
    ring.parent = parent

    # White helmet back shell (strictly behind ears at +Y so face is 100% clear)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.23, segments=32, ring_count=24, location=(0, 0.14, 0.45))
    shell = move_to_col(bpy.context.active_object, col)
    shell.name = 'Helmet_BackShell'
    shell.scale = (0.98, 0.55, 1.06)
    smooth_obj(shell)
    shell.data.materials.append(mat_pbr('Helmet_ShellMat', '#F1F5F9', roughness=0.35))
    shell.parent = parent

    return [visor, ring, shell]

def build_foam_block(col, parent):
    """Valsalva foam block inside the lower front of the helmet."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.145, 0.34))
    foam = move_to_col(bpy.context.active_object, col)
    foam.name = 'Valsalva_FoamBlock'
    foam.scale = (0.085, 0.042, 0.042)
    foam.data.materials.append(mat_pbr('FoamMat', '#E5D3A3', roughness=0.92))
    foam.parent = parent
    return foam

# ─── SPACE ENVIRONMENT (Starfield + Earth + Sun + Red Alarm Light) ───────────
def build_space_env(col):
    # Starfield: 220 small emissive icospheres scattered on a distant sphere
    star_mat = mat_pbr('StarMat', '#FFFFFF', roughness=0.0, emission='#FFFDF0', emission_strength=18.0)
    random.seed(42)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.14, subdivisions=1)
    base_star = move_to_col(bpy.context.active_object, col)
    base_star.name = 'Star_0'
    base_star.data.materials.append(star_mat)
    mesh_data = base_star.data

    for i in range(220):
        r = 40.0 + random.random() * 35.0
        theta = random.random() * math.pi * 2
        phi = random.random() * math.pi
        x = r * math.sin(phi) * math.cos(theta)
        y = r * math.sin(phi) * math.sin(theta)
        z = r * math.cos(phi)
        if i == 0:
            base_star.location = (x, y, z)
        else:
            obj = bpy.data.objects.new(f'Star_{i}', mesh_data)
            obj.location = (x, y, z)
            s = 0.5 + random.random() * 1.1
            obj.scale = (s, s, s)
            col.objects.link(obj)

    # Earth below/behind in +Y, -Z
    bpy.ops.mesh.primitive_uv_sphere_add(radius=18.0, segments=64, ring_count=48, location=(4, 24, -18))
    earth = move_to_col(bpy.context.active_object, col)
    earth.name = 'Earth'
    smooth_obj(earth)
    earth.data.materials.append(mat_pbr('EarthMat', '#1D4ED8', roughness=0.7, emission='#1E40AF', emission_strength=0.6))

    bpy.ops.mesh.primitive_uv_sphere_add(radius=18.35, segments=48, ring_count=32, location=(4, 24, -18))
    atmo = move_to_col(bpy.context.active_object, col)
    atmo.name = 'Earth_Atmosphere'
    smooth_obj(atmo)
    atmo.data.materials.append(mat_pbr('AtmoMat', '#60A5FA', roughness=0.0, emission='#38BDF8', emission_strength=2.2, alpha=0.18))

    # Crisp Sun light from front-left-top
    bpy.ops.object.light_add(type='SUN', location=(-4, -6, 6))
    sun = move_to_col(bpy.context.active_object, col)
    sun.name = 'Space_Sun'
    sun.data.energy = 3.8
    sun.data.color = (1.0, 0.98, 0.95)
    sun.data.angle = math.radians(1.0)
    sun.rotation_euler = (math.radians(55), math.radians(-20), math.radians(-30))

    # Blue Earth bounce light from below
    bpy.ops.object.light_add(type='AREA', location=(0, -1.5, -2.5))
    bounce = move_to_col(bpy.context.active_object, col)
    bounce.name = 'Earth_Bounce'
    bounce.data.energy = 45
    bounce.data.size = 4.0
    bounce.data.color = (0.35, 0.65, 1.0)
    bounce.rotation_euler = (math.radians(160), 0, 0)

    # Red alarm point light inside helmet for S07
    bpy.ops.object.light_add(type='POINT', location=(0, -0.18, 0.45))
    alarm = move_to_col(bpy.context.active_object, col)
    alarm.name = 'Helmet_AlarmLight'
    alarm.data.energy = 0.0
    alarm.data.color = (1.0, 0.12, 0.12)
    alarm.data.shadow_soft_size = 0.05
    return alarm

# ─── CAMERA + KEYFRAME HELPERS ────────────────────────────────────────────────
def make_camera():
    cam_data = bpy.data.cameras.new('MainCam')
    cam_data.lens = 50
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 4.0
    cam_data.clip_start = 0.02
    cam_data.clip_end = 200
    cam = bpy.data.objects.new('MainCam', cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam

def kf_loc(obj, frame, loc):
    obj.location = Vector(loc)
    obj.keyframe_insert('location', frame=frame)

def kf_rot(obj, frame, rot_deg):
    obj.rotation_euler = Euler(tuple(math.radians(r) for r in rot_deg))
    obj.keyframe_insert('rotation_euler', frame=frame)

def kf_scale(obj, frame, sc):
    obj.scale = (sc, sc, sc) if isinstance(sc, (int, float)) else Vector(sc)
    obj.keyframe_insert('scale', frame=frame)

def kf_vis(obj, frame, hide):
    obj.hide_render = hide
    obj.hide_viewport = hide
    obj.keyframe_insert('hide_render', frame=frame)
    obj.keyframe_insert('hide_viewport', frame=frame)

def kf_shot_cam(cam, target_loc, start_f, end_f, start_loc, end_loc, lens=50, fstop=4.0):
    """Animate camera smoothly from start_loc to end_loc looking at target_loc (Z-up)."""
    steps = max(1, end_f - start_f)
    tgt = Vector(target_loc)
    for i in range(steps + 1):
        f = start_f + i
        t = i / steps
        t = t * t * (3.0 - 2.0 * t)
        pos = Vector([start_loc[j] + (end_loc[j] - start_loc[j]) * t for j in range(3)])
        cam.location = pos
        cam.keyframe_insert('location', frame=f)
        direction = tgt - pos
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.lens = lens
        cam.data.keyframe_insert('lens', frame=f)
        cam.data.dof.focus_distance = direction.length
        cam.data.dof.keyframe_insert('focus_distance', frame=f)
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.keyframe_insert('aperture_fstop', frame=f)

# ─── SHOT ANIMATION ──────────────────────────────────────────────────────────
def animate_shots(cam, astro_iss, iss_parts, astro_eva, eva_parts,
                  tear_iss, wobble_iss, tear_eva, wobble_eva,
                  helmet_objs, foam, alarm_light):

    eva_f = sec2f(cut(4))

    # Helper to toggle object lists cleanly
    def set_group_vis(objs, start_f, end_f):
        for o in objs:
            if start_f > 1:
                kf_vis(o, 1, True)
                kf_vis(o, start_f - 1, True)
            kf_vis(o, start_f, False)
            if end_f < TOTAL_F:
                kf_vis(o, end_f, True)

    # Collect all ISS astronaut descendants vs EVA astronaut descendants
    def get_tree(root):
        res = [root]
        for c in root.children:
            res.extend(get_tree(c))
        return res

    iss_objs = get_tree(astro_iss)
    eva_objs = get_tree(astro_eva)

    # ISS astro visible frames 1 .. eva_f-1; EVA astro visible eva_f .. TOTAL_F
    for o in iss_objs:
        if o in (tear_iss,):
            continue
        kf_vis(o, 1, False)
        kf_vis(o, eva_f - 1, False)
        kf_vis(o, eva_f, True)

    for o in eva_objs:
        if o in (tear_eva, foam):
            continue
        kf_vis(o, 1, True)
        kf_vis(o, eva_f - 1, True)
        kf_vis(o, eva_f, False)

    # Tear ISS: appears at line 1, grows through line 2, wiped away in line 3
    t1_s = sec2f(L(1))
    t2_e = sec2f(Le(2))
    t3_mid = sec2f((L(3) + Le(3)) * 0.5)
    t3_e = sec2f(Le(3))
    kf_vis(tear_iss, 1, True)
    kf_vis(tear_iss, t1_s - 1, True)
    kf_vis(tear_iss, t1_s, False)
    kf_vis(tear_iss, eva_f, True)

    kf_scale(tear_iss, t1_s, 0.2)
    kf_scale(tear_iss, sec2f(Le(1)), 0.9)
    kf_scale(tear_iss, t2_e, 1.95)
    kf_scale(tear_iss, t3_mid, 1.95)
    kf_scale(tear_iss, t3_e, 0.01)

    # Right arm wipe animation on ISS astronaut during S04 (line 3)
    shR = iss_parts['sh_R']
    elR = iss_parts['el_R']
    s04_s, s04_e = sec2f(cut(3)), sec2f(cut(4))
    kf_rot(shR, 1, (0, 0, 0))
    kf_rot(elR, 1, (0, 0, 0))
    kf_rot(shR, s04_s, (0, 0, 0))
    kf_rot(elR, s04_s, (0, 0, 0))
    kf_rot(shR, t3_mid, (-88, 0, -22))
    kf_rot(elR, t3_mid, (-110, 0, 0))
    kf_rot(shR, s04_e - 1, (-15, 0, 0))
    kf_rot(elR, s04_e - 1, (-20, 0, 0))

    # EVA Tear: appears at line 5, grows during line 6, wiped on foam in line 7
    s06_s = sec2f(cut(5))
    s07_s = sec2f(cut(6))
    s08_s = sec2f(cut(7))
    kf_vis(tear_eva, 1, True)
    kf_vis(tear_eva, s06_s - 1, True)
    kf_vis(tear_eva, s06_s, False)
    kf_scale(tear_eva, s06_s, 0.25)
    kf_scale(tear_eva, s07_s, 1.1)
    kf_scale(tear_eva, s08_s, 2.0)
    kf_scale(tear_eva, sec2f(Le(7)), 0.15)

    # Foam block visible for S08
    kf_vis(foam, 1, True)
    kf_vis(foam, s08_s - 1, True)
    kf_vis(foam, s08_s, False)

    # Head nod/rub on foam block in S08 (+X rotation tilts chin DOWN toward foam block)
    hp = eva_parts['head_piv']
    kf_rot(hp, 1, (0, 0, 0))
    kf_rot(hp, s08_s, (0, 0, 0))
    kf_rot(hp, s08_s + 18, (22, 0, -10))
    kf_rot(hp, s08_s + 40, (24, 0, 12))
    kf_rot(hp, s08_s + 65, (22, 0, -10))
    kf_rot(hp, TOTAL_F, (15, 0, 0))

    # Wobble texture animation
    for f in range(1, TOTAL_F + 1, 2):
        wobble_iss.strength = 0.006 + 0.004 * math.sin(f * 0.35)
        wobble_iss.keyframe_insert('strength', frame=f)
        wobble_eva.strength = 0.006 + 0.004 * math.cos(f * 0.35)
        wobble_eva.keyframe_insert('strength', frame=f)

    # Red alarm pulse in S07
    alarm_light.data.energy = 0.0
    alarm_light.data.keyframe_insert('energy', frame=1)
    alarm_light.data.keyframe_insert('energy', frame=s07_s - 1)
    for f in range(s07_s, s08_s):
        alarm_light.data.energy = 3.5 * (0.5 + 0.5 * math.sin((f - s07_s) * 0.45))
        alarm_light.data.keyframe_insert('energy', frame=f)
    alarm_light.data.energy = 0.0
    alarm_light.data.keyframe_insert('energy', frame=s08_s)

    # ─── CAMERA SHOTS (8 shots, Z-up, camera in -Y looking toward +Y) ───
    # S01: "If you cry in space, your tears don't fall."
    kf_shot_cam(cam, (0, -0.05, 0.45), sec2f(cut(0)), sec2f(cut(1)) - 1,
                (0.28, -1.15, 0.50), (0.10, -0.68, 0.47), lens=50, fstop=2.8)

    # S02: "Without gravity, surface tension holds the liquid right on your eyeball,"
    kf_shot_cam(cam, (0.042, -0.12, 0.46), sec2f(cut(1)), sec2f(cut(2)) - 1,
                (0.18, -0.52, 0.49), (0.09, -0.36, 0.47), lens=75, fstop=2.8)

    # S03: "and it builds into a wobbling blob that keeps growing."
    kf_shot_cam(cam, (0.03, -0.10, 0.46), sec2f(cut(2)), sec2f(cut(3)) - 1,
                (-0.14, -0.44, 0.48), (0.12, -0.55, 0.45), lens=60, fstop=2.8)

    # S04: "Inside the station, you just wipe it off."
    kf_shot_cam(cam, (0, -0.05, 0.30), sec2f(cut(3)), sec2f(cut(4)) - 1,
                (-0.35, -1.25, 0.38), (-0.18, -1.05, 0.34), lens=42, fstop=4.0)

    # S05: "But on a spacewalk, your hands are locked inside a pressurized suit."
    kf_shot_cam(cam, (0, 0.0, 0.12), sec2f(cut(4)), sec2f(cut(5)) - 1,
                (1.45, -2.35, 0.55), (0.85, -1.75, 0.35), lens=35, fstop=5.6)

    # S06: "In twenty eleven, astronaut Andrew Feustel got an irritant in his eye mid spacewalk."
    kf_shot_cam(cam, (0.02, -0.06, 0.45), sec2f(cut(5)), sec2f(cut(6)) - 1,
                (-0.30, -1.05, 0.52), (-0.12, -0.75, 0.48), lens=55, fstop=3.5)

    # S07: "The tears pooled, blurred his vision,"
    kf_shot_cam(cam, (0.03, -0.08, 0.46), sec2f(cut(6)), sec2f(cut(7)) - 1,
                (0.22, -0.72, 0.48), (-0.08, -0.58, 0.47), lens=60, fstop=2.8)

    # S08: "and he had to rub his face against a foam block inside his helmet just to see again."
    kf_shot_cam(cam, (0, -0.08, 0.40), sec2f(cut(7)), TOTAL_F,
                (0.32, -0.82, 0.42), (0.18, -0.64, 0.38), lens=55, fstop=3.5)

# ─── ENVIRONMENT TOGGLE ──────────────────────────────────────────────────────
def animate_environment_visibility(iss_col, space_col, eva_f):
    for obj in iss_col.objects:
        kf_vis(obj, 1, False)
        kf_vis(obj, eva_f - 1, False)
        kf_vis(obj, eva_f, True)
    for obj in space_col.objects:
        kf_vis(obj, 1, True)
        kf_vis(obj, eva_f - 1, True)
        kf_vis(obj, eva_f, False)

# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    print(f'\n=== CRY IN SPACE — Blender 5.3 EEVEE Render ===')
    print(f'Duration: {DUR:.2f}s | Frames: {TOTAL_F} | {W}x{H} @ {FPS}fps')
    if TEST_FRAMES:
        print(f'TEST MODE: Rendering only frames {TEST_FRAMES}')

    scene = setup_render()
    iss_col   = new_collection('ISS_Interior')
    space_col = new_collection('Space_Exterior')
    char_col  = new_collection('Characters')

    build_iss(iss_col)
    alarm_light = build_space_env(space_col)

    astro_iss, iss_parts = build_astronaut(char_col, 'AstroISS', suit=False)
    astro_eva, eva_parts = build_astronaut(char_col, 'AstroEVA', suit=True)

    tear_iss, wobble_iss = build_tear_blob(char_col, iss_parts['head_piv'], 'TearBlob_ISS')
    tear_eva, wobble_eva = build_tear_blob(char_col, eva_parts['head_piv'], 'TearBlob_EVA')

    helmet_objs = build_helmet(char_col, astro_eva)
    foam = build_foam_block(char_col, astro_eva)

    cam = make_camera()
    animate_shots(cam, astro_iss, iss_parts, astro_eva, eva_parts,
                  tear_iss, wobble_iss, tear_eva, wobble_eva,
                  helmet_objs, foam, alarm_light)

    eva_f = sec2f(cut(4))
    animate_environment_visibility(iss_col, space_col, eva_f)

    if TEST_FRAMES:
        for f in TEST_FRAMES:
            scene.frame_set(f)
            scene.render.filepath = os.path.join(OUT, f'test_{f:04d}.png')
            bpy.ops.render.render(write_still=True)
            print(f'Rendered test frame {f}')
    else:
        scene.render.filepath = OUT
        bpy.ops.render.render(animation=True)
        print('Full render complete!')

if __name__ == '__main__':
    main()
