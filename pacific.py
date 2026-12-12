import os, math, random, gzip, pickle
import bpy
import bmesh
import numpy as np
from PIL import Image
from geography import layers,parts
import city as base
from mathutils import Vector
from math import sin, cos, pi

bpy.ops.wm.open_mainfile(filepath=os.path.abspath('San Francisco - Golden Hour.blend'))
scene=bpy.context.scene
base.scene=scene
base.materials=list(bpy.data.objects['Golden Gate • suspension & traffic'].data.materials)
random.seed(3700)
extra=base.collection('09   /   Pacific • fine details')
images={}
def image(name):
    if name not in images:
        asset=bpy.data.images.load(os.path.abspath(name));asset.pack();images[name]=asset
    return images[name]

def node(tree,kind,left,top):
    result=tree.nodes.new('ShaderNode'+kind);result.location=(left,top);return result

def vector(tree,operation,source,value,left,top):
    result=node(tree,'VectorMath',left,top);result.operation=operation
    tree.links.new(source,result.inputs[0]);result.inputs[1].default_value=value;return result.outputs[0]

def texture(tree,file,uv,left,top):
    sampler=node(tree,'TexImage',left,top);sampler.image=image(file)
    tree.links.new(uv,sampler.inputs[0]);return sampler.outputs[0]

def surface(material):
    tree=material.node_tree;tree.nodes.clear()
    shader=node(tree,'BsdfPrincipled',300,0);output=node(tree,'OutputMaterial',620,0)
    tree.links.new(shader.outputs[0],output.inputs[0]);shader.inputs[0].default_value=material.diffuse_color
    return tree,shader

