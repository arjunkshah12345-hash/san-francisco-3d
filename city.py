import bpy, math, os, random, pickle, gzip
import numpy as np
from PIL import Image
from mathutils import Vector
from geography import coords, span
from math import sin, cos, pi, hypot

random.seed(94103)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
materials=[]
def color(value): return tuple((int(value[index:index+2],16)/255)**2.2 for index in (0,2,4))+(1,)
def mat(name,hexcode,rough=.75,glass=None):
    material=bpy.data.materials.new(name); materials.append(material)
    material.diffuse_color=color(hexcode); material.use_nodes=True
    nodes=material.node_tree.nodes; link=material.node_tree.links.new
    surface=nodes.get('Principled BSDF'); surface.inputs['Roughness'].default_value=rough
    surface.inputs['Base Color'].default_value=color(hexcode)
    if glass:
        brick=nodes.new('ShaderNodeTexBrick'); brick.location=(-250,220); brick.offset=0
        brick.inputs['Color1'].default_value=color(glass); brick.inputs['Color2'].default_value=color('496171')
        brick.inputs['Mortar'].default_value=color(hexcode)
        for key,value in [('Scale',1),('Brick Width',2.55),('Row Height',3.6),('Mortar Size',.16 if rough<.45 else .49)]: brick.inputs[key].default_value=value
        vector=nodes.new('ShaderNodeVectorMath'); vector.operation='DOT_PRODUCT'; vector.location=(-680,250)
        geom=nodes.new('ShaderNodeNewGeometry'); geom.location=(-900,200)
        tangent=nodes.new('ShaderNodeVectorMath');tangent.operation='CROSS_PRODUCT';tangent.inputs[1].default_value=(0,0,1);tangent.location=(-900,510)
        link(geom.outputs['True Normal'],tangent.inputs[0]);link(tangent.outputs[0],vector.inputs[1])
        separate=nodes.new('ShaderNodeSeparateXYZ'); separate.location=(-680,40)
        combine=nodes.new('ShaderNodeCombineXYZ'); combine.location=(-470,220)
        link(geom.outputs[0],vector.inputs[0]);link(geom.outputs[0],separate.inputs[0]);link(vector.outputs[1],combine.inputs[0]);link(separate.outputs[2],combine.inputs[1]);link(combine.outputs[0],brick.inputs[0]);link(brick.outputs[0],surface.inputs[0])
    return len(materials)-1

def collection(name):
    group=bpy.data.collections.new(name);scene.collection.children.link(group);return group

class Batch:
    def __init__(self): self.verts=[];self.faces=[];self.indices=[]
    def face(self,indices,material): self.faces.append(indices);self.indices.append(material)
    def extrude(self,points,base,top,wall,roof,ratio=1):
        start=len(self.verts);count=len(points)
        self.verts.extend((px,py,base) for px,py in points)
        if ratio!=1:
            midx=sum(px for px,py in points)/count;midy=sum(py for px,py in points)/count
            points=[(midx+(px-midx)*ratio,midy+(py-midy)*ratio) for px,py in points]
        self.verts.extend((px,py,top) for px,py in points)
        for index in range(count):
            first=start+index;second=start+(index+1)%count
            self.face((first,second,second+count,first+count),wall)
        self.face(tuple(range(start+count,start+2*count)),roof)
    def box(self,px,py,base,width,depth,height,material):
        self.extrude([(px+dx*width/2,py+dy*depth/2) for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]],base,base+height,material,material)
    def beam(self,first,last,radius,material,sides=6):
        axis=Vector(last)-Vector(first)
        if axis.length<.001:return
        rotation=axis.to_track_quat('Z','Y');start=len(self.verts)
        for end in [first,last]:
            for index in range(sides):
                angle=index*2*pi/sides+pi/4
                self.verts.append(tuple(Vector(end)+rotation@Vector((radius*cos(angle),radius*sin(angle),0))))
        for index in range(sides):
            left=start+index;right=start+(index+1)%sides
            self.face((left,right,right+sides,left+sides),material)
        self.face(tuple(range(start+sides,start+2*sides)),material)
    def finish(self,name,group):
        if not self.faces:return
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.verts,[],self.faces)
        for material in materials:mesh.materials.append(material)
        mesh.polygons.foreach_set('material_index',np.asarray(self.indices,dtype=np.int32));mesh.update()
        obj=bpy.data.objects.new(name,mesh);group.objects.link(obj);return obj

