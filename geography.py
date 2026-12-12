from fetch import tile, tiles, path
import mapbox_vector_tile as vector
from PIL import Image, ImageDraw
import numpy as np
import math, pickle, gzip

span=40075016.69*math.cos(math.radians(37.77))/16384
def coords(lon,lat):
    col,row=tile(lon,lat,14)
    return (col-2619.5)*span,(6333-row)*span

def layers(key):
    return vector.decode(path(key).read_bytes(), default_options={'y_coord_down':True})

def parts(geom):
    return geom['coordinates'] if geom['type'].startswith('Multi') else [geom['coordinates']]

def prepare():
    res=1024
    mosaic=Image.new('RGB',(9*res,8*res))
    records=[]
    widths=dict(motorway=11,trunk=13,primary=16,secondary=14,tertiary=12,minor=9,service=4,path=2,track=3,rail=4,transit=3,busway=5)
    greens=dict(wood='#54764b',grass='#93ac65',sand='#e4cd99',rock='#bda888',wetland='#759984',pitch='#79a068',playground='#abbd7d',cemetery='#779859',golf_course='#92ab5f',park='#8ca365',forest='#597647')
    for key in tiles(14):
        _,col,row=key
        data=layers(key)
        def features(layer): return data.get(layer,{}).get('features',[])
        patch=Image.new('RGB',(res,res),'#bdb4a1')
        draw=ImageDraw.Draw(patch)
        def pixels(line): return [(round(px/4),round(py/4)) for px,py in line]
        for layer in ['landuse','landcover','water']:
            for feat in features(layer):
                kind=feat['properties'].get('class')
                color='#164a69' if layer=='water' else greens.get(kind)
                if not color or 'Polygon' not in feat['geometry']['type']: continue
                for poly in parts(feat['geometry']):
                    for index,ring in enumerate(poly):
                        if len(ring)>2: draw.polygon(pixels(ring),fill=color if not index else '#bdb4a1')
        for border in [True,False]:
            for feat in features('transportation'):
                props=feat['properties']; kind=props.get('class'); geom=feat['geometry']
                if kind not in widths or props.get('brunnel')=='tunnel' or 'Line' not in geom['type']: continue
                for line in parts(geom):
                    if len(line)<2: continue
                    color='#dacfb9' if border else ('#a79878' if kind=='path' else '#64686a')
                    draw.line(pixels(line),fill=color,width=round(widths[kind]*res/span)+2*border,joint='curve')
        mosaic.paste(patch,((col-2615)*res,(row-6329)*res))
        buildings=[]
        for feat in features('building'):
            props=feat['properties']
            if props.get('hide_3d'): continue
            for poly in parts(feat['geometry']):
                ring=poly[0][:-1]
                if len(ring)<3: continue
                center=np.mean(ring,axis=0)
                if min(center)<0 or max(center)>=4096: continue
                points=[((col-2619.5+px/4096)*span,(6333-row-py/4096)*span) for px,py in ring]
                buildings.append((points,props.get('render_height',6),props.get('render_min_height',0)))
        records.append((col,row,buildings))
    print('Footprints:',sum(len(record[2]) for record in records),flush=True)
    with gzip.open('blocks.gz','wb',compresslevel=2) as stream: pickle.dump(records,stream)
    mosaic.save('streets.png')
    dem=np.zeros((768,768))
    for key in tiles(12):
        _,col,row=key
        rgb=np.asarray(Image.open(path(key))).astype(float)
        start=(row-1582)*256; left=(col-653)*256
        dem[start:start+256,left:left+256]=rgb[:,:,0]*256+rgb[:,:,1]+rgb[:,:,2]/256-32768
    np.save('dem.npy',dem)

if __name__=='__main__': prepare()