def panes(material,style):
    tree,shader=surface(material);link=tree.links.new
    geom=node(tree,'NewGeometry',-1350,200)
    tangent=vector(tree,'CROSS_PRODUCT',geom.outputs['True Normal'],(0,0,1),-1120,420)
    dot=node(tree,'VectorMath',-905,390);dot.operation='DOT_PRODUCT';link(tangent,dot.inputs[0]);link(geom.outputs[0],dot.inputs[1])
    height=node(tree,'SeparateXYZ',-905,0);link(geom.outputs[0],height.inputs[0])
    coords=node(tree,'CombineXYZ',-690,230);link(dot.outputs[1],coords.inputs[0]);link(height.outputs[2],coords.inputs[1])
    scale=vector(tree,'MULTIPLY',coords.outputs[0],(1/random.uniform(76,110),1/(32*[3.85,3.65,3.55,3.15][style]),1),-480,250)
    uv=vector(tree,'ADD',scale,(random.random(),random.random(),0),-275,270)
    diffuse=texture(tree,f'panes-{style}.png',uv,-50,390)
    glow=texture(tree,f'lamps-{style}.png',uv,-50,-85)
    tint=vector(tree,'MULTIPLY',diffuse,tuple(.49+channel*1.24 for channel in material.diffuse_color[:3]),55,680)
    link(tint,shader.inputs[0]);link(glow,shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value=[1.18,1.58,.93,.66][style]
    shader.inputs['Metallic'].default_value=[.54,.45,.14,.04][style]
    shader.inputs['Roughness'].default_value=[.17,.21,.41,.57][style]
    if style<2:
        shader.inputs['Coat Weight'].default_value=.36;shader.inputs['Coat Roughness'].default_value=.12

def aerial(material):
    tree,shader=surface(material);link=tree.links.new
    geom=node(tree,'NewGeometry',-1050,50)
    scale=vector(tree,'MULTIPLY',geom.outputs[0],(1/(9*base.span),1/(8*base.span),0),-820,100)
    uv=vector(tree,'ADD',scale,(.5,.5,0),-590,100)
    photo=texture(tree,'Peninsula.jpg',uv,-340,100)
    mix=node(tree,'MixRGB',0,200);mix.inputs[0].default_value=.29 if material.name.startswith('Roof') else .02
    mix.inputs[2].default_value=material.diffuse_color;link(photo,mix.inputs[1]);link(mix.outputs[0],shader.inputs[0]);shader.inputs['Roughness'].default_value=.85

def sea(material):
    tree,shader=surface(material);link=tree.links.new
    shader.inputs[0].default_value=base.color('114957');shader.inputs['Roughness'].default_value=.155
    shader.inputs['Metallic'].default_value=.32;shader.inputs['IOR'].default_value=1.34
    geom=node(tree,'NewGeometry',-1100,0);normal=None
    for index,(scales,depth,strength) in enumerate([((.013,.033,.012),3.5,.74),((.23,.074,.15),.86,.61),((1.4,3.6,1),.065,.33)]):
        level=600-index*520
        uv=vector(tree,'MULTIPLY',geom.outputs[0],scales,-890,level)
        noise=node(tree,'TexNoise',-660,level);noise.inputs['Scale'].default_value=1;noise.inputs['Detail'].default_value=4;noise.inputs['Distortion'].default_value=.22;link(uv,noise.inputs[0])
        bump=node(tree,'Bump',-400+index*220,level);bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=depth;link(noise.outputs[0],bump.inputs['Height'])
        if normal is not None:link(normal,bump.inputs['Normal'])
        normal=bump.outputs[0]
    link(normal,shader.inputs['Normal'])

def atmosphere():
    tree=scene.world.node_tree;tree.nodes.clear();link=tree.links.new
    coords=node(tree,'TexCoord',-1220,300);rotate=node(tree,'Mapping',-980,300);rotate.inputs['Rotation'].default_value=(0,0,2.33);link(coords.outputs['Generated'],rotate.inputs[0])
    sky=node(tree,'TexEnvironment',-725,300);sky.image=image('sky.hdr');link(rotate.outputs[0],sky.inputs[0])
    skycolor=vector(tree,'MINIMUM',sky.outputs[0],(3.6,3.6,3.6),-395,300)
    tint=vector(tree,'MULTIPLY',skycolor,(.63,.84,1.12),-160,300)
    background=node(tree,'Background',80,300);background.inputs[1].default_value=.44;link(tint,background.inputs[0]);link(background.outputs[0],node(tree,'OutputWorld',360,300).inputs[0])
    sun=bpy.data.objects['Late sun'];sun.data.energy=3.4;sun.data.color=(1,.52,.25);sun.data.angle=.018;sun.rotation_euler=Vector((.94,-.35,-.23)).to_track_quat('-Z','Y').to_euler()
    scene.world.mist_settings.start=120;scene.world.mist_settings.depth=12500
    tree=scene.node_tree
    for item in tree.nodes:
        if item.type=='MATH':item.inputs[1].default_value=.48
        if item.type=='MIX_RGB':mix=item;item.inputs[2].default_value=(.16,.23,.34,1)
        if item.type=='COMPOSITE':output=item
    glow=tree.nodes.new('CompositorNodeGlare');glow.glare_type='FOG_GLOW';glow.quality='HIGH';glow.threshold=1.1;glow.size=7;glow.mix=-.68;glow.location=(680,200);output.location=(940,200)
    tree.links.new(mix.outputs[0],glow.inputs[0]);tree.links.new(glow.outputs[0],output.inputs[0]);scene.view_settings.exposure=.45

def luminous(name,hexcode,strength):
    index=base.mat(name,hexcode);material=base.materials[index];shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Emission Color'].default_value=base.color(hexcode);shader.inputs['Emission Strength'].default_value=strength
    return index

def rooftops():
    metal=base.mat('Mechanical • zinc','939b9d');vent=base.mat('Cooling fan • interior','202c30');paint=base.mat('Parapet cap','d7d0c2')
    for col,row,records in pickle.load(gzip.open('blocks.gz')):
        if not (2619<=col<=2622 and 6330<=row<=6333):continue
        batch=base.Batch()
        for points,height,low in records:
            if not 15<height<249 or low or len(points)>20:continue
            east,north=[sum(axis)/len(axis) for axis in zip(*points)]
            if math.dist((east,north),(4318,2755))<45:continue
            top=base.altitude(east,north)+height
            distance=min(math.dist(point,(east,north)) for point in points)
            if distance<7:continue
            if height>34:
                for first,last in zip(points,points[1:]+points[:1]):
                    if math.dist(first,last)>2:batch.beam((*first,top+.69),(*last,top+.69),.19,paint,4)
            radius=min(6.8,distance*.46)
            for side in (-1,1):
                center=east+side*radius
                batch.box(center,north,top,2.6,5,1.39,metal)
                for sign in [-1,1]:
                    hub=(center,north+sign*1.15)
                    batch.extrude(base.ring(*hub,.97,10),top+1.39,top+1.64,metal,vent)
                    batch.beam((*hub,top+1.64),(*hub,top+1.76),.21,paint)
                batch.beam((center,north+2.5,top+.47),(center,north+radius,top+.47),.21,metal,6)
            if height>80:
                batch.beam((east,north+radius,top),(east,north+radius,top+9),.14,paint)
                batch.beam((east,north+radius,top+9),(east,north+radius,top+9.53),.21,beacon)
        batch.finish(f'Mechanical plants • {col} / {row}',extra)

def span_detail():
    rubber=base.mat('Tyres','11171a');glass=base.mat('Windshields','253849',.15)
    oxide=base.mat('Tower • oxide seams','862f1c',.52);highlight=base.mat('Tower • vermilion edging','ed532c',.44)
    colors=[base.mat('Coachwork '+tone,tone,.28) for tone in ['deded7','a5b0b8','4b5964','203049','982818','45474b','ebe9de']]
    for name,start,end,deck,cores,peak,paint in [('Golden Gate',(-3045,4260),(-3254,6441),75,[562,1848],227,base.red),('Bay Bridge',(4804,1998),(6411,3897),67,[323,1027,1460,2164],160,base.steel)]:
        original=next(obj for obj in scene.objects if obj.name.startswith(name+' •'))
        edit=bmesh.new();edit.from_mesh(original.data)
        old={vertex for face in edit.faces if all(abs(vertex.co.z-deck-1.4)<.01 for vertex in face.verts) for vertex in face.verts}
        old.update({edge.other_vert(vertex) for vertex in old for edge in vertex.link_edges})
        bmesh.ops.delete(edit,geom=list(old),context='VERTS');edit.to_mesh(original.data);edit.free()
        batch=base.Batch();length=math.dist(start,end);east=(end[0]-start[0])/length;north=(end[1]-start[1])/length
        def point(offset,side,height):return (start[0]+east*offset-north*side,start[1]+north*offset+east*side,height)
        for sign in [-1,1]:
            for offset in range(2,int(length),32):
                batch.beam(point(offset,sign*12.8,deck),point(offset,sign*12.8,deck+8),.115,paint)
                batch.beam(point(offset,sign*12.8,deck+8),point(offset,sign*10.4,deck+8.55),.13,paint)
                batch.beam(point(offset,sign*10.4,deck+8.55),point(offset,sign*9.2,deck+8.55),.28,amber)
            for offset in range(1,int(length),4):batch.beam(point(offset,sign*14,deck),point(offset,sign*14,deck+1.54),.085,paint,4)
            for height in [.53,1.1,1.58]:batch.beam(point(0,sign*14,deck+height),point(length,sign*14,deck+height),.083,paint,4)
            for offset in range(0,int(length),11):
                for lane in [4,8]:batch.beam(point(offset,lane*sign,deck+.04),point(offset+4,lane*sign,deck+.04),.098,base.white,4)
            for center in cores:
                if name=='Golden Gate':
                    for height in [deck-9,deck+32,*np.linspace(deck+60,peak-4,4)]:
                        for face in [-4.1,4.1]:
                            for level in [-4.8,-.2]:batch.beam(point(center+face,-12,height+level),point(center+face,12,height+level),.17,highlight,4)
                            for index in range(-10,11,2):batch.beam(point(center+face,index,height-4.8),point(center+face,index,height-.2),.105,oxide,4)
                        for step in range(5):
                            across=sign*(10.4+step*.34)
                            batch.beam(point(center-4.03,across,height-5.1),point(center-4.03,across,height-5.6-step*.45),.29,paint,4)
                for level in range(4):
                    bottom=10+(peak-10)*level/4;top=bottom+(peak-10)/4
                    for across in [-1,1]:
                        if name=='Golden Gate':
                            for rib in range(-5+level,6-level):
                                side=sign*(16+4.52-level*.5)
                                batch.beam(point(center+rib,side,bottom),point(center+rib,side,top),.105,oxide,4)
                            for step in range(1,36):
                                height=bottom+(top-bottom)*step/36
                                batch.beam(point(center+across*(7-level),sign*16-2.8,height),point(center+across*(7-level+.12),sign*16-2.8,height),.096,highlight,5)
                        for rib in [-2,0,2]:
                            side=sign*16+rib
                            batch.beam(point(center+across*(7-level),side,bottom),point(center+across*(7-level),side,top),.36,paint,4)
                    for offset in range(1,7):
                        height=bottom+offset*(top-bottom)/7
                        batch.beam(point(center-7+level,sign*16-4.5+level*.5,height),point(center+7-level,sign*16-4.5+level*.5,height),.15,paint,4)
                batch.beam(point(center,sign*16,peak),point(center,sign*16,peak+1.4),.51,beacon)
            for lane in [2,6,10]:
                side=sign*lane
                for offset in range(14,int(length)-15,random.randint(21,34)):
                    position=offset+random.random()*12;shade=random.choice(colors);suv=random.random()<.34
                    def local(along,across,height):return point(position-along*sign,side+across*sign,deck+height)
                    def panel(front,rear,width,bottom,top,tint,taper=1):
                        outline=[(front-.24,-width),(front,-width+.21),(front,width-.21),(front-.24,width),(rear+.2,width),(rear,width-.2),(rear,-width+.2),(rear+.2,-width)]
                        batch.extrude([local(along,across,0)[:2] for along,across in outline],deck+bottom,deck+top,tint,tint,taper)
                    panel(2.3,-2.32,.94,.24,.92,shade,.98);panel(1.37,-2 if suv else -1.68,.88,.92,1.65 if suv else 1.44,glass,.76)
                    panel(1.01,-1.53 if suv else -1.32,.68,1.64 if suv else 1.43,1.72 if suv else 1.51,shade)
                    for edge in [-1,1]:
                        batch.beam(local(2.26,edge*.54,.69),local(2.26,edge*.82,.69),.127,warm,6)
                        batch.beam(local(-2.31,edge*.56,.68),local(-2.31,edge*.83,.68),.123,beacon,6)
                        batch.beam(local(-.26,edge*.88,.9),local(-.26,edge*.68,1.53 if suv else 1.43),.053,shade,4)
                        for axle in [-1.46,1.46]:
                            batch.beam(local(axle,edge*.72,.345),local(axle,edge*.98,.345),.345,rubber,10)
                            batch.beam(local(axle,edge*.98,.345),local(axle,edge*.995,.345),.19,base.steel,8)
        batch.finish(name+' • railings, lamps & tower ribs',extra)

def horizon():
    heights=np.zeros((1024,1024))
    for col in range(4):
        for row in range(4):
            rgb=np.array(Image.open(f'tiles/10-{162+col}-{394+row}'),dtype=float)
            heights[row*256:row*256+256,col*256:col*256+256]=rgb[:,:,0]*256+rgb[:,:,1]+rgb[:,:,2]/256-32768
    ridges=base.mat('Distant ridges • coastal scrub','586450')
    tree,shader=surface(base.materials[ridges]);geom=node(tree,'NewGeometry',-1080,100)
    unit=1/(38*base.span)
    scaled=vector(tree,'MULTIPLY',geom.outputs[0],(unit,unit,0),-875,100)
    uv=vector(tree,'ADD',scaled,(.5,.5,0),-630,100)
    photo=texture(tree,'Region.jpg',uv,-405,100)
    mix=node(tree,'MixRGB',-50,100);mix.inputs[0].default_value=.15;mix.inputs[2].default_value=base.color('54634c');tree.links.new(photo,mix.inputs[1]);tree.links.new(mix.outputs[0],shader.inputs[0]);shader.inputs['Roughness'].default_value=.93
    rows,cols=np.indices(heights.shape);east=(cols+.5-440)*base.span/16;north=(464-rows-.5)*base.span/16
    outside=(np.abs(east)>4.5*base.span-110)|(np.abs(north)>4*base.span-110)
    heights[~outside]=-25
    points=np.column_stack((east.ravel(),north.ravel(),(heights-1).ravel())).astype('f')
    land=heights>1;corners=np.arange(land.size).reshape(land.shape)[:-1,:-1][land[:-1,:-1]|land[1:,1:]|land[:-1,1:]|land[1:,:-1]]
    loops=(corners[:,None]+np.array([0,1024,1025,1])).astype('i').ravel()
    mesh=bpy.data.meshes.new('Regional DEM');mesh.vertices.add(len(points));mesh.vertices.foreach_set('co',points.ravel());mesh.loops.add(len(loops));mesh.loops.foreach_set('vertex_index',loops);mesh.polygons.add(len(corners));mesh.polygons.foreach_set('loop_start',np.arange(0,len(loops),4,dtype='i'));mesh.update(calc_edges=True)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(corners),dtype=bool));mesh.materials.append(base.materials[ridges]);extra.objects.link(bpy.data.objects.new('Marin • East Bay • Peninsula ridgelines',mesh))