land=collection('01   /   Peninsula & Bay'); districts=collection('02   /   Neighborhoods • building footprints'); woods=collection('03   /   Tree canopies'); icons=collection('04   /   Skyline'); crossings=collection('05   /   Crossings'); fleet=collection('06   /   Maritime'); rig=collection('07   /   Photography')
walls=[mat('Paint • '+shade,shade,.71,'849494') for shade in ['eee1c5','d5b19a','bfd0cf','e9d4ad','ddc7b2','e5e3d8','b2bdb3']]
roofs=[mat('Roof • '+shade,shade) for shade in ['c6bfb4','9e9d98','d5cebf','a58876','dfd8c9','868781','eee7d6']]
high=[mat('Masonry • '+shade,shade,.63,'829598') for shade in ['e4d6ba','b7a28c','cfb9a3','dfdcd1']]
glazing=[mat('Curtain wall • '+shade,shade,.31,glass) for shade,glass in [('b2c7cb','799da9'),('78838c','305264'),('c4cace','88969c'),('89a6b1','50849b')]]
ivory=mat('Limestone','f5edda');steel=mat('Aluminium','b3c4cd',.36);red=mat('International orange','db4120',.42);dark=mat('Blackened steel','39434b');road=mat('Pavement','686c70');white=mat('Enamel','fffcde');gold=mat('Ochre','e6b360');trees=[mat('Evergreen • '+shade,shade) for shade in ['3b6044','476d47','637e46','759255','365e53']]
dem=np.load('dem.npy')
def altitude(east,north):
    col=min(765,max(0,(east/span+7.5)*64-.5));row=min(765,max(0,(5-north/span)*64-.5))
    left=int(col);top=int(row);fx=col-left;fy=row-top
    return max(2.4,float((1-fy)*((1-fx)*dem[top,left]+fx*dem[top,left+1])+fy*((1-fx)*dem[top+1,left]+fx*dem[top+1,left+1])))

