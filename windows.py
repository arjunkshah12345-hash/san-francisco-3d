from PIL import Image, ImageDraw
import random

random.seed(415)
for style in range(4):
    image=Image.new('RGB',(1536,2048));paint=ImageDraw.Draw(image)
    light=Image.new('RGB',image.size);lamps=ImageDraw.Draw(light)
    frame=[(56,68,79),(127,143,150),(188,178,160),(207,193,169)][style]
    for floor in range(32):
        middle=floor*64
        office=random.choice([(255,173,96),(255,211,150),(255,221,179),(185,221,255)])
        active=random.random()<[.45,.5,.38,.26][style]
        paint.rectangle((0,middle,1536,middle+63),frame)
        paint.line((0,middle,1536,middle),fill=(25,34,38),width=2)
        paint.line((0,middle+3,1536,middle+3),fill=(180,184,186),width=1)
        for unit in range(32):
            origin=unit*48;lit=random.random()<(.45 if active else .038)
            pad=[1,2,6,10][style];left=origin+pad;right=origin+47-pad
            top=middle+[5,9,10,12][style];bottom=middle+[57,51,52,49][style]
            tint=random.uniform(.66,1.22)
            paint.rectangle((left-1,top-2,right+1,bottom+2),(18,27,33))
            paint.rectangle((left,top,right,bottom),tuple(int(value*tint) for value in (46,71,87)))
            if lit:
                brightness=random.uniform(.19,.97)
                lamps.rectangle((left,top,right,bottom),tuple(int(value*brightness) for value in office))
                lamps.rectangle((left+3,top+3,right-3,top+5),office)
            if random.random()<.56:
                blind=random.randint(top+3,bottom-2)
                paint.rectangle((left,top,right,blind),(79,95,102))
                for offset in range(top,blind,3):
                    paint.line((left,offset,right,offset),(55,67,74));lamps.line((left,offset,right,offset),(30,23,18))
            for offset in range(random.randint(1,5)):
                start=random.randint(left,right-5);sill=bottom-random.randint(2,14)
                lamps.rectangle((start,sill,min(right,start+random.randint(3,13)),bottom),(6,6,5))
                paint.rectangle((start,sill,min(right,start+6),bottom),(30,44,56))
            if style!=1:
                paint.line((origin+24,top,origin+24,bottom),frame,width=2)
                lamps.line((origin+24,top,origin+24,bottom),(0,0,0),width=2)
            paint.line((left-1,bottom+2,right+1,bottom+2),fill=(166,171,169))
    image.save(f'panes-{style}.png');light.save(f'lamps-{style}.png')
