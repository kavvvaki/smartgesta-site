import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:];src,out=a[0],a[1];texdir=a[2] if len(a)>2 else ''
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
for o in list(bpy.data.objects):
    if o.type in ('CAMERA','LIGHT'): bpy.data.objects.remove(o,do_unlink=True)
files={}
for dp,_,fs in os.walk(texdir or os.path.dirname(src)):
    for f in fs: files[f.lower()]=os.path.join(dp,f)
for im in bpy.data.images:
    if im.source!='FILE' or im.packed_file: continue
    if os.path.exists(bpy.path.abspath(im.filepath)): continue
    n=os.path.basename(im.filepath).lower()
    cands=[n,n.replace(' ','_'),n.replace('normalgl','normaldx'),os.path.splitext(n)[0]+'.jpeg',os.path.splitext(n)[0]+'.png']
    hit=next((files[c] for c in cands if c in files),None)
    print('IMG',n,'->',hit)
    if hit: im.filepath=hit; im.reload()
for m in bpy.data.materials:
    print('MAT',m.name,[ (n.type, getattr(getattr(n,'image',None),'name',None)) for n in (m.node_tree.nodes if m.use_nodes else [])][:6], m.blend_method)
LINK=dict(x.split(':') for x in (a[4].split(';') if len(a)>4 else []) if x)
for mn,fn in LINK.items():
    m=bpy.data.materials.get(mn)
    if not m: continue
    nt=m.node_tree; b=nt.nodes.get('Principled BSDF'); t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(fn)
    nt.links.new(t.outputs['Color'],b.inputs['Base Color']); nt.links.new(t.outputs['Color'],b.inputs['Emission Color'] if 'Emission Color' in b.inputs else b.inputs['Emission']); b.inputs['Emission Strength'].default_value=1.0
    print('LINK',mn,fn)
GLASS=[x for x in (a[3].split(',') if len(a)>3 else []) if x]
for m in bpy.data.materials:
    if m.name in GLASS:
        b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Alpha'].default_value=0.08; b.inputs['Roughness'].default_value=0.02
        m.blend_method='BLEND'; print('GLASS',m.name)
for o in bpy.data.objects:
    if o.type=='MESH':
        for ca in list(o.data.color_attributes): o.data.color_attributes.remove(ca)
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_yup=True,export_cameras=False,export_lights=False)