def terrain():
    from PIL import ImageDraw
    atlas=Image.open('streets.png');draw=ImageDraw.Draw(atlas)
    draw.polygon([((4.5+east/span)*1024,(4-north/span)*1024) for east,north in [(4141,2972),(4555,2410),(4770,2540),(4365,3150)]],fill='#164a69')
    for first,last in [((-3068,4500),(-3240,6300)),((4910,2125),(6325,3795))]:
        draw.line([((4.5+east/span)*1024,(4-north/span)*1024) for east,north in (first,last)],fill='#164a69',width=36)
    atlas.save('bay.png')
    ground=mat('Street atlas • packed','c2bbac');shader=materials[ground].node_tree
    image=shader.nodes.new('ShaderNodeTexImage');image.image=bpy.data.images.load(os.path.abspath('bay.png'));image.image.pack();image.location=(-550,300)
    shader.links.new(image.outputs[0],shader.nodes.get('Principled BSDF').inputs[0])
    water=mat('Pacific • wind ripples','246479',.34);shader=materials[water].node_tree
    noise=shader.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.14;noise.location=(-700,0)
    pos=shader.nodes.new('ShaderNodeNewGeometry');pos.location=(-920,0);shader.links.new(pos.outputs[0],noise.inputs[0]);bump=shader.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.32;bump.inputs['Distance'].default_value=.42;bump.location=(-420,0);shader.links.new(noise.outputs[0],bump.inputs['Height']);shader.links.new(bump.outputs[0],shader.nodes.get('Principled BSDF').inputs['Normal'])
    ocean=Batch();ocean.box(0,0,-5,130000,130000,5,water);ocean.finish('Pacific Ocean • San Francisco Bay',land)
    size=144;cols=9*size+1;rows=8*size+1
    samples=np.asarray(atlas.resize((cols,rows),Image.Resampling.NEAREST));dry=samples[:,:,0]>30
    elevations=np.full((rows,cols),-5.0,dtype=np.float32)
    for row,col in zip(*np.nonzero(dry)):
        elevations[row,col]=altitude((col/size-4.5)*span,(4-row/size)*span)
    gridrow,gridcol=np.indices((rows,cols));uv=np.stack((gridcol.ravel()/(cols-1),1-gridrow.ravel()/(rows-1)),axis=1)
    vertices=np.column_stack(((uv[:,0]-.5)*span*9,(uv[:,1]-.5)*span*8,elevations.ravel())).astype('f')
    corners=np.arange(rows*cols).reshape(rows,cols)[:-1,:-1][dry[:-1,:-1]|dry[1:,:-1]|dry[1:,1:]|dry[:-1,1:]]
    loops=(corners[:,None]+np.array([0,cols,cols+1,1])).astype('i').ravel()
    mesh=bpy.data.meshes.new('Topography');mesh.vertices.add(len(vertices));mesh.vertices.foreach_set('co',vertices.ravel());mesh.loops.add(len(loops));mesh.loops.foreach_set('vertex_index',loops);mesh.polygons.add(len(corners));mesh.polygons.foreach_set('loop_start',np.arange(0,len(loops),4,dtype='i'));mesh.update(calc_edges=True)
    mesh.uv_layers.new().data.foreach_set('uv',uv[loops].astype('f').ravel());mesh.materials.append(materials[ground]);mesh.polygons.foreach_set('use_smooth',np.ones(len(corners),dtype=bool));land.objects.link(bpy.data.objects.new('Hills • streets • parks • shoreline',mesh))
    vegetation=Batch();count=0
    for attempt in range(420000):
        px=random.randrange(atlas.width);py=random.randrange(atlas.height);rgb=atlas.getpixel((px,py))
        if rgb[1]-rgb[0]<14 or rgb[1]<=rgb[2] or (rgb[0]>120 and random.random()<.75):continue
        east=(px/1024-4.5)*span;north=(4-py/1024)*span;base=altitude(east,north);radius=random.uniform(3,8);height=random.uniform(8,22);shade=random.choice(trees)
        points=[(east+radius*cos(angle*2*pi/5),north+radius*sin(angle*2*pi/5)) for angle in range(5)]
        vegetation.beam((east,north,base-2),(east,north,base+height*.54),.42,dark,5)
        vegetation.extrude(points,base+height*.29,base+height*.67,shade,shade,1.09)
        vegetation.extrude(ring(east,north,radius*1.09,5),base+height*.67,base+height,shade,shade,.48);count+=1
    vegetation.finish('Cypress & eucalyptus • '+str(count),woods)
    print('Trees',count,flush=True)

