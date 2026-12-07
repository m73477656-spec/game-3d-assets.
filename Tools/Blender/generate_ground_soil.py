#!/usr/bin/env python3
"""Ground Grassland PBR Generator for Blender 4.2+.

Generates seamless grass-and-soil PBR maps, a Blender Principled material,
a 2 x 2 m ground tile with real low-poly 3D grass blades, a Godot material,
an optional GLB export, a 3x3 preview and seam diagnostics.

Run:
  blender --background --factory-startup --python generate_ground_soil.py -- --output ./Materials-Textures/Ground_Grassland --resolution 2048

Requires NumPy bundled with the official Blender distribution.
"""
from __future__ import annotations
import argparse, binascii, json, struct, sys, time, traceback, webbrowser, zlib
from pathlib import Path

try:
    import bpy
except Exception as exc:
    raise SystemExit("Run this script with Blender: blender --python generate_ground_soil.py") from exc
try:
    import numpy as np
except Exception as exc:
    raise SystemExit("NumPy is unavailable. Use an official Blender 4.2+ build with NumPy.") from exc

VERSION = "2.4.0"
COLLECTION_NAME = "GROUND_GRASSLAND_GENERATOR"
MATERIAL_NAME = "M_Ground_Grassland"
TILE_SIZE_METERS = 2.0

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Generate seamless Ground Grassland PBR maps")
    p.add_argument("--output", default="./Materials-Textures/Ground_Grassland")
    p.add_argument("--resolution", type=int, default=2048, choices=(1024, 2048, 4096))
    p.add_argument("--seed", type=int, default=731942)
    p.add_argument("--skip-blend-save", action="store_true")
    p.add_argument("--no-open-preview", action="store_true", help="Do not open the local HTML preview after generation")
    return p.parse_args(argv)

def smoothstep(t):
    return t * t * (3.0 - 2.0 * t)

def periodic_noise(size, cells, rng):
    """Wrapped 2D value noise: lattice indices repeat exactly at UV 0/1."""
    grid = rng.random((cells, cells), dtype=np.float32)
    q = np.arange(size, dtype=np.float32) * (float(cells) / size)
    i0 = np.floor(q).astype(np.int32) % cells
    f = smoothstep(q - np.floor(q)).astype(np.float32)
    i1 = (i0 + 1) % cells
    u, v = f[None, :], f[:, None]
    a = grid[i0[:, None], i0[None, :]]
    b = grid[i0[:, None], i1[None, :]]
    c = grid[i1[:, None], i0[None, :]]
    d = grid[i1[:, None], i1[None, :]]
    top = a + (b - a) * u
    bot = c + (d - c) * u
    return (top + (bot - top) * v).astype(np.float32, copy=False)

def normalize01(a):
    lo, hi = float(a.min()), float(a.max())
    return np.full_like(a, .5) if hi - lo < 1e-8 else ((a - lo) / (hi - lo)).astype(np.float32)