def city_lights():
    clock=luminous('Backlit clock • porcelain','ffdd95',2.3)
    arcade_glass=luminous('Ferry hall • inside','fbb65c',.67)
    for obj in list(scene.objects):
        if obj.type!='MESH' or not obj.name.startswith('Ferry Building'):continue
        for slot in obj.material_slots:
            if slot.material.name=='Enamel':slot.material=base.materials[clock]
            elif slot.material.name=='Recessed glazing':slot.material=base.materials[arcade_glass]
    batch=base.Batch();crown=luminous('Crown • pearl','87bacd',.92)
    for level in range(74,82):
        bottom=base.altitude(4021,2123)+level*3.97
        radius=36-15*(level/82)**3
        for strip in range(6):
            batch.extrude(base.ring(4021,2123,radius+.11,64),bottom+.42+strip*.58,bottom+.64+strip*.58,crown,crown)
    for side in [-1,1]:
        for index in range(-15,16):
            center=6.45*index
            def arcade(offset,height):return 4328+center*.593+offset*.805,2763-center*.805+offset*.593,height
            batch.beam(arcade(side*24.2,11.5),arcade(side*24.2,12.25),.19,amber)
    batch.finish('Crown and promenade',extra)
    for col in [2620,2621,2622]:
        for row in [6330,6331,6332]:
            lamps=base.Batch()
            for feat in layers((14,col,row))['transportation']['features']:
                props=feat['properties'];geom=feat['geometry']
                if props.get('class') not in ('primary','secondary','tertiary') or props.get('brunnel') or 'Line' not in geom['type']:continue
                for line in parts(geom):
                    points=[Vector(((col-2619.5+px/4096)*base.span,(6333-row-py/4096)*base.span)) for px,py in line]
                    for first,last in zip(points,points[1:]):
                        axis=(last-first).normalized();right=Vector((axis.y,-axis.x))
                        for along in range(12,int((last-first).length),33):
                            foot=first+axis*along+right*6;ground=base.altitude(*foot)
                            lamps.beam((*foot,ground-.6),(*foot,ground+7.1),.09,base.dark,4)
                            lamps.beam((*foot,ground+7.1),(*(foot-right*1.3),ground+7.25),.18,amber,5)
            lamps.finish(f'Boulevard lights {col} · {row}',extra)

