"""USD/USDZ (распакованный .usdc) → OBJ + MTL с цветом и текстурами (для последующей обработки в Blender).
python3 tools/media/usd2obj.py IN.usdc OUT.obj"""
import os, sys
from pxr import Usd, UsdGeom, UsdShade, Gf
src, out = sys.argv[1:3]
st = Usd.Stage.Open(src); base = os.path.dirname(os.path.abspath(src))
up = UsdGeom.GetStageUpAxis(st)
obj = open(out, "w"); mtl = open(out[:-4] + ".mtl", "w"); obj.write(f"mtllib {os.path.basename(out[:-4])}.mtl\n")
vo = to = 1; mats = {}

def shader_inputs(mat):
    sh = None
    for p in Usd.PrimRange(mat.GetPrim()):
        s = UsdShade.Shader(p)
        if s and s.GetIdAttr().Get() == "UsdPreviewSurface": sh = s; break
    res = {}
    if not sh: return res
    for nm in ("diffuseColor", "metallic", "roughness", "normal", "opacity"):
        i = sh.GetInput(nm)
        if not i: continue
        if i.HasConnectedSource():
            s2 = UsdShade.Shader(i.GetConnectedSources()[0][0].source.GetPrim())
            f = s2.GetInput("file")
            if f and f.Get(): res[nm] = ("tex", os.path.join(base, f.Get().path))
        else:
            res[nm] = ("val", i.Get())
    return res

for p in st.Traverse():
    if not p.IsA(UsdGeom.Mesh): continue
    m = UsdGeom.Mesh(p)
    xf = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    pts = m.GetPointsAttr().Get(); cnt = m.GetFaceVertexCountsAttr().Get(); idx = m.GetFaceVertexIndicesAttr().Get()
    if not pts or not cnt: continue
    pv = UsdGeom.PrimvarsAPI(p); uv = None
    for n in ("st", "st0", "UVMap", "uv"):
        if pv.HasPrimvar(n): uv = pv.GetPrimvar(n); break
    b = UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
    mn = b.GetPrim().GetName() if b else "default"
    if mn not in mats: mats[mn] = shader_inputs(b) if b else {}
    obj.write(f"o {p.GetName()}\nusemtl {mn}\n")
    for q in pts:
        w = xf.Transform(Gf.Vec3d(*q))
        if up == "Z": obj.write(f"v {w[0]} {w[2]} {-w[1]}\n")
        else: obj.write(f"v {w[0]} {w[1]} {w[2]}\n")
    uvi = None
    if uv:
        vals = uv.ComputeFlattened(); interp = uv.GetInterpolation()
        for t in vals: obj.write(f"vt {t[0]} {t[1]}\n")
        uvi = interp
    k = 0
    for c in cnt:
        f = []
        for j in range(c):
            vi = idx[k + j] + vo
            if uvi == "faceVarying": f.append(f"{vi}/{k + j + to}")
            elif uvi in ("vertex", "varying"): f.append(f"{vi}/{idx[k + j] + to}")
            else: f.append(str(vi))
        obj.write("f " + " ".join(f) + "\n"); k += c
    vo += len(pts)
    if uv: to += len(uv.ComputeFlattened())
for mn, d in mats.items():
    mtl.write(f"newmtl {mn}\n")
    dc = d.get("diffuseColor")
    if dc and dc[0] == "val" and dc[1] is not None: mtl.write("Kd %f %f %f\n" % tuple(dc[1]))
    elif dc and dc[0] == "tex": mtl.write(f"Kd 1 1 1\nmap_Kd {dc[1]}\n")
    for nm, key in (("metallic", "Pm"), ("roughness", "Pr")):
        v = d.get(nm)
        if v and v[0] == "val" and v[1] is not None: mtl.write(f"{key} {float(v[1])}\n")
        elif v and v[0] == "tex": mtl.write(f"map_{key} {v[1]}\n")
    op = d.get("opacity")
    if op and op[0] == "val" and op[1] is not None and float(op[1]) < 1: mtl.write(f"d {float(op[1])}\n")
    if d.get("normal", ("", ""))[0] == "tex": mtl.write(f"norm {d['normal'][1]}\n")
print("meshes ok, materials", len(mats))