def build_fields(size, seed):
    rng = np.random.default_rng(seed)
    print(f"[Ground Grassland] Building {size}x{size} grassland PBR fields...")
    macro = periodic_noise(size, 5, rng)
    mid = periodic_noise(size, 15, rng)
    clump = periodic_noise(size, 38, rng)
    fine = periodic_noise(size, 112, rng)
    grain = periodic_noise(size, 280, rng)
    micro = periodic_noise(size, 720, rng)
    # Fine mineral and soil-pore noise adds a grounded, natural surface grain.
    soil_fine = periodic_noise(size, 430, rng)
    soil_grain = periodic_noise(size, 1350, rng)

    height = (.31*macro + .24*mid + .18*clump + .13*fine +
              .075*grain + .035*micro + .020*soil_fine + .010*soil_grain)
    height = np.clip(.43 + (normalize01(height) - .5)*.34, 0, 1).astype(np.float32)

    variation = ((macro-.5)*.095 + (mid-.5)*.075 + (clump-.5)*.055 +
                 (fine-.5)*.028 + (grain-.5)*.018)
    flecks = np.clip((grain-.70)*2.0, 0, 1)
    dark_grit = np.clip((micro-.76)*2.6, 0, 1)
    soil_pores = (soil_fine-.5)*.024 + (soil_grain-.5)*.012
    mineral_specks = np.clip((soil_grain-.72)*3.0, 0.0, .30)
    albedo = np.empty((size, size, 3), dtype=np.float32)
    # Slightly varied warm earth: fine pores, grains and low-contrast color mottling.
    albedo[..., 0] = .282 + variation*1.02 + soil_pores + flecks*.016 - dark_grit*.013
    albedo[..., 1] = .174 + variation*.84 + soil_pores*.72 + flecks*.009 - dark_grit*.010
    albedo[..., 2] = .103 + variation*.64 + soil_pores*.48 + flecks*.004 - dark_grit*.008
    mineral_rgb = np.array([.225, .198, .155], dtype=np.float32)
    albedo = albedo*(1.0-mineral_specks[..., None]*.16) + mineral_rgb*(mineral_specks[..., None]*.16)
    np.clip(albedo, .025, .85, out=albedo)

    # Irregular moss/grass patches: all fields wrap, so the ground texture tiles.
    patch = (.50*periodic_noise(size, 8, rng) +
             .32*periodic_noise(size, 23, rng) +
             .18*periodic_noise(size, 61, rng))
    grass_region = smoothstep(np.clip((patch - .17) / .54, 0.0, 1.0))
    grass_region = np.clip(grass_region * (1.00 + fine*.18), 0.0, 1.0)
    moss = np.empty_like(albedo)
    moss[..., 0] = .027 + macro*.018 + fine*.009 + soil_fine*.003
    moss[..., 1] = .178 + macro*.057 + fine*.040 + soil_fine*.012 + soil_grain*.006
    moss[..., 2] = .015 + fine*.013 + soil_grain*.003
    base_blend = np.clip(grass_region*.83, 0.0, .90)[..., None]
    albedo = albedo*(1.0-base_blend) + moss*base_blend

    # Tiny mineral grains and pebbly flecks remain visible through the grass.
    pebble = np.clip((micro-.89)*5.5, 0.0, .28) * (1.0-grass_region*.42)
    pebble_rgb = np.array([.205, .185, .145], dtype=np.float32)
    albedo = albedo*(1.0-pebble[..., None]) + pebble_rgb*pebble[..., None]

    # Paint thousands of narrow, tapered blades into the color/height maps.
    # Each blade is periodically copied across image borders.
    blade_mask = np.zeros((size, size), dtype=np.float32)
    palette = np.array([
        [.018, .085, .010],  # deep shade
        [.025, .145, .012],  # pine green
        [.035, .225, .018],  # meadow green
        [.055, .335, .028],  # fresh grass
        [.135, .440, .045],  # sunlit tips
        [.145, .270, .025],  # olive blades
        [.225, .285, .065],  # a few dry blades
    ], dtype=np.float32)
    blade_count = max(3000, int((size/2048.0)**2 * 23000))
    for blade_index in range(blade_count):
        bx = float(rng.uniform(0, size))
        by = float(rng.uniform(0, size))
        ix, iy = int(bx) % size, int(by) % size
        local_grass = float(grass_region[iy, ix])
        if rng.random() > (0.035 + .965*local_grass):
            continue

        length = float(rng.uniform(size*.0075, size*.027))
        angle = float(rng.uniform(0.0, 2.0*np.pi))
        dx, dy = np.cos(angle), np.sin(angle)
        curve = float(rng.uniform(-1.0, 1.0) * length * .12)
        width = float(rng.uniform(.95, 2.6))
        ex, ey = bx + dx*length, by + dy*length
        min_x, max_x = min(bx, ex)-width-2, max(bx, ex)+width+2
        min_y, max_y = min(by, ey)-width-2, max(by, ey)+width+2
        blade_color = palette[int(rng.integers(0, len(palette)))]
        blade_color = np.clip(blade_color + rng.normal(0.0, .006, 3), 0.0, 1.0)

        for ox in (-size, 0, size):
            if max_x+ox < 0 or min_x+ox >= size:
                continue
            x0 = max(0, int(np.floor(min_x+ox)))
            x1 = min(size, int(np.ceil(max_x+ox))+1)
            if x1 <= x0:
                continue
            gx = np.arange(x0, x1, dtype=np.float32)[None, :] - ox
            for oy in (-size, 0, size):
                if max_y+oy < 0 or min_y+oy >= size:
                    continue
                y0 = max(0, int(np.floor(min_y+oy)))
                y1 = min(size, int(np.ceil(max_y+oy))+1)
                if y1 <= y0:
                    continue
                gy = np.arange(y0, y1, dtype=np.float32)[:, None] - oy
                t = np.clip(((gx-bx)*dx + (gy-by)*dy) / max(length*length, 1e-6), 0.0, 1.0)
                bend = np.sin(np.pi*t)*curve
                axis_x = bx + dx*length*t - dy*bend
                axis_y = by + dy*length*t + dx*bend
                dist = np.sqrt((gx-axis_x)**2 + (gy-axis_y)**2)
                taper = width*(1.0-.76*t)
                alpha = np.clip((taper + .72 - dist) / 1.25, 0.0, 1.0)
                if float(alpha.max()) <= 0.0:
                    continue
                region = albedo[y0:y1, x0:x1, :]
                region[:] = region*(1.0-alpha[..., None]) + blade_color[None, None, :]*alpha[..., None]
                bm = blade_mask[y0:y1, x0:x1]
                bm[:] = np.maximum(bm, alpha)

    height = np.clip(height + blade_mask*.12, 0.0, 1.0)
    rough = np.clip(.86 + (mid-.5)*.10 + (fine-.5)*.075 + (grain-.5)*.040 +
                    (micro-.5)*.030 + (soil_fine-.5)*.035 + (soil_grain-.5)*.018 +
                    grass_region*.025 + blade_mask*.025, .68, .99).astype(np.float32)

    # Subtle texture-space cavity estimate; not ray-traced geometry AO.
    near = (np.roll(height,3,0)+np.roll(height,-3,0)+np.roll(height,3,1)+np.roll(height,-3,1)+
            np.roll(height,6,0)+np.roll(height,-6,0)+np.roll(height,6,1)+np.roll(height,-6,1))*.125
    ao = np.clip(1.0 - np.maximum(near-height, 0)*1.75, .76, 1.0).astype(np.float32)

    # Tangent-space OpenGL normal from the combined soil and blade height.
    dx = (np.roll(height,-1,1)-np.roll(height,1,1))*.5
    dy = (np.roll(height,-1,0)-np.roll(height,1,0))*.5
    scale = size * .028 / TILE_SIZE_METERS
    nx, ny, nz = -dx*scale, -dy*scale, np.ones_like(dx)
    inv = 1.0 / np.sqrt(nx*nx + ny*ny + nz*nz)
    normal = np.empty((size,size,3), dtype=np.float32)
    normal[...,0], normal[...,1], normal[...,2] = nx*inv*.5+.5, ny*inv*.5+.5, nz*inv*.5+.5
    orm = np.empty((size,size,3), dtype=np.float32)
    orm[...,0], orm[...,1], orm[...,2] = ao, rough, 0.0
    return {"albedo":albedo, "normal":normal, "roughness":rough, "ao":ao,
            "orm":orm, "height":height, "grass_region":grass_region}

