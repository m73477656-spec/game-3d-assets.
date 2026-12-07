# Ground Soil PBR Generator

**Version:** 1.2.2  
**Requires:** Blender 4.2+ (including Blender 5.x) with NumPy from the official Blender build.  
**Default output:** Materials-Textures/Ground_Soil/

## Do I need to paste code into Blender?
No. Double-click `Tools/Windows/RUN_GROUND_SOIL.bat` from your extracted repository folder. It opens Blender normally and runs the generator. You do not need to paste code into Blender's Text Editor or Console.

The launcher searches common Windows install locations for `blender.exe`. If it cannot find Blender, it asks for the full path to that file.

## Run
1. Download the latest ZIP from the repository and extract the complete folder.
2. Run `Tools/Windows/RUN_GROUND_SOIL.bat`.
3. Keep Blender open while it creates the maps and saves `Blender/Ground_Soil.blend`.
4. The Blender scene removes the default cube and shows a 2 x 2 m material test tile.
5. The launcher reports success only if `GENERATION_OK.txt` was created.

## Manual run
```bat
blender --factory-startup --python Tools/Blender/generate_ground_soil.py -- --output Materials-Textures/Ground_Soil --resolution 2048
```

Supported master sizes: 1024, 2048, 4096. Use 2K first; 4K may require several GB of RAM.

## Generated files
- Albedo (sRGB), tangent-space OpenGL Normal, Roughness, AO approximation, ORM (R=AO, G=Roughness, B=Metallic=0), 16-bit Height PNG and EXR master.
- Lower-resolution texture set for browser builds.
- Blender project with a Principled material and 2 x 2 m UV test tile.
- Godot StandardMaterial3D resource.
- 3 x 3 tiled preview and seam diagnostics JSON.

## Technical note
PNG maps are written directly with a small standard-library PNG writer. The OpenEXR image buffer is explicitly RGBA (four floats per pixel) for Blender 5.x compatibility. EXR is optional; if it cannot be written, the generator continues because the 16-bit Height PNG is already available. AO is a restrained texture-space cavity estimate, not ray-traced ambient occlusion from geometry. Review the 3 x 3 preview under actual game lighting before production use.

For Godot, copy the generated `Materials-Textures/Ground_Soil` directory into the project preserving that path. The .tres resource expects textures under `res://Materials-Textures/Ground_Soil/`.
