import math, pathlib, subprocess, json, concurrent.futures, time

def tile(lon, lat, zoom):
    scale = 2**zoom
    return (lon+180)/360*scale, (1-math.asinh(math.tan(math.radians(lat)))/math.pi)*scale/2

def tiles(zoom):
    west, north = tile(-122.535,37.84,zoom)
    east, south = tile(-122.348,37.704,zoom)
    for col in range(int(west),int(east)+1):
        for row in range(int(north),int(south)+1):
            yield zoom,col,row

def path(key):
    return pathlib.Path('tiles') / ('%s-%s-%s'%key)

if __name__=='__main__':
    pathlib.Path('tiles').mkdir(exist_ok=True)
    source=json.loads(subprocess.check_output(['curl','-fsSL','https://tiles.openfreemap.org/planet']))['tiles'][0]
    print(source,flush=True)
    def fetch(key):
        zoom,col,row=key
        url=(source if zoom==14 else 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png').format(z=zoom,x=col,y=row)
        target=path(key)
        if target.exists() and target.stat().st_size: return
        time.sleep(.25)
        subprocess.run(['curl','--compressed','-fsSL','--max-time','25','--retry','3',url,'-o',str(target)],check=True)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        horizon=[(10,col,row) for col in range(162,166) for row in range(394,398)]
        list(pool.map(fetch,[*tiles(12),*tiles(14),*horizon]))