def downsample2(a):
    h,w = a.shape[:2]
    if a.ndim == 2:
        return a.reshape(h//2,2,w//2,2).mean(axis=(1,3)).astype(np.float32)
    return a.reshape(h//2,2,w//2,2,a.shape[2]).mean(axis=(1,3)).astype(np.float32)

def png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", binascii.crc32(tag + data) & 0xffffffff))

def write_png(path, array, bit_depth=8, srgb_encode=False):
    """Write standards-compliant 8/16-bit PNG without Blender image-format settings."""
    arr = np.asarray(array, dtype=np.float32)
    if arr.ndim == 2:
        color_type = 0  # grayscale
    elif arr.ndim == 3 and arr.shape[2] == 3:
        color_type = 2  # RGB
    else:
        raise ValueError(f"Unsupported PNG array shape: {arr.shape}")
    h, w = arr.shape[:2]
    arr = np.clip(arr, 0.0, 1.0)
    if srgb_encode:
        arr = np.where(arr <= 0.0031308, arr * 12.92,
                       1.055 * np.power(arr, 1.0 / 2.4) - 0.055)
    if bit_depth == 16:
        packed = np.rint(arr * 65535.0).astype(">u2", copy=False)
    elif bit_depth == 8:
        packed = np.rint(arr * 255.0).astype(np.uint8)
    else:
        raise ValueError("PNG bit depth must be 8 or 16")
    # PNG scanlines are stored top-to-bottom. Filter 0 = None.
    raw = b"".join(b"\x00" + packed[y].tobytes() for y in range(h))
    ihdr = struct.pack(">IIBBBBB", w, h, bit_depth, color_type, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) +
           png_chunk(b"IDAT", zlib.compress(raw, 6)) + png_chunk(b"IEND", b""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)

def save_image(name, array, path, color_space="Non-Color", fmt="PNG", depth="8"):
    h, w = array.shape[:2]
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old, do_unlink=True)

    if fmt == "PNG":
        write_png(path, array, 16 if depth == "16" else 8,
                  srgb_encode=(color_space == "sRGB"))
        img = bpy.data.images.load(str(path), check_existing=False)
        img.name = name
    elif fmt == "OPEN_EXR":
        # Blender's Image.save() supports OpenEXR, while PNG output above
        # is written directly to avoid removed Image.color_mode properties.
        # Blender Image.pixels stores RGBA values per pixel, even when
        # alpha output is disabled. Pass exactly 4 floats per pixel.
        img = bpy.data.images.new(name, width=w, height=h, alpha=True, float_buffer=True)
        pixels = np.asarray(array, dtype=np.float32)
        if pixels.ndim == 2:
            pixels = np.repeat(pixels[..., None], 3, axis=2)
        elif pixels.ndim != 3 or pixels.shape[2] != 3:
            raise ValueError("Unsupported EXR array shape: " + str(pixels.shape))
        pixels = np.flipud(pixels)
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[..., :3] = pixels
        expected = w * h * 4
        if rgba.size != expected:
            raise ValueError("EXR pixel buffer has " + str(rgba.size) + " values; expected " + str(expected))
        img.pixels.foreach_set(rgba.reshape(-1))
        img.filepath_raw = str(path)
        img.file_format = "OPEN_EXR"
        img.save()
    else:
        raise ValueError(f"Unsupported image format: {fmt}")

    try:
        img.colorspace_settings.name = color_space
    except Exception:
        pass
    return img

def save_map_set(folder, suffix, f):
    folder.mkdir(parents=True, exist_ok=True)
    maps = {}
    maps["albedo"] = save_image("Grassland_Albedo_"+suffix, f["albedo"], folder/f"Grassland_Albedo_{suffix}.png", "sRGB")
    maps["normal"] = save_image("Grassland_Normal_GL_"+suffix, f["normal"], folder/f"Grassland_Normal_GL_{suffix}.png")
    maps["roughness"] = save_image("Grassland_Roughness_"+suffix, f["roughness"], folder/f"Grassland_Roughness_{suffix}.png")
    maps["ao"] = save_image("Grassland_AO_"+suffix, f["ao"], folder/f"Grassland_AO_{suffix}.png")
    maps["orm"] = save_image("Grassland_ORM_"+suffix, f["orm"], folder/f"Grassland_ORM_{suffix}.png")
    maps["height"] = save_image("Grassland_Height_"+suffix, f["height"], folder/f"Grassland_Height_{suffix}.png", depth="16")
    if suffix in ("2K", "4K"):
        try:
            save_image("Grassland_Height_Master", f["height"], folder/"Grassland_Height_Master.exr", fmt="OPEN_EXR")
        except Exception as exc:
            # EXR is an optional master copy. The 16-bit Height PNG above is
            # already saved, so an unavailable EXR writer must not abort the
            # complete material/project generation.
            print("[Ground Grassland] WARNING: EXR height master skipped: " + str(exc))
    return maps

def build_material(maps):
    mat = bpy.data.materials.get(MATERIAL_NAME) or bpy.data.materials.new(MATERIAL_NAME)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (620,80)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (350,80)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    def tex(img, label, loc):
        n = nodes.new("ShaderNodeTexImage"); n.image=img; n.label=label
        n.location=loc; n.extension="REPEAT"; return n
    al = tex(maps["albedo"], "Albedo / sRGB", (-600,260))
    ro = tex(maps["roughness"], "Roughness / Non-Color", (-600,30))
    no = tex(maps["normal"], "Normal OpenGL / Non-Color", (-600,-220))
    links.new(al.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(ro.outputs["Color"], bsdf.inputs["Roughness"])
    nm = nodes.new("ShaderNodeNormalMap"); nm.location=(-120,-220); nm.space="TANGENT"
    links.new(no.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.0
    mat.diffuse_color = (.10,.24,.04,1)
    return mat

def make_grass_materials():
    palette = [
        ("M_Grass_Deep_Green", (.018, .080, .012)),
        ("M_Grass_Forest_Green", (.028, .150, .016)),
        ("M_Grass_Fresh_Green", (.048, .255, .026)),
        ("M_Grass_Sunlit_Tips", (.115, .355, .045)),
        ("M_Grass_Olive", (.115, .205, .026)),
        ("M_Grass_Dry_Straw", (.205, .220, .060)),
    ]
    materials = []
    for name, color in palette:
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*color, 1.0)
            bsdf.inputs["Roughness"].default_value = .82
            bsdf.inputs["Metallic"].default_value = 0.0
        mat.diffuse_color = (*color, 1.0)
        materials.append(mat)
    return materials

def make_grass_blade_mesh(collection, grass_region, seed):
    rng = np.random.default_rng(seed + 1907)
    hmap, wmap = grass_region.shape
    verts, faces, face_material_ids = [], [], []
    weights = np.array([.12, .25, .29, .13, .15, .06], dtype=np.float64)
    blade_materials = make_grass_materials()
    segments = 5

    # Curved ribbon blades, with a tapered tip and two-sided polygons.
    for _ in range(3700):
        cx = float(rng.uniform(-.985, .985))
        cy = float(rng.uniform(-.985, .985))
        ix = int(np.clip((cx+1.0)*.5*(wmap-1), 0, wmap-1))
        iy = int(np.clip((cy+1.0)*.5*(hmap-1), 0, hmap-1))
        patch_strength = float(grass_region[iy, ix])
        if rng.random() > (.04 + .96*patch_strength):
            continue
        blade_count = int(rng.integers(4, 9))
        for _blade in range(blade_count):
            bx = cx + float(rng.normal(0.0, .012))
            by = cy + float(rng.normal(0.0, .012))
            bx = float(np.clip(bx, -1.02, 1.02))
            by = float(np.clip(by, -1.02, 1.02))
            angle = float(rng.uniform(0.0, 2.0*np.pi))
            dx, dy = np.cos(angle), np.sin(angle)
            perp_x, perp_y = -dy, dx
            height = float(rng.uniform(.045, .115))
            width = float(rng.uniform(.0027, .0052))
            lean = height * float(rng.uniform(.14, .50))
            curve = float(rng.uniform(-.018, .018))
            base_z = float(rng.uniform(.0015, .0040))

            left_ids, right_ids = [], []
            for segment in range(segments+1):
                t = segment/segments
                center_x = bx + dx*lean*t*t + perp_x*curve*np.sin(np.pi*t)
                center_y = by + dy*lean*t*t + perp_y*curve*np.sin(np.pi*t)
                width_t = width*((1.0-t)**.82) + .00018
                z = base_z + height*t
                left_ids.append(len(verts))
                verts.append((center_x-perp_x*width_t*.5,
                              center_y-perp_y*width_t*.5, z))
                right_ids.append(len(verts))
                verts.append((center_x+perp_x*width_t*.5,
                              center_y+perp_y*width_t*.5, z))

            material_id = int(rng.choice(len(blade_materials), p=weights))
            for segment in range(segments):
                quad = (left_ids[segment], right_ids[segment],
                        right_ids[segment+1], left_ids[segment+1])
                faces.append(quad)
                faces.append(tuple(reversed(quad)))
                face_material_ids.extend((material_id, material_id))

    if not verts:
        return None, blade_materials
    mesh = bpy.data.meshes.new("Grass_Blade_Clumps_Mesh")
    mesh.from_pydata(verts, [], faces)
    for mat in blade_materials:
        mesh.materials.append(mat)
    mesh.update()
    for poly, material_id in zip(mesh.polygons, face_material_ids):
        poly.material_index = material_id
    obj = bpy.data.objects.new("Grass_Blade_Clumps_3D", mesh)
    collection.objects.link(obj)
    obj["grass_blade_count"] = len(face_material_ids)//(segments*2)
    obj["tile_size_m"] = TILE_SIZE_METERS
    obj["purpose"] = "Curved low-poly 3D grass blades for close-up preview and export"
    return obj, blade_materials

def make_pebble_mesh(collection, grass_region, seed):
    rng = np.random.default_rng(seed + 4211)
    hmap, wmap = grass_region.shape
    verts, faces, material_ids = [], [], []
    palette = [
        ("M_Pebble_Warm_Gray", (.19, .17, .135)),
        ("M_Pebble_Sandstone", (.24, .205, .15)),
        ("M_Pebble_Dark_Slate", (.105, .105, .095)),
    ]
    materials = []
    for name, color in palette:
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*color, 1.0)
            bsdf.inputs["Roughness"].default_value = .9
            bsdf.inputs["Metallic"].default_value = 0.0
        mat.diffuse_color = (*color, 1.0)
        materials.append(mat)

    # Sparse small faceted stones, preferentially placed in exposed soil patches.
    for _ in range(430):
        x = float(rng.uniform(-.99, .99))
        y = float(rng.uniform(-.99, .99))
        ix = int(np.clip((x+1.0)*.5*(wmap-1), 0, wmap-1))
        iy = int(np.clip((y+1.0)*.5*(hmap-1), 0, hmap-1))
        grass = float(grass_region[iy, ix])
        if rng.random() > (.035 + .80*(1.0-grass)):
            continue
        radius_x = float(rng.uniform(.006, .019))
        radius_y = radius_x*float(rng.uniform(.58, 1.28))
        height = float(rng.uniform(.003, .010))
        base_z = .001
        rotation = float(rng.uniform(0.0, 2*np.pi))
        ring_count = 6
        bottom_id = len(verts)
        verts.append((x, y, base_z))
        ring_ids = []
        for j in range(ring_count):
            a = rotation + 2*np.pi*j/ring_count
            jitter = float(rng.uniform(.78, 1.18))
            ring_ids.append(len(verts))
            verts.append((x+np.cos(a)*radius_x*jitter,
                          y+np.sin(a)*radius_y*jitter,
                          base_z+height*float(rng.uniform(.22, .58))))
        top_id = len(verts)
        verts.append((x+float(rng.uniform(-.002,.002)),
                      y+float(rng.uniform(-.002,.002)),
                      base_z+height))
        mat_id = int(rng.integers(0, len(materials)))
        for j in range(ring_count):
            nxt = (j+1)%ring_count
            faces.append((bottom_id, ring_ids[nxt], ring_ids[j]))
            material_ids.append(mat_id)
            faces.append((top_id, ring_ids[j], ring_ids[nxt]))
            material_ids.append(mat_id)

    if not faces:
        return None
    mesh = bpy.data.meshes.new("Small_Pebbles_Mesh")
    mesh.from_pydata(verts, [], faces)
    for mat in materials:
        mesh.materials.append(mat)
    mesh.update()
    for poly, material_id in zip(mesh.polygons, material_ids):
        poly.material_index = material_id
    obj = bpy.data.objects.new("Small_Pebbles_3D", mesh)
    collection.objects.link(obj)
    obj["pebble_count"] = len(material_ids)//(ring_count*2)
    return obj

def make_test_tile(mat, grass_region, seed):
    old = bpy.data.collections.get(COLLECTION_NAME)
    if old:
        for obj in list(old.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for scene in bpy.data.scenes:
            if old.name in scene.collection.children:
                scene.collection.children.unlink(old)
        bpy.data.collections.remove(old)

    # The launcher starts with a factory scene; remove its default cube/camera/light.
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    coll = bpy.data.collections.new(COLLECTION_NAME)
    bpy.context.scene.collection.children.link(coll)
    mesh = bpy.data.meshes.new("Ground_Grassland_Tile_Mesh")
    mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)], [], [(0,1,2,3)])
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = ((co.x+1)*.5, (co.y+1)*.5)
    obj = bpy.data.objects.new("Ground_Grassland_Tile_2m", mesh)
    coll.objects.link(obj)
    obj.data.materials.append(mat)
    obj["tile_size_m"] = TILE_SIZE_METERS
    grass_obj, grass_mats = make_grass_blade_mesh(coll, grass_region, seed)
    pebble_obj = make_pebble_mesh(coll, grass_region, seed)

    obj.select_set(True)
    if grass_obj:
        grass_obj.select_set(True)
    if pebble_obj:
        pebble_obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_location = (0.0, 0.0, .02)
                space.region_3d.view_distance = 3.8
                space.shading.type = "MATERIAL"
    print("[Ground Grassland] 3D grass blades created: " +
          str(grass_obj["grass_blade_count"] if grass_obj else 0))
    print("[Ground Grassland] 3D pebbles created: " +
          str(pebble_obj["pebble_count"] if pebble_obj else 0))
    return obj, grass_obj, pebble_obj


