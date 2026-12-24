"""女仆射击 • Full Throttle / 油门到底
Original arrangement in F# minor, 168 BPM. Written for two driven rhythm
guitars, a lead pair, octave bass and a sampled acoustic drum kit.

Guitar notes: FreePats FSBS (CC0 1.0), clean bridge, SFZ/FLAC small version
https://freepats.zenvoid.org/ElectricGuitar/clean-electric-guitar.html
Kit credits and renderer are in kit.py. No prerecorded music or loops.
"""
from pathlib import Path
from functools import lru_cache
import os,hashlib,re,subprocess
import numpy as np
import soundfile as sf
from scipy import signal as dsp

work=Path(os.environ.get('ROCK_DIR','/tmp/beat23'))
work.mkdir(exist_ok=True,parents=True)
out=Path(__file__).resolve().parents[2]/'public/audio'
sr=48000
six=60/168/4
bar=16*six
rng=np.random.default_rng(2308)
pack=work/'guitar.7z'
url='https://github.com/freepats/electric-guitar-FSBS-clean/releases/download/2026-08-07/EGuitarFSBS-clean-bridge-small-SFZ+FLAC-20260807.7z'
if not pack.exists():subprocess.run(['curl','-fsSL','--retry','3',url,'-o',str(pack)],check=True)
assert hashlib.sha256(pack.read_bytes()).hexdigest()=='07c8cdf94dc9b4875ff6c43e51440d84f939a45530060c0761093a56d4a1f032'
if not list(work.glob('EGuitarFSBS*/*.sfz')):
    subprocess.run(['bsdtar','-xf',str(pack),'-C',str(work)],check=True)
sfz=next(work.glob('EGuitarFSBS*/*.sfz'))
bank={}
for center,path in re.findall(r'pitch_keycenter=(\d+)[^<]*?sample=(.+)',sfz.read_text()):
    v,rate=sf.read(sfz.parent/path.strip())
    at=np.where(np.abs(v)>.075)[0][0]
    v=dsp.resample_poly(v[max(0,at-72):at+rate*5],160,147)
    bank[int(center)]=v/np.std(v[:12500])*.22

def filt(x,f,kind='lowpass',n=2):
    return dsp.sosfilt(dsp.butter(n,f,kind,fs=sr,output='sos'),x,axis=0)

def shapeEQ(x,mid,q,db):
    b,a=dsp.iirpeak(mid,q,fs=sr)
    return x+(10**(db/20)-1)*dsp.lfilter(b,a,x,axis=0)

def amp(x,channel):
    # Two cabinets, separate mic positions and soft clipping stages.
    x=filt(x,96 if channel!=2 else 159,'highpass')
    x=shapeEQ(x,1450,1.1,4.6)
    y=np.tanh(x*5.3+.06)
    y=filt(y,62,'highpass')
    y=np.tanh(2.3*filt(y,5750))
    y=shapeEQ(y,186 if channel==0 else 225,1.1,3)
    y=shapeEQ(y,466,.68,-4.5)
    y=shapeEQ(y,2880,1.23,3.5 if channel!=2 else .7)
    y=shapeEQ(y,4090,3,-3.7)
    return filt(y,[88 if channel!=2 else 230,5400 if channel==1 else 4910],'bandpass',4)

def pick(k,t,cents=0,bend=0,vib=0):
    center=min(bank,key=lambda n:abs(n-k))
    shake=vib*np.sin(2*np.pi*t*5.66)*np.clip((t-.087)*9,0,1)
    pitch=k+(cents/100)+shake-bend*np.exp(-t*24)
    idx=np.cumsum(2.0**((pitch-center)/12))
    wave=bank[center]
    return np.interp(idx,np.arange(len(wave)),wave,right=0.)

def env(t,d,release=.03):
    return np.minimum(1,t/.0011)*np.clip((d-t)/release,0,1)**1.2

@lru_cache(None)
def stroke(k,ln,channel,mute,up):
    dur=ln*six+.023
    t=np.arange(round(sr*dur))/sr
    cents=[-5,6][channel]+up*1.8
    v=np.zeros_like(t)
    for j,interval in enumerate([0,7,12]):
        delay=.0042*(j if not up else 2-j)+channel*.001*j
        r=pick(k+interval,np.maximum(0,t-delay),cents+j*.85)
        v+=(t>=delay)*r*[1,.77,.52][j]
    if mute:v=filt(v,1800)*np.exp(-t*11)
    x=amp(v,channel)*env(t,dur,.026)
    return x*(np.exp(-t*7.4) if mute else (.76+.24*np.exp(-5*t)))

