"""Build editable meshes, bevels and camera animation in Blender, then publish the evaluated geometry.
Run: blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P pipeline/assemble.py
"""
import bpy,sys,os,math,json,numpy as np
from mathutils import Matrix,Vector
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lift_model as model
from workshop import FINISH
from book import DATA,ROOT
DEV='--dev' in sys.argv
def srgb(key):
    return np.asarray(list(bytes.fromhex(FINISH[key][0])),dtype=np.float32)/255.
def linear(c):
    x=np.array(c)
    return np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4).tolist()
def mat(key,picture):
    _,metal,rough,role=FINISH[key]
    m=bpy.data.materials.new('Lift / '+key);m.use_nodes=True
    base=linear(srgb(key))+[1.]
    m.diffuse_color=tuple(base)
    m.metallic=metal
    m.roughness=rough
    nodes=m.node_tree.nodes
    bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=base
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    m['surface_id']=role;m['finish']=key
    if role in (1,2,3,4):
        photo=nodes.new('ShaderNodeTexImage');photo.image=picture
        photo.label='Surveyed film panels';photo.location=(-470,260)
        m.node_tree.links.new(photo.outputs['Color'],bs.inputs['Base Color'])
    if role in (5,6):
        bs.inputs['Emission Color'].default_value=base
        bs.inputs['Emission Strength'].default_value=.23 if role==5 else 1.
    return m

def read_evaluated(obj):
    mesh=obj.data
    mesh.calc_loop_triangles()
    n=len(mesh.loop_triangles)
    co=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',co.ravel())
    tris=np.empty((n,3),np.int32);mesh.loop_triangles.foreach_get('vertices',tris.ravel())
    loops=np.empty((n,3),np.int32);mesh.loop_triangles.foreach_get('loops',loops.ravel())
    normal=np.empty((len(mesh.loops),3),np.float32);mesh.corner_normals.foreach_get('vector',normal.ravel())
    uv=np.empty((len(mesh.loops),2),np.float32);mesh.uv_layers[0].data.foreach_get('uv',uv.ravel())
    uv[:,1]=1-uv[:,1]
    material=np.empty(n,np.int32);mesh.loop_triangles.foreach_get('material_index',material)
    table=[]
    for m in mesh.materials:table.append([*srgb(m['finish']),m['surface_id']])
    v=np.empty((n,3,12),'f');v[:,:,:3]=co[tris];v[:,:,3:6]=normal[loops]
    v[:,:,6:10]=np.asarray(table)[material,None,:];v[:,:,10:]=uv[loops]
    cross=np.cross(v[:,1,:3]-v[:,0,:3],v[:,2,:3]-v[:,0,:3])
    mask=np.linalg.norm(cross,axis=1)>1.e-8
    assert np.isfinite(v).all()
    return v[mask].reshape(-1,12)
def keycam(scene,root):
    doc=json.loads((ROOT/'evidence/cam10.json').read_text('utf8'))
    canvas=bpy.data.cameras.new('35 mm gate');canvas.sensor_fit='HORIZONTAL';canvas.sensor_width=36.
    canvas.clip_start=.05;canvas.clip_end=25000.
    o=bpy.data.objects.new('01   Film camera | 19m28s13 – 19m31s22',canvas)
    root.objects.link(o);scene.camera=o;o.rotation_mode='QUATERNION'
    for i,(n,pars) in enumerate(doc['frames'].items(),1):
        az,el,roll=np.radians(pars[:3]);D,h,v,f=pars[3:]
        d=np.array([-math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)])
        r=np.array([math.cos(az),math.sin(az),0])
        u=np.cross(r,d)
        r,u=r*math.cos(roll)+u*math.sin(roll),u*math.cos(roll)-r*math.sin(roll)
        e=-D*(d+(h-960)*r/(f*1.92)-(v-402)*u/(f*1.92))
        o.location=e.tolist()
        o.rotation_quaternion=Matrix(np.stack([r,u,-d],1).tolist()).to_quaternion()
        canvas.lens=f*36./1000.
        for k in ('location','rotation_quaternion'):o.keyframe_insert(k,frame=i)
        canvas.keyframe_insert('lens',frame=i)
        if int(n) in (28045,28052,28068,28077,28085,28099,28119,28126):
            scene.timeline_markers.new(f'Film {n}',frame=i)
    scene.frame_start=1;scene.frame_end=len(doc['frames']);scene.frame_set(75)
    scene.render.fps=24
    scene.render.resolution_x=1920;scene.render.resolution_y=692;scene.render.resolution_percentage=100