def export_grassland_glb(folder, objects):
    """Try exporting the ground tile and real grass cards for Godot."""
    godot = folder/"Godot"
    godot.mkdir(parents=True, exist_ok=True)
    status = godot/"GLB_EXPORT_STATUS.txt"
    try:
        if not hasattr(bpy.ops, "export_scene") or not hasattr(bpy.ops.export_scene, "gltf"):
            raise RuntimeError("glTF 2.0 exporter is not enabled in this Blender installation")
        bpy.ops.object.select_all(action="DESELECT")
        selected = [obj for obj in objects if obj is not None]
        for obj in selected:
            obj.select_set(True)
        if selected:
            bpy.context.view_layer.objects.active = selected[0]
        target = godot/"Ground_Grassland.glb"
        bpy.ops.export_scene.gltf(
            filepath=str(target),
            export_format="GLB",
            use_selection=True
        )
        status.write_text("GLB export completed: Ground_Grassland.glb\n", encoding="utf-8")
        print("[Ground Grassland] Godot GLB exported: " + str(target))
        return True
    except Exception as exc:
        status.write_text(
            "GLB export was skipped. The Blender project and PBR textures are still available.\n"
            "Reason: " + str(exc) + "\n"
            "Enable/install the Blender glTF 2.0 exporter, then export the two mesh objects.\n",
            encoding="utf-8")
        print("[Ground Grassland] WARNING: GLB export skipped: " + str(exc))
        return False


