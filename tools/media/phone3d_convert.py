"""Blender (без окна): 3D-модель телефона любого формата → чистый GLB (стоит вертикально, по центру, без лишних объектов)
и две проверочные картинки (спереди и сбоку).
blender -b -P tools/media/phone3d_convert.py -- IN OUT.glb PREVIEW_PREFIX"""
import bpy, sys, os, math
import numpy as np
from mathutils import Matrix, Vector

_a = sys.argv[sys.argv.index("--") + 1:]
src, out, prev = _a[:3]; OV = _a[3] if len(_a) > 3 else ""   # ручные поправки после просмотра: fb — развернуть, ud — перевернуть
ext = os.path.splitext(src)[1].lower()
if ext == ".blend":
    bpy.ops.wm.open_mainfile(filepath=src)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=src)
    elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=src)
    elif ext == ".obj": bpy.ops.wm.obj_import(filepath=src)
    elif ext == ".dae": bpy.ops.wm.collada_import(filepath=src)
    elif ext in (".usdz", ".usd", ".usdc", ".usda"): bpy.ops.wm.usd_import(filepath=src)
    else: raise SystemExit("format " + ext)

scn = bpy.context.scene
root = os.path.dirname(os.path.abspath(src))
while os.path.basename(root) in ("source", "ex", "model"): root = os.path.dirname(root)
files = {}
for dp, _, fs in os.walk(root):
    for f in fs: files.setdefault(f.lower(), os.path.join(dp, f))
for im in bpy.data.images:                       # текстуры, которые лежат в другой папке архива
    if im.source != "FILE" or im.packed_file: continue
    if im.has_data and im.size[0] > 0: continue
    f = files.get(os.path.basename(im.filepath.replace("\\", "/")).lower())
    if f:
        im.filepath = f
        try: im.reload()
        except Exception: pass
SCREEN = ("screen", "display", "wallpaper", "glass", "lcd", "oled")
for mat in bpy.data.materials:                   # картинки, которых нет в архиве: убираем, экран делаем тёмным
    if not mat.use_nodes: continue
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type == "TEX_IMAGE" and n.image is not None and not (n.image.has_data or (n.image.size[0] > 0)):
            try: n.image.reload()
            except Exception: pass
            if n.image.size[0] == 0:
                nt.nodes.remove(n)
                if any(w in mat.name.lower() for w in SCREEN):
                    for b in nt.nodes:
                        if b.type == "BSDF_PRINCIPLED": b.inputs["Base Color"].default_value = (0.01, 0.012, 0.018, 1)
def tex_for(mn, kinds):
    base = mn.lower().split(".")[0]
    for k in kinds:
        for ext in (".png", ".jpeg", ".jpg"):
            f = files.get(f"{base}_{k}{ext}")
            if f: return f
    return None
for mat in bpy.data.materials:                   # модели без ссылок на текстуры (DAE): подключаем по имени материала
    if not mat.use_nodes: continue
    nt = mat.node_tree
    if any(n.type == "TEX_IMAGE" for n in nt.nodes): continue
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bs: continue
    for kinds, inp, col in ((("albedo", "basecolor", "base_color", "diffuse", "color"), "Base Color", True),
                            (("metallic", "metalness"), "Metallic", False), (("roughness",), "Roughness", False)):
        f = tex_for(mat.name, kinds)
        if not f: continue
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f)
        if not col: t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(t.outputs["Color"], bs.inputs[inp])
    f = tex_for(mat.name, ("normal",))
    if f:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f); t.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
KEEPT = ("lens", "camera", "flash", "screen", "display", "lcd", "oled", "cover", "glass", "lidar")
BODY = ("body", "back", "frame", "housing", "case", "rear")
for mat in bpy.data.materials:                   # «стеклянный» корпус насквозь не просвечивает: делаем непрозрачным (кроме линз и экрана)
    nm_ = mat.name.lower()
    if not mat.use_nodes or (any(w in nm_ for w in KEEPT) and not any(w in nm_ for w in BODY)): continue
    bs = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bs: continue
    a = bs.inputs.get("Alpha"); tr = bs.inputs.get("Transmission Weight") or bs.inputs.get("Transmission")
    see = (a is not None and not a.is_linked and a.default_value < 0.95) or (tr is not None and not tr.is_linked and tr.default_value > 0.3) \
          or getattr(mat, "blend_method", "OPAQUE") != "OPAQUE"
    if not see: continue
    if a is not None:
        for l in list(a.links): mat.node_tree.links.remove(l)
        a.default_value = 1.0
    if tr is not None and not tr.is_linked: tr.default_value = 0.0
    try: mat.blend_method = "OPAQUE"
    except Exception: pass
for mat in bpy.data.materials: mat.use_backface_culling = False     # двусторонние (иначе части корпуса пропадают)
for o in bpy.data.objects: o.hide_render = False
# только сцена с телефоном: убираем камеры, свет, пол/фон
BAD = ("floor", "ground", "background", "backdrop", "studio", "cyclorama", "shadowcatcher", "shadow_plane", "shadow plane")   # не «camera»/«light»: так называются блок камер и вспышка
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT") or (o.type == "MESH" and any(b in o.name.lower() for b in BAD)):
        bpy.data.objects.remove(o, do_unlink=True)
meshes = [o for o in scn.objects if o.type == "MESH" and o.visible_get()]
for o in list(scn.objects):
    if o.type == "MESH" and not o.visible_get(): bpy.data.objects.remove(o, do_unlink=True)

