from city import (Batch, mat, collection, altitude, ring, icons, crossings, fleet, ivory,
                  steel, white, gold, red, road, dark, trees, span, Vector, random, sin, cos, pi)
from geography import layers, parts
from math import dist, atan2, ceil

slate=mat('Patinated copper','477a74',.46)
limestone=mat('Port of San Francisco • ashlar','cfbb96')
shadows=mat('Recessed glazing','223c46',.22)
navy=mat('Hull • deep navy','173a52',.36)
car_colors=[mat('Automotive • '+tone,tone,.33) for tone in ['ba3c2a','e5b63e','354d60','f1efdf','878c8c','283038']]
street=collection('08   /   Boulevards • street detail')

def place(batch,name,group,origin,angle):
    obj=batch.finish(name,group);obj.location=origin;obj.rotation_euler.z=angle

def waterfront():
    piers=Batch()
    for col in [2620,2621,2622]:
        for row in [6330,6331,6332,6333]:
            for feat in layers((14,col,row)).get('transportation',{}).get('features',[]):
                if feat['properties'].get('class')!='pier':continue
                for part in parts(feat['geometry']):
                    polygon='Polygon' in feat['geometry']['type']
                    points=[((col-2619.5+px/4096)*span,(6333-row-py/4096)*span) for px,py in (part[0] if polygon else part)]
                    if polygon and len(points)>3:piers.extrude(points[:-1][::-1],1.4,3.2,dark,limestone)
                    for first,last in zip(points,points[1:]):
                        length=dist(first,last)
                        if length<3:continue
                        piers.beam((*first,2.68),(*last,2.68),.48 if polygon else 1.5,limestone,4)
                        for offset in range(0,int(length),8):
                            foot=Vector(first).lerp(Vector(last),offset/length)
                            piers.beam((*foot,-1),(*foot,3.55),.43,dark,6)
    piers.finish('Embarcadero • mapped piers and pilings',fleet)
    body=Batch();angle=atan2(-163,120);origin=(4328,2763,3.5)
    body.box(0,0,-6,209,56,6,limestone)
    body.box(0,-29,-6,212,11,5.95,limestone)
    for offset in range(-90,100,30):
        body.box(offset,31,-2,14,10,1.95,dark);body.box(offset,31,-.15,14,10,.32,limestone)
        for edge in [-6,6]:body.beam((offset+edge,35,-4),(offset+edge,35,1.25),.36,dark)
    body.box(0,0,0,201,47,13,limestone)
    for height,depth in [(1,48),(8,48),(12.8,49),(13.6,49)]:
        body.box(0,0,height,203,depth,.5,ivory)
    for side in [-1,1]:
        for index in range(-15,16):
            center=index*6.45
            body.box(center,side*23.65,.4,4.7,.35,5.1,shadows)
            body.box(center,side*23.74,8.7,4.5,.33,3.25,shadows)
            body.box(center+3,side*23.95,.1,.82,1,12.8,ivory)
            for offset in [-.85,.85]:body.box(center+offset,side*23.93,8.7,.15,.2,3.25,ivory)
            for step in range(12):
                def edge(segment):
                    phase=pi*segment/12
                    return center+2.35*cos(phase),side*23.95,5.4+2.35*sin(phase)
                start=len(body.verts);body.verts.extend([(center,side*23.95,5.36),edge(step),edge(step+1)]);body.face((start,start+1,start+2),shadows)
                body.beam(edge(step),edge(step+1),.23,ivory,4)
        for offset in range(-98,100,4):body.beam((offset,side*24,14),(offset,0,18.8),.1,steel,4)
        start=len(body.verts);body.verts.extend([(-101,side*24,14),(101,side*24,14),(101,0,18.8),(-101,0,18.8)])
        body.face(tuple(range(start,start+4)),slate)
    for center in [-94,94]:
        body.box(center,0,12,16,49,4,limestone);body.box(center,0,16,17,50,.65,ivory)
        body.extrude([(center-8,-24),(center+8,-24),(center+8,24),(center-8,24)],16.6,20,slate,slate,.72)
    place(body,'Ferry Building • 31-bay arcade',icons,origin,angle)
    tower=Batch()
    for bottom,top,width,shade in [(0,17,19,limestone),(17,35,12,limestone),(35,36,14,ivory),(36,46,11.5,limestone),(46,47,13,ivory),(47,54,9,shadows),(54,55,11,ivory)]:
        tower.box(0,0,bottom,width,width,top-bottom,shade)
    for sign in [-1,1]:
        for offset in [-4,-1.35,1.35,4]:
            for across in [False,True]:
                px,py=(offset,sign*4.5) if across else (sign*4.5,offset)
                tower.box(px,py,47,.74,.74,7,ivory)
                tower.box(px*1.35,py*1.35,18,.58,.58,17,ivory)
    for side in range(4):
        def facepoint(offset,depth,height):
            return (depth*cos(side*pi/2)-offset*sin(side*pi/2),depth*sin(side*pi/2)+offset*cos(side*pi/2),height)
        tower.beam(facepoint(0,5.7,41),facepoint(0,5.99,41),4.15,dark,48)
        tower.beam(facepoint(0,6,41),facepoint(0,6.04,41),3.81,white,48)
        for tick in range(60):
            phase=2*pi*tick/60
            def hour(radius):return facepoint(radius*sin(phase),6.12,41+radius*cos(phase))
            tower.beam(hour(3.46 if tick%5==0 else 3.55),hour(3.69),.075 if tick%5==0 else .034,dark,4)
        glyphs={'I':[(0,0,0,1)],'V':[(-.5,1,0,0),(0,0,.5,1)],'X':[(-.5,1,.5,0),(-.5,0,.5,1)]}
        for index,label in enumerate(['XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI']):
            phase=index*pi/6
            for letter,glyph in enumerate(label):
                def numeral(horizontal,vertical):
                    across=(letter-(len(label)-1)/2)*.34+horizontal*.26
                    radius=2.79+vertical*.55
                    return facepoint(radius*sin(phase)+across*cos(phase),6.14,41+radius*cos(phase)-across*sin(phase))
                for left,bottom,right,top in glyphs[glyph]:
                    tower.beam(numeral(left,bottom),numeral(right,top),.045,dark,6)
        for index in range(-4,5):
            tower.beam(facepoint(index,4.64,47),facepoint(index,4.64,54),.085,slate,4)
        for offset in [-4.9,4.9]:
            tower.beam(facepoint(offset,5.86,36),facepoint(offset,5.86,46),.24,ivory,8)
            tower.beam(facepoint(offset,5.85,46),facepoint(offset,5.85,48),.21,gold,8)
        tower.beam(facepoint(0,6.27,41),facepoint(0,6.45,41),.23,gold,16)
        tower.beam(facepoint(0,6.2,41),facepoint(-1.9,6.2,42.1),.16,dark)
        tower.beam(facepoint(0,6.25,41),facepoint(2.55,6.25,42.53),.12,dark)
    tower.extrude([(-5,-5),(5,-5),(5,5),(-5,5)],55,63,slate,slate,.15)
    tower.beam((0,0,63),(0,0,71),.15,gold);tower.beam((0,0,62),(0,0,63.6),.65,gold)
    place(tower,'Ferry Building • four clock faces',icons,(4312,2751,3.5),angle)
    for index,(east,north,heading) in enumerate([(4520,2780,.68),(4630,2430,-2.39),(4760,3080,2.1)]):
        ferry=Batch()
        ferry.extrude([(-19,-5),(13,-5),(21,0),(13,5),(-19,5)],-.6,2.5,navy,white)
        for level in range(2):
            base=2.5+level*3;length=29-level*6
            ferry.box(-1,0,base,length,8,2.9,white);ferry.box(-1,0,base+.92,length+.15,8.15,1.48,navy)
            for offset in range(-length//2+1,length//2,2):ferry.box(offset-1,0,base+.86,.13,8.22,1.64,white)
        ferry.box(-6,0,8.3,3,2,2.5,red);ferry.beam((2,0,8),(2,0,13),.14,steel)
        place(ferry,'Bay ferry '+str(index+1),fleet,(east,north,0),heading)

def approaches():
    for name,route,paint in [
        ('Presidio viaduct',[(-3045,4260,75),(-2983,4160,67),(-2820,4030,48),(-2640,3920,None)],red),
        ('Marin approach',[(-3254,6441,75),(-3269,6570,67),(-3270,6680,None)],red),
        ('Rincon Hill viaduct',[(4804,1998,67),(4610,1770,58),(4434,1622,46),(4190,1391,32),(3970,1170,16),(3755,968,None)],steel),
        ('Yerba Buena approach',[(6411,3897,67),(6525,4031,65),(6612,4145,None)],steel)]:
        batch=Batch()
        for first,last in zip(route,route[1:]):
            if last[2] is None:last=(*last[:2],altitude(*last[:2])+.3)
            length=dist(first[:2],last[:2]);steps=ceil(length/48)
            right=Vector((last[1]-first[1],first[0]-last[0],0)).normalized()
            for step in range(steps):
                near=Vector(first).lerp(Vector(last),step/steps);far=Vector(first).lerp(Vector(last),(step+1)/steps)
                for sign in [-1,1]:
                    batch.beam(near+right*sign*13,far+right*sign*13,.75,paint,4)
                    foot=near+right*sign*8
                    if foot.z>altitude(foot.x,foot.y):batch.beam((foot.x,foot.y,-2),foot,2.25,paint,8)
                start=len(batch.verts);batch.verts.extend([tuple(near-right*14),tuple(near+right*14),tuple(far+right*14),tuple(far-right*14)])
                batch.face(tuple(range(start,start+4)),road)
                batch.beam(near-right*13,near+right*13,1.25,paint,4)
        batch.finish(name,crossings)

def avenues():
    random.seed(94111);car_count=tree_count=0
    for col in range(2619,2623):
        for row in range(6330,6335):
            batch=Batch();data=layers((14,col,row))
            for feat in data.get('transportation',{}).get('features',[]):
                props=feat['properties'];kind=props.get('class');geometry=feat['geometry']
                if props.get('brunnel') or kind not in ['primary','secondary','tertiary','minor'] or 'Line' not in geometry['type']:continue
                for line in parts(geometry):
                    points=[Vector(((col-2619.5+px/4096)*span,(6333-row-py/4096)*span)) for px,py in line]
                    for first,last in zip(points,points[1:]):
                        length=dist(first,last)
                        if length<16:continue
                        direction=(last-first).normalized();right=Vector((direction.y,-direction.x));width={'primary':8,'secondary':7,'tertiary':6,'minor':4.5}[kind]
                        for offset in range(8,int(length)-5,19):
                            anchor=first+direction*offset;sign=random.choice([-1,1]);location=anchor+right*sign*(width-1.5)
                            if not (-1900<location.x<4870 and -3150<location.y<4040):continue
                            height=altitude(*location)
                            if random.random()<.55:
                                shade=random.choice(car_colors)
                                for size,depth,base,top,tint in [(2.15,.9,0,.93,shade),(1.38,.81,.93,1.48,shadows),(1.1,.75,1.48,1.57,shade)]:
                                    footprint=[tuple(location+direction*along*size+right*across*depth) for along,across in [(-1,1),(1,1),(1,-1),(-1,-1)]]
                                    batch.extrude(footprint,height+base,height+top,tint,tint)
                                car_count+=1
                            if random.random()<.57:
                                point=anchor-right*sign*(width+1);base=altitude(*point);radius=random.uniform(1.55,3.05);shade=random.choice(trees)
                                batch.beam((*point,base-1),(*point,base+4),.18,dark,4)
                                batch.extrude(ring(*point,radius,6),base+2.8,base+4.7,shade,shade,1.12)
                                batch.extrude(ring(*point,radius*1.12,6),base+4.7,base+5.7+radius,shade,shade,.37);tree_count+=1
                            if kind!='minor':
                                batch.beam((*anchor,altitude(*anchor)+.18),(*(anchor+direction*4),altitude(*(anchor+direction*4))+.18),.11,gold,4)
            batch.finish(f'Street furniture • {col} / {row}',street)
    print('Cars',car_count,'Street trees',tree_count,flush=True)
