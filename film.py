import subprocess
import time
import wave
from pathlib import Path

import cv2
import numpy as np
from tour import shots, steps, frames

width, height = 1280, 720
rate = 24
duration = frames * len(shots) / rate
grid = np.indices((height, width), dtype=np.float32)[::-1].transpose(1, 2, 0)
flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
cv2.setNumThreads(3)


def score():
    frequency = 44100
    sound = np.zeros((int(duration*frequency), 2))
    chords = [(38,57,61,64,69), (33,52,59,61,68), (35,54,57,62,66), (31,50,57,59,66), (38,54,57,61,64)]
    for bar, chord in enumerate(chords*2):
        for voice, pitch in enumerate(chord):
            start = int((5*bar + voice*.18)*frequency)
            clock = np.arange(min(len(sound)-start, 9*frequency))/frequency
            envelope = np.sin(np.pi*clock/9)**2
            tone = 440 * 2**((pitch-69)/12)
            for channel in range(2):
                phase = 2*np.pi*(tone+channel*.14)*clock
                pad = np.sin(phase)+.19*np.sin(2*phase+.35*np.sin(clock))
                bell = np.sin(phase*2)*np.exp(-clock*1.6)*np.minimum(1,clock*26)
                sound[start:start+len(clock),channel] += pad*envelope + bell*.45
    sound *= np.clip((duration-np.arange(len(sound))/frequency)/4,0,1)[:,None]
    with wave.open('flight.wav', 'wb') as track:
        track.setparams((2,2,frequency,0,'NONE','NONE'))
        track.writeframes((sound*(19500/np.max(np.abs(sound)))).astype('<i2').tobytes())


def read(index, step):
    path = Path(f'flight-6/{index}-{step}.png')
    for attempt in range(180):
        if path.exists() and path.read_bytes().endswith(b'IEND\xaeB`\x82'):
            image = cv2.imread(str(path))
            if image is not None:
                return image
        time.sleep(1)
    raise TimeoutError(path)


def interpolate(first, last):
    gray = [cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) for image in (first,last)]
    forward = flow.calc(*gray,None)
    reverse = flow.calc(*gray[::-1],None)
    for offset in range(frames//steps):
        fraction = offset*steps/frames
        left = cv2.remap(first,grid-forward*fraction,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        right = cv2.remap(last,grid-reverse*(1-fraction),None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        yield cv2.addWeighted(left,1-fraction,right,fraction,0)


def compose(image, index, number):
    overlay = image.copy()
    label = shots[index][0].upper()
    overlay[536:,:] = overlay[536:,:] * np.linspace(1,.26,184)[:,None,None]
    cv2.line(overlay,(62,599),(102,599),(75,105,255),4)
    cv2.putText(overlay, f'SF  /  {index+1:02}', (119,605), cv2.FONT_HERSHEY_SIMPLEX,.55,(245,246,250),1,cv2.LINE_AA)
    cv2.putText(overlay,label,(60,654),cv2.FONT_HERSHEY_DUPLEX,1.13,(255,255,255),2,cv2.LINE_AA)
    alpha = np.clip(min(number/10,(89-number)/16),0,1)
    if index == len(shots)-1 and number > 84:
        cv2.putText(overlay,'Map data (c) OpenStreetMap contributors / ODbL   +   USGS / USDA   +   Terrain Tiles   +   Poly Haven',(56,680),cv2.FONT_HERSHEY_SIMPLEX,.58,(255,255,255),1,cv2.LINE_AA)
        alpha = min(1,(number-84)/9)
    fade = min(1,(index*frames+number)/14, (frames*(len(shots)-index)-number)/20)
    return cv2.addWeighted(image,(1-alpha)*fade,overlay,alpha*fade,0)


if __name__ == '__main__':
    score()
    command = 'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1280x720 -r 24 -i - -i flight.wav -c:v libx264 -threads 4 -preset medium -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart docs/flight.mp4'
    with subprocess.Popen(command.split(),stdin=subprocess.PIPE) as encoder:
        for index, shot in enumerate(shots):
            first = read(index,0)
            for step in range(steps):
                last = read(index,step+1)
                for offset, image in enumerate(interpolate(first,last)):
                    encoder.stdin.write(compose(image,index,step*frames//steps+offset).tobytes())
                first = last
            print(shot[0],flush=True)
    if encoder.returncode:
        raise RuntimeError('Encoding failed')
