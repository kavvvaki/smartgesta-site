import bpy,sys,bmesh
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];src,out,img=a
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
d=bpy.data.objects['OLED display glass']; notch=bpy.data.objects.get('Display notch')
from mathutils import Matrix
if notch: notch.matrix_world = Matrix.Translation((0,0,68.4)) @ notch.matrix_world   # в исходнике вырез стоит посередине экрана; у 17e он вверху
me=d.data; M=d.matrix_world
vs=[M@v.co for v in me.vertices]
import numpy as np
P=np.array([[v.x,v.y,v.z] for v in vs]); mn,mx=P.min(0),P.max(0); ext=mx-mn
nax=int(np.argmin(ext)); up=int(np.argmax(ext)); side=[i for i in range(3) if i not in (nax,up)][0]
print('ext',ext,'normal axis',nax,'up',up,'side',side)
# which way does the display face? compare with chassis centre
ch=bpy.data.objects['Aluminium chassis']; C=np.array([list(ch.matrix_world@v.co) for v in ch.data.vertices]).mean(0)
face=np.sign(P[:,nax].mean()-C[nax])
upsign=1.0
if notch:
    N=np.array([list(notch.matrix_world@v.co) for v in notch.data.vertices]).mean(0); upsign=np.sign(N[up]-P[:,up].mean())
print('face',face,'upsign',upsign)
bm=bmesh.new(); bm.from_mesh(me); uv=bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        w=np.array(list(M@l.vert.co))
        u=(w[side]-mn[side])/ext[side]; v=(w[up]-mn[up])/ext[up]
        # mirror so image is not flipped when seen from the front
        if face*(1 if (nax,side) in ((2,0),(0,1),(1,2)) else -1)<0: u=1-u
        if upsign<0: v=1-v
        l[uv].uv=(u,v)
bm.to_mesh(me); bm.free()
mat=bpy.data.materials.new('Display'); mat.use_nodes=True; nt=mat.node_tree; b=nt.nodes['Principled BSDF']
t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(img)
nt.links.new(t.outputs['Color'],b.inputs['Base Color']); nt.links.new(t.outputs['Color'],b.inputs['Emission Color'] if 'Emission Color' in b.inputs else b.inputs['Emission'])
b.inputs['Emission Strength'].default_value=1.0; b.inputs['Roughness'].default_value=0.05
me.materials.clear(); me.materials.append(mat)
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_yup=True)
print('OK')