def architecture():
    total=0
    for col,row,records in pickle.load(gzip.open('blocks.gz')):
        batch=Batch()
        for points,height,low in records:
            east=sum(point[0] for point in points)/len(points);north=sum(point[1] for point in points)/len(points)
            if 4520<north<6300 and abs(east+3045+.096*(north-4260))<55:continue
            if hypot(east-4316,north-2754)<8 or hypot(east-4349,north-2779)<4:continue
            if height>250 or hypot(east-4021,north-2123)<31 or hypot(east-3504,north-2723)<23:continue
            height=max(3,height);base=altitude(east,north);top=base+height
            if height<=low:continue
            shade=random.choice(glazing if height>68 else high if height>13 else walls);roof=random.choice(roofs)
            batch.extrude(points[::-1],base+low if low else base-5,top,shade,roof);total+=1
            if height>32 and len(points)<45:
                trim=steel if height>68 else ivory
                for first,last in zip(points,points[1:]+points[:1]):
                    length=math.dist(first,last)
                    if length<3:continue
                    batch.beam((*first,top+.22),(*last,top+.22),.42,trim,4)
                    if height<62 or length<8:continue
                    normal=Vector((first[1]-last[1],last[0]-first[0]))/length
                    if total%3==0:
                        for segment in range(0,int(length),4):
                            foot=Vector(first).lerp(Vector(last),segment/length)+normal*.16
                            batch.beam((*foot,base+low),(*foot,top),.28,trim,4)
                    else:
                        for level in range(1,int((height-low)/3.6)):
                            floor=base+low+level*3.6
                            batch.beam((*(Vector(first)+normal*.14),floor),(*(Vector(last)+normal*.14),floor),.24,trim,4)
            if height>19 and len(points)<20:
                width=min(13,max(2,(max(point[0] for point in points)-min(point[0] for point in points))*.28))
                batch.box(east,north,top,width,width*.8,min(4,height*.074),random.choice(roofs))
                if height>60:
                    for offset in [-.24,0,.24]:batch.box(east+offset*width,north,top+min(4,height*.074),width*.19,width*.28,.7,steel)
        batch.finish(f'Block {col} · {row}   /   {len(records):,} records',districts)
    print('Built',total,flush=True)

def ring(east,north,radius,count=32):return [(east+radius*cos(index*2*pi/count),north+radius*sin(index*2*pi/count)) for index in range(count)]
def landmarks():
    east,north=4021,2123;base=altitude(east,north);batch=Batch()
    for level in range(82):
        radius=36-15*(level/82)**3
        batch.extrude(ring(east,north,radius,48),base+level*3.97,base+(level+1)*3.97,glazing[3] if level<74 else steel,steel,.996)
        batch.extrude(ring(east,north,radius+.32,48),base+level*3.97,base+level*3.97+.39,steel,steel)
    batch.finish('Salesforce Tower • fluted crown',icons)
    batch=Batch();east,north=3504,2723;base=altitude(east,north)
    def square(radius):return [(east+radius*cos(.94+index*pi/2),north+radius*sin(.94+index*pi/2)) for index in range(4)]
    for level in range(65):
        radius=38-36*level/65
        batch.extrude(square(radius),base+level*4,base+level*4+4,high[3] if level<51 else ivory,ivory,(radius-36/65)/radius)
        batch.extrude(square(radius+.12),base+level*4,base+level*4+.48,ivory,ivory)
    for sign in [-1,1]:batch.box(east+sign*13,north,base+102,6,12,98,ivory)
    batch.finish('Transamerica Pyramid',icons)
    batch=Batch();east,north=coords(-122.40582,37.80239);base=altitude(east,north)
    for radius,bottom,top in [(10,0,6),(7,6,52),(8,52,59),(9,59,64)]:batch.extrude(ring(east,north,radius),base+bottom,base+top,ivory,ivory)
    for angle in range(16):
        px=east+7*cos(angle*pi/8);py=north+7*sin(angle*pi/8);batch.beam((px,py,base+3),(px,py,base+55),.55,ivory)
    batch.finish('Coit Tower • Telegraph Hill',icons)
    batch=Batch();east,north=coords(-122.45275,37.75522);base=altitude(east,north)
    for level in range(12):
        lower=ring(east,north,10+abs(level-6)*3,3);upper=ring(east,north,10+abs(level-5)*3,3)
        for index in range(3):
            first=(*lower[index],base+level*19);last=(*upper[index],base+(level+1)*19)
            batch.beam(first,last,2,red if level%2 else white);batch.beam(first,(*upper[index-1],last[2]),.63,red);batch.beam(last,(*upper[index-1],last[2]),.88,white)
            if level==11:batch.beam(last,(*upper[index],base+297),1.5,red)
    batch.finish('Sutro Tower • lattice',icons)