def write_godot(folder, suffix):
    godot = folder/"Godot"; godot.mkdir(parents=True, exist_ok=True)
    s = f"""[gd_resource type="StandardMaterial3D" load_steps=5 format=3]

[ext_resource type="Texture2D" path="res://Materials-Textures/Ground_Grassland/Textures/{suffix}/Grassland_Albedo_{suffix}.png" id="1_albedo"]
[ext_resource type="Texture2D" path="res://Materials-Textures/Ground_Grassland/Textures/{suffix}/Grassland_Roughness_{suffix}.png" id="2_rough"]
[ext_resource type="Texture2D" path="res://Materials-Textures/Ground_Grassland/Textures/{suffix}/Grassland_Normal_GL_{suffix}.png" id="3_normal"]
[ext_resource type="Texture2D" path="res://Materials-Textures/Ground_Grassland/Textures/{suffix}/Grassland_AO_{suffix}.png" id="4_ao"]

[resource]
resource_name = "M_Ground_Grassland"
metallic = 0.0
roughness = 1.0
albedo_texture = ExtResource("1_albedo")
roughness_texture = ExtResource("2_rough")
normal_enabled = true
normal_scale = 0.85
normal_texture = ExtResource("3_normal")
ao_enabled = true
ao_light_affect = 0.35
ao_texture = ExtResource("4_ao")
uv1_scale = Vector3(1, 1, 1)
"""
    (godot/"M_Ground_Grassland.tres").write_text(s, encoding="utf-8")

