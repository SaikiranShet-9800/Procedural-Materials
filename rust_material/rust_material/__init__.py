bl_info = {
    "name": "Rust Material Generator",
    "author": "Saikiran Shet",
    "version": (1, 2),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > Rust Material",
    "description": "Generates a rust material with textures and interactive controls",
    "category": "Material",
}

import bpy
import importlib

# safe import so reloading in Blender text editor doesn't break
from . import rust_generator
importlib.reload(rust_generator)
from .rust_generator import create_rust_material

# ------------------ Property Group ------------------ #
class RustProperties(bpy.types.PropertyGroup):
    roughness: bpy.props.FloatProperty(
        name="Roughness",
        description="Adjust material roughness",
        default=0.5,
        min=0.0,
        max=1.0,
        step=0.01
    )
    color_tint: bpy.props.FloatVectorProperty(
        name="Color Tint",
        description="Tint the rust material color",
        subtype='COLOR',
        size=3,
        min=0.0,
        max=1.0,
        default=(1.0, 1.0, 1.0)
    )
    normal_strength: bpy.props.FloatProperty(
        name="Normal Strength",
        description="Strength of the normal map",
        default=1.0,
        min=0.0,
        max=5.0,
        step=0.1
    )
    displacement_height: bpy.props.FloatProperty(
        name="Displacement Height",
        description="Height multiplier for displacement",
        default=0.05,
        min=0.0,
        max=1.0,
        step=0.01
    )

# ------------------ Operator ------------------ #
class RUST_OT_generate(bpy.types.Operator):
    bl_idname = "rust.generate_material"
    bl_label = "Generate Rust Material"
    bl_description = "Create or update a rust material with textures"

    def execute(self, context):
        props = context.scene.rust_props
        try:
            create_rust_material(
                roughness=props.roughness,
                color_tint=props.color_tint,
                normal_strength=props.normal_strength,
                disp_height=props.displacement_height
            )
            self.report({'INFO'}, "Rust Material Created / Updated Successfully!")
        except Exception as e:
            # also print to console for full traceback
            import traceback
            traceback.print_exc()
            self.report({'ERROR'}, f"Rust addon error: {str(e)}")
        return {'FINISHED'}

# ------------------ Panel ------------------ #
class RUST_PT_panel(bpy.types.Panel):
    bl_label = "Rust Material Generator"
    bl_idname = "RUST_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Rust Material'

    def draw(self, context):
        layout = self.layout
        props = context.scene.rust_props

        layout.prop(props, "roughness")
        layout.prop(props, "normal_strength")
        layout.prop(props, "displacement_height")
        layout.prop(props, "color_tint")
        layout.operator("rust.generate_material", text="Create / Update Rust Material")

# ------------------ Registration ------------------ #
classes = [RustProperties, RUST_OT_generate, RUST_PT_panel]

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.rust_props = bpy.props.PointerProperty(type=RustProperties)

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.rust_props

if __name__ == "__main__":
    register()
