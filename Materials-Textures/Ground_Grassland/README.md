# Ground Grassland — Blender + Godot asset

**Generator version:** 2.1.0  
**Blender:** 4.2+ (includes Blender 5.x API compatibility fixes; runtime generation still needs to be confirmed on the user's machine)  
**Output folder:** \`Materials-Textures/Ground_Grassland/\`

## What this creates

- A seamless 2K grass-and-soil PBR texture set: Albedo, OpenGL tangent Normal, Roughness, AO approximation, ORM and 16-bit Height.
- A lighter 1K set for browser builds.
- A Blender project containing a 2 x 2 m ground tile plus a separate mesh made from thousands of curved low-poly 3D grass blades grouped into clumps, plus scattered faceted pebbles.
- A Godot \`StandardMaterial3D\` resource using the generated textures.
- An optional \`Godot/Ground_Grassland.glb\` containing the ground tile and 3D grass cards. The generator writes \`Godot/GLB_EXPORT_STATUS.txt\`; if the glTF exporter is unavailable, the Blender project and texture maps are still generated.
- A 3 x 3 texture repeat preview and seam diagnostics.

The appearance is intended to be a natural, moderately dense meadow: visible earth between uneven green patches, narrow grass blades, olive and sunlit green variation, tiny mineral flecks and small surface relief.

## Run on Windows

1. Download the latest ZIP from the repository and extract the complete folder.
2. Open \`Tools/Windows/RUN_GROUND_SOIL.bat\`.
3. Double-click the BAT file. It finds Blender automatically in common Windows locations.
4. Keep Blender open until the generator completes.
5. Find the result in \`Materials-Textures/Ground_Grassland/\`.

Nothing needs to be pasted into Blender manually.

## Important distinction

The PBR maps are seamless 2D textures. The Blender project additionally contains curved actual 3D grass blades and scattered low-poly pebbles for close views. The 3D scatter is an example tile, not a fully scalable vegetation system; a large game terrain should scatter/instance grass over the terrain and vary the pattern to avoid obvious repetition. The GLB is optional and depends on Blender's glTF 2.0 exporter being enabled.

AO is an approximation, not ray-traced geometry AO. The height map includes subtle surface and blade relief, but does not replace the 3D grass geometry.

## Godot

Copy the generated \`Materials-Textures/Ground_Grassland/\` folder into the Godot project at the same relative path. The generated material resource is \`Godot/M_Ground_Grassland.tres\`. When available, import \`Godot/Ground_Grassland.glb\` to bring in the ground plane and 3D grass layer.