@lru_cache(None)
def bass(k,ln,up):
    dur=ln*six+.03
    t=np.arange(round(sr*dur))/sr
    low=pick(k,t,-2 if up else 1)
    body=filt(low,380)
    click=filt(low,[550,2300],'bandpass')
    return filt(np.tanh(body*5.7+click*2),[36,3400],'bandpass')*env(t,dur,.04)

def solo(k,ln,bend,voice):
    dur=ln*six+.043
    t=np.arange(round(sr*dur))/sr
    v=pick(k,t,-4 if voice else 2,bend,.12)
    return amp(v*1.8,2)*env(t,dur,min(.086,dur*.34))

def room(a,level,decay=.81):
    n=len(a)
    t=np.arange(round(decay*sr))/sr
    y=a.copy()
    for k in range(2):
        h=rng.normal(size=len(t))*np.exp(-t*6/decay)*np.clip((t-.013)*145,0,1)
        h=filt(h,[320,4900],'bandpass')
        h/=np.linalg.norm(h)
        y[:,k]+=np.fft.irfft(np.fft.rfft(h,n=n)*np.fft.rfft(a[:,k]),n=n)*level
    return y

def level(a,target):
    return (a-np.mean(a,axis=0))*10**(target/20)/np.std(a)

def save(name,arr,target):
    # Gentle glue and retain drum transients. Leave headroom between stems.
    a=level(arr,target)
    a=.945*np.tanh(a/.945)
    a=level(a,target)
    if np.max(abs(a))>.988:a*=.988/np.max(abs(a))
    print(name, len(a),20*np.log10(np.std(a)),np.max(abs(a)),flush=True)
    with sf.SoundFile(out/(name+'.ogg'),'w',sr,2,format='OGG',subtype='VORBIS',compression_level=.55) as f:
        for i in range(0,len(a),4096):f.write(a[i:i+4096])
    assert sf.info(out/(name+'.ogg')).frames==len(a)
    return a

# Root notes of open and drop-tuned power chords.
F,D,A,E,B,C=42,38,45,40,47,49
intro=[F,D,A,E]
verse=[F,F,D,E,F,A,B,C]
chorus=[D,E,F,A,D,E,B,C]
half=[B,D,F,C]
bridge=[F,F,E,E,D,D,B,C]
finish=[D,E,F,A,B,D,E,C]
battle=[F,D,E,C,F,A,D,E,B,D,E,C]
# (position in sixteenths, pitch, length, bend in semitones)
call=[
 [(0,73,2.2,1),(3,76,1.7,0),(6,78,5.7,2),(12,76,1.6,0),(14,73,1.45,0)],
 [(0,71,3.7,0),(4,73,1.3,0),(6,71,1.8,0),(8,68,4.55,.5),(13,69,2.3,0)],
 [(0,66,4.8,1),(6,69,1.7,0),(8,73,3.8,0),(12,76,1.5,0),(14,78,1.45,0)],
 [(0,81,6.7,2),(8,76,2.3,0),(11,73,1.45,0),(13,69,2.3,.5)],
 [(0,73,2.4,0),(3,76,1.9,0),(6,78,3,1),(10,81,2,0),(12,78,3.7,0)],
 [(0,80,3.6,2),(4,78,1.7,0),(6,76,4,0),(11,71,2,0),(13,73,2.5,0)],
 [(0,74,4.8,0),(5,73,1.2,0),(7,71,2.2,.2),(10,69,2,0),(13,66,2.6,0)],
 [(0,68,6.4,2),(8,65,2,0),(10,68,1.5,0),(12,71,1.7,0),(14,73,1.6,0)]]
answer=[
 [(0,66,6.7,1),(8,69,1.4,0),(10,71,1.8,0),(12,73,3.4,1)],
 [(0,74,8,0),(9,73,2.2,0),(12,69,3,0)],
 [(0,68,3.5,0),(4,71,1.4,0),(6,73,3,0),(10,71,2,0),(12,68,3.5,0)],
 [(0,65,5.6,1),(6,68,1.7,0),(8,73,5.5,2)]]
