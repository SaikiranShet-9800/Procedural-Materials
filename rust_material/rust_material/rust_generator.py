import bpy
import os

# filenames expected in assets folder (edit if your names differ)
TEXTURES = {
    "Base Color": "Metal056C_4K-JPG_Color.jpg",
    "Normal": "Metal056C_4K-JPG_NormalDX.jpg",
    "Displacement": "Metal056C_4K-JPG_Displacement.jpg",
    "Metalness": "Metal056C_4K-JPG_Metalness.jpg",
}

def asset_path(filename):
    addon_dir = os.path.dirname(__file__)
    return os.path.join(addon_dir, "assets", filename)

def load_image_safe(filename):
    """Load an image if present. Returns image or None and prints helpful message."""
    path = asset_path(filename)
    if os.path.exists(path):
        try:
            # reuse loaded image if already in bpy.data.images
            for img in bpy.data.images:
                if os.path.abspath(bpy.path.abspath(img.filepath)) == os.path.abspath(path):
                    return img
            return bpy.data.images.load(path)
        except Exception as e:
            raise RuntimeError(f"Failed to load image '{path}': {e}")
    else:
        # do not raise here — return None so we can fall back
        print(f"[Rust Addon] Texture not found: {path}")
        return None

def ensure_non_color(image):
    """Set colorspace appropriately for normal and non-color maps."""
    if image is None:
        return
    try:
        # Normal maps and data maps should use Non-Color
        image.colorspace_settings.name = 'Non-Color'
    except Exception:
        # older Blender versions or other issues may throw — ignore
        pass

def create_rust_material(roughness=0.5, color_tint=(1.0,1.0,1.0), normal_strength=1.0, disp_height=0.05):
    mat_name = "RustMaterial"
    # create or reuse material
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    # clear nodes cleanly
    nodes.clear()

    # Output and Principled
    output = nodes.new("ShaderNodeOutputMaterial"); output.location = (600, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (300, 0)
    bsdf.inputs['Roughness'].default_value = roughness
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

    # Tint node (mix multiply)
    tint = nodes.new("ShaderNodeMixRGB"); tint.blend_type = 'MULTIPLY'
    tint.inputs['Fac'].default_value = 1.0
    tint.inputs['Color2'].default_value = (*color_tint, 1.0)
    tint.location = (0, 200)
    links.new(tint.outputs['Color'], bsdf.inputs['Base Color'])

    # load textures (safe)
    imgs = {}
    for key, fname in TEXTURES.items():
        imgs[key] = load_image_safe(fname)

    # Base Color
    if imgs["Base Color"]:
        tex_base = nodes.new("ShaderNodeTexImage"); tex_base.image = imgs["Base Color"]
        tex_base.location = (-400, 200)
        links.new(tex_base.outputs['Color'], tint.inputs['Color1'])
    else:
        # no texture: set tint directly on base color
        bsdf.inputs['Base Color'].default_value = (*color_tint, 1.0)

    # Normal
    if imgs["Normal"]:
        tex_norm = nodes.new("ShaderNodeTexImage"); tex_norm.image = imgs["Normal"]
        tex_norm.location = (-400, 0)
        ensure_non_color(tex_norm.image)
        tex_norm.image.colorspace_settings.name = 'Non-Color'
        normal_map = nodes.new("ShaderNodeNormalMap"); normal_map.location = (-150, 0)
        normal_map.inputs['Strength'].default_value = normal_strength
        links.new(tex_norm.outputs['Color'], normal_map.inputs['Color'])
        links.new(normal_map.outputs['Normal'], bsdf.inputs['Normal'])

    # Metalness
    if imgs["Metalness"]:
        tex_metal = nodes.new("ShaderNodeTexImage"); tex_metal.image = imgs["Metalness"]
        tex_metal.location = (-400, -200)
        ensure_non_color(tex_metal.image)
        links.new(tex_metal.outputs['Color'], bsdf.inputs['Metallic'])
    else:
        bsdf.inputs['Metallic'].default_value = 0.0

    # Displacement (connect to Material Output displacement)
    if imgs["Displacement"]:
        tex_disp = nodes.new("ShaderNodeTexImage"); tex_disp.image = imgs["Displacement"]
        tex_disp.location = (-400, -400)
        ensure_non_color(tex_disp.image)
        # Convert color to height (in case it's colored): use RGB to BW or separate
        rgb2bw = nodes.new("ShaderNodeRGBToBW"); rgb2bw.location = (-200, -400)
        links.new(tex_disp.outputs['Color'], rgb2bw.inputs['Color'])
        disp_node = nodes.new("ShaderNodeDisplacement"); disp_node.location = (100, -400)
        disp_node.inputs['Scale'].default_value = disp_height
        links.new(rgb2bw.outputs['Val'], disp_node.inputs['Height'])
        links.new(disp_node.outputs['Displacement'], output.inputs['Displacement'])
        # Also set material settings for displacement (if using cycles)
        try:
            # enable displacement in material settings if available
            mat.cycles.displacement_method = 'BOTH'
        except Exception:
            pass

    # tidy node locations a bit (optional)
    for n in nodes:
        if n.location.x < -500:
            n.location.x = -500

    print("[Rust Addon] Material created/updated:", mat_name)
