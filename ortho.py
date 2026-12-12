from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
import subprocess

service='https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage'
root=Path('ortho');root.mkdir(exist_ok=True)
step=40075016.68557849/16384
def regional():
    limits=[(2619.5+offset-8192)*step for offset in (-19,19)]
    northing=[(8192-6333+offset)*step for offset in (-19,19)]
    bounds=','.join(str(value) for value in (limits[0],northing[0],limits[1],northing[1]))
    url=f'{service}?bbox={bounds}&bboxSR=3857&imageSR=3857&size=3980,3980&format=jpg&compressionQuality=95&f=image'
    subprocess.run(['curl','-fsSL','--retry','2','--max-time','100',url,'-o','Region.jpg'],check=True)
    with Image.open('Region.jpg') as photo:photo.resize((360,360)).save('region-check.jpg')
def retrieve(key):
    col,row=key
    left=(2615-8192+col*2.25)*step;top=(8192-6329-row*2)*step
    bounds=','.join(f'{value:.4f}' for value in (left,top-2*step,left+2.25*step,top))
    url=f'{service}?bbox={bounds}&bboxSR=3857&imageSR=3857&size=3456,3072&format=jpg&compressionQuality=93&f=image'
    target=root/f'{col}-{row}.jpg'
    if not target.exists():
        subprocess.run(['curl','-fsSL','--retry','3','--max-time','110',url,'-o',str(target)],check=True)
    with Image.open(target) as patch:
        assert patch.size==(3456,3072)
        print(target,patch.resize((1,1)).getpixel((0,0)),flush=True)
    return target

if __name__=='__main__':
    regional()
    keys=[(col,row) for row in range(4) for col in range(4)]
    with ThreadPoolExecutor(4) as workers:list(workers.map(retrieve,keys))
    atlas=Image.new('RGB',(13824,12288))
    for col,row in keys:
        with Image.open(root/f'{col}-{row}.jpg') as patch:atlas.paste(patch,(col*3456,row*3072))
    atlas.resize((720,640)).save('ortho-check.jpg');atlas.save('Peninsula.jpg',quality=95)