def bridge(name,start,end,towers,paint,deck,peak):
    batch=Batch();length=math.dist(start,end);dx=(end[0]-start[0])/length;dy=(end[1]-start[1])/length
    def point(distance,side,height):return (start[0]+dx*distance-dy*side,start[1]+dy*distance+dx*side,height)
    def girder(left,right,side,width,bottom,top,material):
        batch.extrude([point(along,across,0)[:2] for along,across in [(left,side-width/2),(right,side-width/2),(right,side+width/2),(left,side+width/2)]],bottom,top,material,material)
    girder(0,length,0,28,deck-4,deck,road)
    for side in [-14,14]:
        for height in [deck-7,deck+1]:girder(0,length,side,1,height-1,height,paint)
        for offset in range(0,int(length)-10,10):
            batch.beam(point(offset,side,deck-7),point(offset+5,side,deck),.44,paint,4);batch.beam(point(offset+5,side,deck),point(offset+10,side,deck-7),.44,paint,4)
    for center in towers:
        girder(center-20,center+20,0,51,-12,10,steel)
        for side in [-16,16]:
            for level in range(4):
                girder(center-7+level,center+7-level,side,9-level,10+(peak-10)*level/4,10+(peak-10)*(level+1)/4,paint)
                for edge in [-1,1]:girder(center-7.4+level,center+7.4-level,side+edge*(4-level*.5),.85,10+(peak-10)*level/4,10+(peak-10)*(level+1)/4,paint)
        for height in [deck-9,deck+32,*np.linspace(deck+60,peak-4,4)]:girder(center-4,center+4,0,32,height-5,height+1,paint)
    anchors=[0,*towers,length]
    for left,right in zip(anchors,anchors[1:]):
        def cable(frac):
            if left==0:return deck+3+(peak-deck-3)*frac**1.55
            if right==length:return deck+3+(peak-deck-3)*(1-frac)**1.55
            return deck+9+(peak-deck-9)*(2*frac-1)**2
        steps=round((right-left)/14)
        for side in [-15,15]:
            for index in range(steps):
                along=left+(right-left)*index/steps;highpoint=point(along,side,cable(index/steps))
                batch.beam(highpoint,point(along+(right-left)/steps,side,cable((index+1)/steps)),.92,paint)
                batch.beam(highpoint,point(along,side,deck),.22,paint,4)
    for lane in [-10,-6,-2,2,6,10]:
        for along in range(random.randrange(12,70),int(length)-8,random.randrange(42,95)):
            girder(along,along+4.6,lane,1.9,deck,deck+1.4,random.choice([ivory,white,steel,dark,red,gold]))
    batch.finish(name,crossings)

def boats():
    batch=Batch()
    for index in range(145):
        east=random.uniform(-2650,5800);north=random.uniform(4460,6990)
        if hypot(east-1700,north-6230)<650:continue
        radius=random.uniform(3,9);angle=random.uniform(0,2*pi)
        def local(px,py,pz):return east+radius*(px*cos(angle)-py*sin(angle)),north+radius*(px*sin(angle)+py*cos(angle)),pz*radius
        batch.extrude([local(px,py,0)[:2] for px,py in [(-1,-.26),(.5,-.29),(1,0),(.5,.29),(-1,.26)]],-.4,1,white,ivory)
        batch.beam(local(0,0,0),local(0,0,2.4),.1,dark,4)
        for direction in [-1,1]:
            start=len(batch.verts);batch.verts.extend([local(.06*direction,0,.28),local(.84*direction,0,.28),local(.04*direction,0,2.32 if direction==1 else 1.8)]);batch.face((start,start+1,start+2),white)
    batch.finish('Bay regatta',fleet)