def write_preview(folder, fields, suffix):
    preview = folder/"Preview"; preview.mkdir(parents=True, exist_ok=True)
    step = max(1, fields["albedo"].shape[0] // 512)
    sample = fields["albedo"][::step, ::step, :]
    tiled = np.tile(sample, (3,3,1))
    write_png(preview/"Ground_Grassland_Tile_3x3.png", tiled, bit_depth=8, srgb_encode=True)

    # A local HTML material board lets the user inspect each generation
    # without hunting through folders or downloading another ZIP.
    cards = [
        ("3x3 repeat preview", "Ground_Grassland_Tile_3x3.png", "Large"),
        ("Albedo / base color", f"../Textures/{suffix}/Grassland_Albedo_{suffix}.png", "Large"),
        ("Normal (OpenGL)", f"../Textures/{suffix}/Grassland_Normal_GL_{suffix}.png", "Small"),
        ("Roughness", f"../Textures/{suffix}/Grassland_Roughness_{suffix}.png", "Small"),
        ("Ambient occlusion", f"../Textures/{suffix}/Grassland_AO_{suffix}.png", "Small"),
        ("Height · 16 bit", f"../Textures/{suffix}/Grassland_Height_{suffix}.png", "Small"),
    ]
    card_html = []
    for label, src, size_class in cards:
        card_html.append(
            '<article class="card ' + size_class.lower() + '"><h2>' + label +
            '</h2><img loading="lazy" src="' + src + '" alt="' + label +
            '"></article>'
        )
    html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ground Grassland · Material Preview</title>
<style>
:root{color-scheme:dark;font-family:Inter,Segoe UI,Arial,sans-serif;background:#111713;color:#edf4ee}
body{margin:0;padding:28px;max-width:1280px;margin-inline:auto}
h1{font-size:clamp(24px,4vw,36px);margin:0 0 8px}
p{color:#b4c3b6;line-height:1.55}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px;margin-top:22px}
.card{background:#1b251e;border:1px solid #35443a;border-radius:12px;padding:12px;min-width:0}
.card.large{grid-column:span 2}
.card h2{font-size:14px;font-weight:600;margin:0 0 10px;color:#d9e7da}
.card img{width:100%;height:auto;display:block;border-radius:7px;background:#0d110e;image-rendering:auto}
.note{font-size:12px;color:#91a493;margin-top:20px}
@media(max-width:620px){body{padding:16px}.card.large{grid-column:span 1}}
</style></head>
<body>
<h1>Ground Grassland · Material Preview</h1>
<p>Generated locally. Refresh this page after another run to view the newest maps.</p>
<div class="grid">__CARDS__</div>
<p class="note">PBR maps are texture previews. Actual raised grass blades and stones are in the Blender project and optional Godot GLB.</p>
</body></html>"""
    html = html.replace("__CARDS__", "\n".join(card_html))
    page = preview/"index.html"
    page.write_text(html, encoding="utf-8")

    a = fields["albedo"]
    report = {
        "generator_version": VERSION, "resolution": int(a.shape[0]), "tile_size_m": TILE_SIZE_METERS,
        "method": "periodic grass-and-soil fields, tapered blade strokes and 3D curved grass blade mesh",
        "continuity_check": {
            "periodic_lattice_wrap": True,
            "edge_pixel_mean_abs_delta_albedo": float(np.abs(a[:,0,:]-a[:,-1,:]).mean()),
            "edge_pixel_max_abs_delta_albedo": float(np.abs(a[:,0,:]-a[:,-1,:]).max()),
            "note": "Edge texels are neighboring samples, not duplicated border texels; inspect the 3x3 preview."
        },
        "maps": ["Grassland_Albedo","Grassland_Normal_GL","Grassland_Roughness","Grassland_AO_approximation","Grassland_ORM","Grassland_Height_16bit_PNG","Grassland_Height_Master_EXR"],
        "grass": {"3d_mesh_in_blend": True, "grass_patch_mask_mean": float(fields["grass_region"].mean())},
        "limitations": ["AO is an approximation, not ray-traced geometry AO.",
                        "The seamless texture repeats; the example 3D blade scatter is a preview layer and should be scattered/varied across large terrains.",
                        "Maps are synthesized into images; Cycles bake operator is not required.",
                        "Visual seam approval requires reviewing the 3x3 preview in the target renderer."]
    }
    (preview/"seam_report.json").write_text(json.dumps(report,indent=2), encoding="utf-8")
    return page

def open_preview_page(page):
    try:
        webbrowser.open(page.resolve().as_uri(), new=2)
        print("[Ground Grassland] Preview opened in your default browser: " + str(page))
    except Exception as exc:
        print("[Ground Grassland] Could not open browser automatically: " + str(exc))
        print("[Ground Grassland] Open this page manually: " + str(page))


def main():
    args = parse_args()
    if bpy.app.version < (4,2,0): raise SystemExit(f"Blender 4.2+ required; found {bpy.app.version_string}")
    if args.resolution == 4096: print("[Ground Grassland] 4K may require several GB of RAM.")
    output = Path(args.output).expanduser().resolve()
    suffix = f"{args.resolution//1024}K"
    folder = output/"Textures"/suffix
    folder.mkdir(parents=True, exist_ok=True)
    success_marker = output/"GENERATION_OK.txt"
    failure_marker = output/"GENERATION_FAILED.txt"
    for marker in (success_marker, failure_marker):
        try: marker.unlink()
        except FileNotFoundError: pass

    started = time.time()
    print("[Ground Grassland] Generator version " + VERSION)
    fields = build_fields(args.resolution, args.seed)
    maps = save_map_set(folder, suffix, fields)

    # Generate a smaller set for lighter browser builds.
    if args.resolution > 1024:
        lower = {k:downsample2(v) for k,v in fields.items()}
        lower_suffix = "1K" if args.resolution == 2048 else "2K"
        save_map_set(output/"Textures"/lower_suffix, lower_suffix, lower)
        del lower

    godot_suffix = "1K" if args.resolution == 1024 else ("2K" if args.resolution == 4096 else "2K")
    write_godot(output, godot_suffix)

    mat = build_material(maps)
    tile_obj, grass_obj, pebble_obj = make_test_tile(mat, fields["grass_region"], args.seed)
    preview_page = write_preview(output, fields, suffix)
    glb_exported = export_grassland_glb(output, [tile_obj, grass_obj, pebble_obj])

    (output/"README_GENERATED.txt").write_text(
        f"Ground Grassland PBR Generator {VERSION}\n"
        f"Resolution: {args.resolution}\n"
        f"Tile: 2 x 2 m\n"
        f"GLB export: {glb_exported}\n"
        "Maps: grass/soil Albedo, OpenGL Normal, Roughness, AO approximation, ORM and 16-bit Height.\n"
        "Review Preview/index.html and Preview/seam_report.json before production use.\n",
        encoding="utf-8")

    if not args.skip_blend_save:
        blend = output/"Blender"/"Ground_Grassland.blend"
        blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(blend))

    success_marker.write_text(
        f"Ground Grassland {VERSION} generated successfully.\n"
        f"Resolution: {args.resolution}\n"
        f"GLB export: {glb_exported}\n",
        encoding="utf-8")
    print(f"[Ground Grassland] Done in {time.time()-started:.1f}s. Output: {output}")

    if not args.no_open_preview:
        open_preview_page(preview_page)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[Ground Grassland] FATAL ERROR: {exc}", file=sys.stderr)
        traceback.print_exc()
        try:
            args = parse_args()
            out = Path(args.output).expanduser().resolve()
            out.mkdir(parents=True, exist_ok=True)
            (out/"GENERATION_FAILED.txt").write_text(
                f"Ground Grassland {VERSION} failed: {exc}\nSee Blender console output for details.\n",
                encoding="utf-8")
        except Exception:
            pass
        raise