def render(boss):
    chords=battle if boss else intro+verse+chorus+half+bridge+finish
    n=round(sr*bar*len(chords))
    guitars=np.zeros((n,2))
    low=np.zeros((n,2))
    lead=np.zeros((n,2))
    def put(buf,time,sound,amp=1,pan=0):
        i=round(time*sr)%n
        y=sound[:,None]*amp*np.sqrt([1-pan,1+pan])
        m=min(n-i,len(y))
        buf[i:i+m]+=y[:m]
        if m<len(y):buf[:len(y)-m]+=y[m:]
    for i,root in enumerate(chords):
        start=i*bar
        refrain=not boss and (12<=i<20 or i>=32)
        quiet=not boss and 20<=i<24
        end=i in ([3,7,11] if boss else [3,11,19,23,31,39])
        # Muted low eighths answer open, syncopated power chords.
        if i<4 and not boss:
            grid=[0,3,6,10,12,14]
            open_at=[0,3,6,10]
        elif refrain:
            grid=[0,3,6,8,10,12,14] if i%2==0 else [0,2,4,6,8,11,14]
            open_at=[0,3,6,8,11,12] if i%2==0 else [0,4,6,8,11,14]
        elif quiet:
            grid=[0,3,6,8,11,14] if i%2 else [0,6,8,10,11,14]
            open_at=[0,6,11]
        elif boss:
            grid=[0,1,2,4,6,8,9,10,12,14] if i%2==0 else [0,2,3,5,6,8,10,11,13,14]
            open_at=[0,4,6,8,11,12,14]
        else:
            grid=[0,2,4,6,7,8,10,12,14] if i%2==0 else [0,2,3,5,6,8,11,12,14]
            open_at=[0,6,10,14] if i%2==0 else [0,3,8,11,14]
        if end:grid=[x for x in grid if x<12]+([12] if i!=39 else [])
        for j,at in enumerate(grid):
            mute=at not in open_at
            ln=(grid[j+1] if j+1<len(grid) else 16)-at
            ln=min(ln,1.15) if mute else ln-.09
            key=root
            if at>=12 and i in [4,8,24,26,28]:key=root+3 if at==12 else root+5
            if at==11 and i%2==1 and not refrain and root==F:key+=7
            if at>=12 and end:key=37
            for side in range(2):
                ampvol=rng.uniform(.89,1.05)*(.85 if mute else 1)
                delay=(.004 if side==0 else .014)+rng.uniform(-.003,.003)
                put(guitars,start+at*six+delay,stroke(key,ln,side,mute,j%2),ampvol,[-.84,.84][side])
            put(low,start+at*six+.003,bass(key-12,max(ln,1.48),j%2),.95 if mute else 1)
        if boss:melody=(answer[i] if i<4 else call[i-4])
        elif refrain:melody=call[(i-12)%8] if i<20 else call[i-32]
        elif i in (2,3,6,7,10,11,26,27,30,31):melody=answer[i%4]
        elif i in (20,21,22,23):melody=[(0,root+24,6.8,1.4),(10,root+19,4,0)]
        else:melody=[]
        for at,k,ln,bend in melody:
            if 20<=i<24 and not boss:k-=12
            put(lead,start+at*six+.009,solo(k,ln,bend,0),1,-.09)
            if (i>=32 or boss) and ln>=2:
                harmony={66:62,68:64,69:66,71:68,73:69,74:71,76:73,78:74,80:76,81:78,65:61}
                put(lead,start+at*six+.021,solo(harmony[k],ln,bend,1),.57,.53)
    drumfile=work/('boss-kit.wav' if boss else 'kit.wav')
    sf.write(work/('last-solo.wav' if boss else 'guitars.wav'),level(guitars,-15)+level(low,-16)+level(lead,-20),sr,subtype='FLOAT')
    if not drumfile.exists():print('Wait for',drumfile);return
    kit,rate=sf.read(drumfile,always_2d=True)
    assert rate==sr and len(kit)==n,(len(kit),n)
    bed=level(kit,-15.2)+level(room(guitars,.097),-16.8)+level(low,-17.3)
    solos=room(lead,.20,1.16)
    solos+=.16*np.roll(solos[:,::-1],round(six*sr*3),axis=0)
    solos=level(solos,-19.6)
    if boss:
        save('burnout',bed+solos*.93,-12.9)
    else:
        rhythm=save('clutch',bed,-12.9)
        top=save('solo',solos,-19.6)
        sf.write(work/'listen.wav',rhythm*.72+top*.77,sr,subtype='FLOAT')
if __name__=='__main__':
    render(False)
    render(True)