def lighting():
    scene.render.engine='CYCLES';scene.cycles.samples=6;scene.cycles.use_denoising=True;scene.cycles.max_bounces=2;scene.cycles.diffuse_bounces=1;scene.cycles.glossy_bounces=1
    scene.render.resolution_x=1920;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new('Marine light');scene.world.use_nodes=True
    world=scene.world.node_tree; background=world.nodes.get('Background');background.inputs[1].default_value=.52
    sky=world.nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_disc=False;sky.sun_elevation=.21;sky.sun_rotation=1.18;sky.air_density=1.15;sky.dust_density=2.8;sky.location=(-520,0)
    world.links.new(sky.outputs[0],background.inputs[0]);background.inputs[1].default_value=.18
    lamp=bpy.data.lights.new('Late sun','SUN');lamp.energy=6.4;lamp.angle=.025;lamp.color=(1,.64,.35)
    sun=bpy.data.objects.new('Late sun',lamp);rig.objects.link(sun);sun.rotation_euler=Vector((.85,-.52,-.34)).to_track_quat('-Z','Y').to_euler()
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_layers[0].use_pass_mist=True;scene.world.mist_settings.start=250;scene.world.mist_settings.depth=18000;scene.world.mist_settings.falloff='LINEAR'
    scene.use_nodes=True;nodes=scene.node_tree.nodes;links=scene.node_tree.links;nodes.clear()
    source=nodes.new('CompositorNodeRLayers');mix=nodes.new('CompositorNodeMixRGB');mix.location=(400,200);mix.inputs[2].default_value=(.57,.73,.89,1)
    gain=nodes.new('CompositorNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=.23;gain.location=(180,-100)
    output=nodes.new('CompositorNodeComposite');output.location=(650,200);links.new(source.outputs['Mist'],gain.inputs[0]);links.new(gain.outputs[0],mix.inputs[0]);links.new(source.outputs[0],mix.inputs[1]);links.new(mix.outputs[0],output.inputs[0])
    def camera(name,position,target,lens):
        data=bpy.data.cameras.new(name);data.lens=lens;data.clip_end=100000;data.clip_start=2
        obj=bpy.data.objects.new(name,data);rig.objects.link(obj);obj.location=position;obj.rotation_euler=(Vector(target)-Vector(position)).to_track_quat('-Z','Y').to_euler();return obj
    camera('02 Golden Gate',(-3830,6710,365),(-3070,5120,91),39)
    overview=camera('03 Peninsula',(0,-2500,21000),(0,0,0),28)
    overview.data.type='ORTHO';overview.data.ortho_scale=25100
    camera('04 Financial District',(5030,3280,515),(3580,2350,110),45)
    camera('01 San Francisco',(5900,4460,815),(3500,2220,110),43)
    camera('05 Ferry Building',(4515,2985,83),(4325,2763,30),39)
    camera('06 Golden Gate at dusk',(-4060,6320,305),(-3130,5530,90),30)
    camera('07 Market Street',(4850,3190,183),(3960,2450,99),36)
    scene.camera=camera('08 City lights',(5600,915,535),(3520,2500,108),39)
    camera('09 Clock tower',(4375,2825,57),(4312,2751,43),58)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active;space.clip_start=1;space.clip_end=100000;space.region_3d.view_distance=4200;space.region_3d.view_location=(3140,2470,65);space.region_3d.view_perspective='CAMERA';space.overlay.show_overlays=False;space.shading.color_type='MATERIAL';space.shading.show_cavity=True

def build():
    terrain();architecture();landmarks();bridge('Golden Gate • suspension & traffic',(-3045,4260),(-3254,6441),[562,1848],red,75,227);bridge('Bay Bridge • western spans',(4804,1998),(6411,3897),[323,1027,1460,2164],steel,67,160);boats();lighting()
    scene['Sources']='© OpenStreetMap contributors, ODbL • OpenFreeMap / OpenMapTiles • AWS Terrain Tiles, Terrarium. Model units: meters; north +Y. Heights and details approximate.'
    bpy.context.preferences.filepaths.save_version=0
    from detail import waterfront, approaches, avenues
    waterfront();approaches();avenues()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('San Francisco - Golden Hour.blend'),compress=True)

if __name__=='__main__':
    import sys
    sys.modules['city']=sys.modules[__name__]
    build()