def wverts(o):
    m = o.matrix_world; d = o.data
    a = np.empty(len(d.vertices) * 3); d.vertices.foreach_get("co", a); a = a.reshape(-1, 3)
    if not len(a): return a
    M = np.array(m); return a @ M[:3, :3].T + M[:3, 3]

# огромный плоский объект (подставка/фон) — убрать
allv = [wverts(o) for o in meshes]
sizes = [np.ptp(v, axis=0) if len(v) else np.zeros(3) for v in allv]
if len(meshes) > 1:
    med = np.median([s.max() for s in sizes])
    for o, s in zip(list(meshes), sizes):
        if s.max() > 3.5 * med and np.sort(s)[0] < 0.02 * s.max():
            bpy.data.objects.remove(o, do_unlink=True); meshes.remove(o)

V = np.concatenate([wverts(o) for o in meshes])
ctr = V.mean(0)
P = V[np.random.default_rng(0).choice(len(V), min(len(V), 60000), replace=False)] - ctr
def orient(P):
    w, E = np.linalg.eigh(np.cov(P.T)); n = E[:, np.argmin(w)]             # нормаль к плоскости телефона (самая тонкая ось)
    u = E[:, np.argmax(w)]; v = np.cross(n, u)
    uv = np.stack([P @ u, P @ v], 1).astype(np.float32)
    import cv2
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(uv)                         # поворот в плоскости по описанному прямоугольнику
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    e1 = ca * u + sa * v; e2 = -sa * u + ca * v
    if rw > rh: L, Sx = e1, e2
    else: L, Sx = e2, e1
    R = np.stack([Sx, n, L])
    if np.linalg.det(R) < 0: R[0] *= -1
    return R
R = orient(P); Q = P @ R.T
# два телефона рядом (спереди+сзади) — оставляем один
if np.ptp(Q[:, 0]) > 0.75 * np.ptp(Q[:, 2]) and len(meshes) > 1:
    keep = []
    for o in list(meshes):
        c = (wverts(o).mean(0) - ctr) @ R[0]
        if c > 0: bpy.data.objects.remove(o, do_unlink=True); meshes.remove(o)
    V = np.concatenate([wverts(o) for o in meshes]); ctr = V.mean(0)
    P = V[np.random.default_rng(0).choice(len(V), min(len(V), 60000), replace=False)] - ctr; Q = P @ R.T
# блок камер выступает со спинки: спинку — на +Y (экран к зрителю), камеры — вверх
def ext_area(Q, sign):
    y = Q[:, 1] * sign; t = y.max() - 0.06 * np.ptp(Q[:, 1]); E_ = Q[y >= t]
    return (np.ptp(E_[:, 0]) * np.ptp(E_[:, 2])) if len(E_) > 2 else 0.0, E_
# спинка: у крайней плоскости маленькая площадь (выступает только блок камер); экран — плоский на всю площадь
ap, Ep = ext_area(Q, 1); an, En = ext_area(Q, -1)
if ap > an: R[1] *= -1; R[0] *= -1; Q = P @ R.T; ap, Ep = ext_area(Q, 1)
if len(Ep) and Ep[:, 2].mean() < 0: R[2] *= -1; R[0] *= -1; Q = P @ R.T
if 'fb' in OV: R[1] *= -1; R[0] *= -1; Q = P @ R.T
if 'ud' in OV: R[2] *= -1; R[0] *= -1; Q = P @ R.T
lo, hi = Q.min(0), Q.max(0); mid = (lo + hi) / 2
dim = np.sort(hi - lo); order = [0, 1, 2]
s = 1.0 / (hi[2] - lo[2])
M3 = Matrix([list(r * s) for r in R])
T = Matrix.Translation(Vector(-mid * s)) @ M3.to_4x4() @ Matrix.Translation(Vector(-ctr))
roots = [o for o in scn.objects if o.parent is None]
for o in roots: o.matrix_world = T @ o.matrix_world
bpy.context.view_layer.update()

# экран обычно чёрный/тёмный и с другой стороны от камер; разворачиваем так, чтобы «лицо» с самым большим плоским
# прямоугольником смотрело на −Y (в glTF это +Z, к зрителю). Проверка: средняя Y вершин с нормалями ±Y.
def facing():
    ys = []
    for o in meshes:
        d = o.data; m = o.matrix_world
        for p in d.polygons:
            n = (m.to_3x3() @ p.normal)
            if abs(n.y) > 0.95: ys.append((n.y, p.area))
    if not ys: return 0
    a = np.array(ys); return float((np.sign(a[:, 0]) * a[:, 1]).sum())
try: bpy.ops.object.select_all(action="DESELECT")
except RuntimeError:
    for _o in bpy.context.view_layer.objects: _o.select_set(False)

bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True, export_yup=True, export_cameras=False,
                          export_lights=False, use_visible=True)

# проверочные картинки
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = 1.15
co = bpy.data.objects.new("c", cam); scn.collection.objects.link(co); scn.camera = co
scn.render.engine = "BLENDER_WORKBENCH"; scn.display.shading.color_type = "TEXTURE"; scn.display.shading.light = "STUDIO"
scn.render.resolution_x = 360; scn.render.resolution_y = 420; scn.render.film_transparent = True
for nm, loc, rot in (("front", (0, -3, 0), (math.pi / 2, 0, 0)), ("back", (0, 3, 0), (math.pi / 2, 0, math.pi)),
                     ("side", (3, 0, 0), (math.pi / 2, 0, math.pi / 2))):
    co.location = loc; co.rotation_euler = rot
    scn.render.filepath = f"{prev}-{nm}.png"; bpy.ops.render.render(write_still=True)
print("OK", out, "dims", [round(float(x), 4) for x in dim])
