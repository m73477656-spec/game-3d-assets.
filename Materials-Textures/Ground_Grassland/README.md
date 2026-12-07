# Ground Grassland — Blender + Godot asset

**Generator version:** 2.2.0  
**Blender:** 4.2+ (includes Blender 5.x compatibility fixes; runtime confirmation is still required on the user's machine)  
**Output folder:** \`Materials-Textures/Ground_Grassland/\`

## What this creates

- A greener, denser seamless 2K grass-and-soil PBR set: Albedo, OpenGL tangent Normal, Roughness, AO approximation, ORM and 16-bit Height.
- A lighter 1K set for browser builds.
- A Blender project with a 2 x 2 m ground tile, curved 3D grass blades grouped into clumps, and scattered low-poly pebbles.
- A Godot \`StandardMaterial3D\` resource.
- An optional \`Godot/Ground_Grassland.glb\` containing the ground tile, 3D grass and pebbles. Export depends on Blender's glTF 2.0 exporter.
- A local HTML material board at \`Preview/index.html\`, with 3x3 repeat, Albedo, Normal, Roughness, AO and Height maps.

The target look is a lush temperate meadow: more continuous fresh green coverage, mixed green shades, visible small pockets of earth, curved blades, tiny stones and natural patch variation.

## One-time setup: stop downloading ZIP files for every update

The easiest recurring workflow is to clone the repository once with GitHub Desktop.

1. Open GitHub Desktop.
2. Choose **File → Clone repository… → URL**.
3. Paste this exact clone URL: \`https://github.com/m73477656-spec/game-3d-assets..git\`
4. Choose a folder on your PC and click **Clone**.
5. Run \`Tools/Windows/RUN_GROUND_SOIL.bat\` from that cloned folder.

For every future generator update, open GitHub Desktop, click **Fetch origin**, then **Pull origin**, and run the same BAT file again. Do not download another ZIP.

## Windows generation

Double-click \`Tools/Windows/RUN_GROUND_SOIL.bat\`. The launcher searches common Windows Blender install locations, runs the script and waits for completion. No code needs to be pasted into Blender.

After a successful run, the default browser automatically opens \`Materials-Textures/Ground_Grassland/Preview/index.html\`. This page reads the maps from the local output folder and is overwritten with the newest previews on every run. Refresh the browser page to see the latest generation.

If the browser does not open automatically, double-click \`Preview/index.html\`.

## Output

- \`Blender/Ground_Grassland.blend\` — tile, 3D curved grass blades and stones.
- \`Textures/2K/\` — main texture set.
- \`Textures/1K/\` — lighter texture set.
- \`Godot/M_Ground_Grassland.tres\` — Godot material resource.
- \`Godot/Ground_Grassland.glb\` — optional mesh export if the exporter is available.
- \`Preview/index.html\` — local browser preview.
- \`Preview/seam_report.json\` — tiling diagnostic.

## Important distinction

The PBR maps are seamless 2D textures. The Blender project additionally contains curved 3D grass blades and scattered pebbles for close views. The 3D scatter is an example tile, not a fully scalable vegetation system; a large game terrain should scatter/instance grass over the terrain and vary the pattern to avoid obvious repetition. The GLB is optional and depends on Blender's glTF 2.0 exporter being enabled.

AO is an approximation, not ray-traced geometry AO. The height map includes subtle surface and blade relief, but does not replace the 3D grass geometry.

## Visual references

These pages were used as visual direction only; no source texture files were copied into this generator:

- [Meadow grass with clover — Gridsnap](https://gridsnap.app/textures/meadow-grass-with-clover/) — useful for the balance of dark green, green, exposed soil and irregular clover/grass patches.
- [Grass Ground PBR — CGAxis](https://cgaxis.com/product/grass-ground-6825/) — dense short blades with small stones and visible soil.
- [Seamless Grass Textures — Meshy](https://www.meshy.ai/textures/grass) — examples spanning lawn, meadow, moss and forest-floor ground cover.

## Godot

Copy the generated \`Materials-Textures/Ground_Grassland/\` folder into the Godot project at the same relative path. The generated material resource is \`Godot/M_Ground_Grassland.tres\`. When available, import \`Godot/Ground_Grassland.glb\` to bring in the ground plane, 3D grass and pebbles.
