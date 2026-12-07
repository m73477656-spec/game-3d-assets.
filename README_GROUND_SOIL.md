# Ground Soil PBR Generator

**Version:** 1.1.0  
**Requires:** Blender 4.2+ with NumPy (official Blender build)  
**Default output:** Materials-Textures/Ground_Soil/

## Do I need to paste code into Blender?
No. Double-click \`Tools/Windows/RUN_GROUND_SOIL.bat\` from your local repository. It launches Blender in background mode with a clean startup scene and runs the Python generator. You do not need to paste code into Blender's Text Editor or Console.

If Windows cannot find Blender, edit the BAT file and set \`BLENDER_EXE\` to the full path of \`blender.exe\`.

## Manual run
\`\`\`bat
blender --background --factory-startup --python Tools/Blender/generate_ground_soil.py -- --output Materials-Textures/Ground_Soil --resolution 2048
\`\`\`

Supported master sizes: 1024, 2048, 4096. Use 2K first; 4K may require several GB of RAM.

## Generated files
- Textures: Albedo (sRGB), tangent-space OpenGL Normal, Roughness, AO approximation, ORM (R=AO, G=Roughness, B=Metallic=0), 16-bit Height PNG and EXR master.
- Lower-resolution texture set for browser builds.
- Blender project with a Principled material and 2 x 2 m UV test tile.
- Godot StandardMaterial3D resource.
- 3 x 3 tiled preview and seam diagnostics JSON.

## Technical note
The maps are synthesized from periodic multi-scale noise and written as image textures; a Cycles bake operator is not used. AO is a restrained texture-space cavity estimate, not ray-traced ambient occlusion from geometry. Review the 3 x 3 preview under actual game lighting before production use.

For Godot, copy the generated \`Materials-Textures/Ground_Soil\` directory into the project preserving that path. The .tres resource expects textures under \`res://Materials-Textures/Ground_Soil/\`.