def camera(name,position,target,lens):
    data=bpy.data.cameras.new(name);data.lens=lens;data.clip_start=1;data.clip_end=100000
    obj=bpy.data.objects.new(name,data);bpy.data.collections['07   /   Photography'].objects.link(obj);obj.location=position;obj.rotation_euler=(Vector(target)-Vector(position)).to_track_quat('-Z','Y').to_euler();return obj

for index,material in enumerate(bpy.data.materials):
    if material.name.startswith('Curtain wall'):panes(material,index%2)
    elif material.name.startswith('Masonry'):panes(material,2)
    elif material.name.startswith('Paint'):panes(material,3)
    elif material.name.startswith(('Roof','Street atlas')):aerial(material)
    elif material.name.startswith('Pacific'):sea(material)
beacon=luminous('Aircraft warning','ff2911',8);amber=luminous('Sodium vapor','ffac4a',12);warm=luminous('Headlamps','fff5cb',12)
atmosphere();rooftops();span_detail();horizon();city_lights()
scene.camera=camera('10 Pacific skyline',(5390,1030,483),(3570,2450,133),44)
camera('11 Fort Point',(-3830,4250,152),(-3110,5160,108),37)
camera('12 Telegraph Hill',(3020,3840,305),(3710,2300,145),54)
camera('13 Above the deck',(-3174,4470,158),(-3090,4930,135),31)
camera('14 Embarcadero',(4850,3030,130),(4020,2550,85),32)
camera('15 North Beach',(2680,3780,435),(3730,2520,132),42)
scene['Imagery']='USGS, USDA, The National Map: Orthoimagery. January 09, 2025. • Sky: Poly Haven, Kloofendal 48d Partly Cloudy (Pure Sky), CC0.'
scene.render.resolution_x=2400;scene.render.resolution_y=1350;scene.cycles.samples=24
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('San Francisco - Pacific.blend'),compress=True)