def setup(scene,number):
    scene.name='RUHUA   •   SEV-'+number
    scene.unit_settings.system='METRIC'
    scene.render.engine='CYCLES'
    scene.cycles.samples=24;scene.cycles.use_denoising=True
    scene.view_settings.view_transform='AgX'
    w=bpy.data.worlds.new('Coastal daylight');scene.world=w;w.use_nodes=True
    sky=w.node_tree.nodes.get('Background')
    sky.inputs[0].default_value=(.51,.67,.79,1);sky.inputs[1].default_value=.58
    coll=bpy.data.collections.new('CAMERA + DAYLIGHT');scene.collection.children.link(coll)
    for name,position,power,spec in [('Sun',(-35,-69,47),4.55,(1.,.939,.836)),('Edge',(37,33,26),2.72,(.776,.889,1.))]:
        sun=bpy.data.lights.new(name,'SUN');sun.color=spec;sun.energy=power;sun.angle=.156
        o=bpy.data.objects.new(name,sun);coll.objects.link(o);o.location=position;o.rotation_euler=(-Vector(position)).to_track_quat('-Z','Y').to_euler()
    if number=='07':keycam(scene,coll)
    else:
        lens=bpy.data.cameras.new('Loading dock');lens.lens=41
        o=bpy.data.objects.new('Inspection camera',lens);coll.objects.link(o);scene.camera=o
        o.location=(-28,-67,12);o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
        scene.render.resolution_x=1920;scene.render.resolution_y=840;scene.render.resolution_percentage=100
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.shading.type='MATERIAL';sp.overlay.show_overlays=False
                sp.region_3d.view_distance=63
                sp.region_3d.view_location=(0,0,0)
                sp.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion() if number=='02' else scene.camera.rotation_quaternion.copy()
                sp.region_3d.view_perspective='PERSP'
                sp.clip_start=.05;sp.clip_end=25000.
def build(n):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    asset=model.make(n)
    pic=bpy.data.images.load(str(DATA/'lift_book.png'))
    pic.name='SEV   /   Surveyed surfaces';pic.pack()
    mats={k:mat(k,pic) for k in FINISH}
    coll=bpy.data.collections.new('SEV-'+n+' | 1 unit = 1 m')
    scene.collection.children.link(coll)
    objects=[];root=bpy.data.objects.new('SEV-'+n,None);coll.objects.link(root)
    root['reference']='Check all exposed faces against evidence/lift07.json. Obscured regions are inferred.'
    root['reference_id']=n
    by_part={}
    for name,(bevel,vertices,faces,material,uv,_) in asset.groups.items():
        if not faces:continue
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(vertices,[],faces)
        lookup=list(dict.fromkeys(material))
        for k in lookup:mesh.materials.append(mats[k])
        ix=np.asarray([lookup.index(k) for k in material],dtype='i')
        mesh.polygons.foreach_set('material_index',ix)
        layer=mesh.uv_layers.new(name='Survey UV')
        layer.data.foreach_set('uv',np.asarray(uv,'f').ravel())
        mesh.update()
        ob=bpy.data.objects.new(name,mesh);coll.objects.link(ob);ob.parent=root
        if bevel>0:
            mod=ob.modifiers.new('Manufactured edge','BEVEL')
            mod.width=bevel;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.54
            mod.harden_normals=True
            mod.use_clamp_overlap=True
        objects.append(ob)
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    rows=[];begin=0
    for o in objects:
        arr=read_evaluated(o.evaluated_get(deps));rows.append(arr)
        by_part[o.name]=(begin,len(arr));begin+=len(arr)
    mesh=np.vstack(rows)
    print('EVALUATED',n,len(mesh)//3,'triangles',mesh[:,:3].min(0),mesh[:,:3].max(0),flush=True)
    np.savez_compressed(DATA/f'car{n}.npz',verts=mesh)
    (DATA/f'car{n}.json').write_text(json.dumps(by_part,indent=1,ensure_ascii=False),'utf8')
    setup(scene,n)
    if DEV:return
    for o in bpy.context.selected_objects:o.select_set(False)
    for o in objects+[root]:o.select_set(True)
    bpy.context.view_layer.objects.active=root
    result=bpy.ops.export_scene.gltf(filepath=str(DATA/f'SEV-{n}.glb'),export_format='GLB',use_selection=True,
        export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_cameras=False,
        export_animations=False,export_yup=True,export_extras=True,export_image_format='AUTO')
    assert 'FINISHED' in result
    for o in objects:o.select_set(False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(DATA/f'SEV-{n}.blend'),compress=True)
if __name__=='__main__':
    build('07')
    if '--one' not in sys.argv:build('02')
