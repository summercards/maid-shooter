"""Original score for Maid Shooter — Neon Overpass / 霓虹高架
150 BPM, F# minor. Rebuild with numpy, scipy, soundfile. No sampled music.
All loops are printed with wrapping ambience, including the off-beat echoes.
"""
from pathlib import Path
from functools import lru_cache
import numpy as np
import soundfile as sf
from scipy import signal

OUT = Path(__file__).resolve().parents[2] / 'tools/audio/v22'
OUT.mkdir(parents=True,exist_ok=True)
S=48000
Q=.4
PI=2*np.pi
rng=np.random.default_rng(92167)
def clock(d):return np.arange(round(S*d))/S
def filt(x,f,typ='lowpass',n=2):
    return signal.sosfilt(signal.butter(n,f,btype=typ,fs=S,output='sos'),x,axis=0)
def norm(x):return x/max(.00001,np.max(abs(x)))
def pitch(k):return 440*2**((k-69)/12)
def noise(t,lo,hi):return norm(filt(rng.standard_normal(len(t)),[lo,hi],'bandpass'))
def env(t,d,a,r):return np.minimum(1,t/a)*np.clip(1-(t-d)/r,0,1)**2
def sine(t,h):return np.sin(PI*t*h)
def saw(p):return p%1*2-1
def pulse(p,w):return np.where(p%1<w,1.,-1.)
def delay(x,d):return np.roll(x,round(d*S),axis=0)
def echo(x,time,vol):return x+vol*delay(x[:,::-1],time)+vol**2*delay(x,time*2)+vol**3*delay(x[:,::-1],time*3)
def room(x,mix):
    # A diffuse, short stereo return. Fold the tail into the next cycle.
    t=clock(1.36)
    z=np.zeros_like(x)
    for ch in range(2):
        h=filt(rng.normal(size=len(t))*np.exp(-t*5.1)*np.clip((t-.018)*90,0,1),[370,5800],'bandpass')
        h/=np.linalg.norm(h)
        z[:,ch]=np.fft.irfft(np.fft.rfft(x[:,ch])*np.fft.rfft(h,n=len(x)))
    return x+z*mix

def kit():
    t=clock(.38)
    kick=np.sin(PI*(50.3*t+3.64*(1-np.exp(-t*49))+.66*(1-np.exp(-t*460))))
    kick=norm(np.tanh(kick*2.0)*np.exp(-t*9.7)+noise(t,1850,9200)*np.exp(-t*290)*.72)*env(t,.205,.0002,.145)
    t=clock(.41)
    sn=(sine(t,174+105*np.exp(-70*t))+.4*sine(t,334))*np.exp(-t*24)
    sn=np.tanh((sn+.36*sine(t,827)*np.exp(-t*110))*1.32)+noise(t,900,12500)*2.2*np.exp(-t*14)
    for i in [.004,.014,.026]:
        sn+=noise(t,870,3900)*1.4*np.exp(-np.maximum(t-i,0)*57)*(t>=i)
    sn=norm(np.tanh(sn*.93))*env(t,.22,.00012,.18)
    t=clock(.63)
    rim=norm((sine(t,923)+.75*sine(t,593)+.2*sine(t,2201))*np.exp(-t*88)+noise(t,760,7300)*np.exp(-t*34))
    def hat(decay):
        s=sum(pulse(t*h,.5) for h in (447,520,683,911,1233,1497))
        return norm((noise(t,5700,15500)+.15*filt(s,7900,'highpass'))*np.exp(-t*decay))*env(t,.4,.0003,.19)
    t2=clock(2.5)
    crash=norm((noise(t2,4600,16700)+.56*noise(t2,1300,8900))*np.exp(-2.4*t2)*env(t2,1.7,.002,.75))
    return kick,sn,rim,hat(63),hat(13),hat(37),crash
K,SN,RIM,CH,OH,SHAKE,CRASH=kit()

@lru_cache(None)
def bass(key,d):
    t=clock(d+.08)
    f=pitch(key)
    p=f*t+.06*(1-np.exp(-t*72))
    tone=np.sin(PI*p)+.36*np.sin(2*PI*p)+.22*np.sin(3*PI*p)
    grit=filt(saw(p*2)+.45*pulse(p, .45),1450)*(.18+.6*np.exp(-t*17))
    return np.tanh(1.75*(tone+grit))*env(t,d,.002,.075)*(.68+.32*np.exp(-t*20))
@lru_cache(None)
def keybed(k,d,kind):
    t=clock(d+(.16 if kind=='pluck' else .42))
    p=pitch(k)*t
    if kind=='pluck':
        v=(np.sin(PI*p+1.63*np.exp(-t*19)*np.sin(2*PI*p))+.22*saw(p+.12)+.2*np.sin(PI*p*3.005))
        return filt(v,6200)*env(t,d,.002,.16)*np.exp(-t*11)
    offset=0 if kind=='left' else .43
    p=p+.009*np.sin(PI*.92*t+offset)
    poly=sum(saw(p*(1+v)+offset+j*.243) for j,v in enumerate((-.012,-.0045,.002,.008)))/2
    return filt(poly,3000)*env(t,d,.034,.42)*(.69+.36*np.exp(-t*6))
@lru_cache(None)
def lead(k,d,bend,voice):
    t=clock(d+.135)
    f=pitch(k)
    vib=.0048*np.sin(PI*5.8*t)*np.clip((t-.055)*9,0,1)
    p=np.cumsum(f*(1+vib+(2**(bend/12)-1)*np.exp(-68*t)))/S
    if voice==1:
        a=.46*pulse(p,.38+.08*np.sin(PI*t*3.1))+.33*saw(p*1.005)+.22*saw(.994*p+.22)
    else:
        a=.41*saw(p)+.34*saw(p*.995+.25)+.27*saw(p*1.009+.14)+.14*pulse(p*.5,.48)
    return np.tanh(filt(a,4600)*1.65)*env(t,d,.006,.13)*(.77+.23*np.exp(-t*14))
@lru_cache(None)
def chug(k,d):
    # Detuned power fifth through a driven amp and band-limited cabinet.
    t=clock(d+.093)
    p=pitch(k)*t+.024*(1-np.exp(-t*198))
    raw=saw(p*.997)+saw(p*1.498+.37)+saw(p*2.006+.22)+.36*saw(p*3.008+.6)
    return filt(np.tanh(filt(raw,2450)*2.6),[190,4200],'bandpass')*env(t,d,.002,.09)*(.19+.81*np.exp(-t*16))

# Bass, pads, and upper answer notes for the progression.
D=(26,[54,57,61,64,69])
E=(28,[52,56,59,62,66])
FS=(30,[54,57,61,68])
CS=(25,[52,56,61,64])
A=(33,[52,57,61,68])
BM=(35,[54,59,62,69])
DOM=(25,[53,56,59,61,68])
# Each tuple is (sixteenth, MIDI note, gate in sixteenths).
a=[[(0,73,2.4),(3,76,1),(5,78,3.6),(10,76,1.4),(12,73,2)],
   [(0,71,2),(3,73,2),(6,71,1),(8,68,4.6),(14,69,1.1)],
   [(0,66,3),(4,69,1),(6,73,3.3),(10,76,1.5),(13,73,2)],
   [(0,68,5),(8,66,1.3),(11,68,1),(14,69,1.4)],
   [(0,73,3),(5,76,1),(6,78,3.5),(10,81,1.5),(13,78,2.5)],
   [(0,80,3.3),(4,78,1),(6,76,2.4),(10,71,2),(13,73,1.8)],
   [(0,69,4.4),(6,73,3),(10,76,1.4),(12,73,2)],
   [(0,68,4),(6,65,2.5),(10,68,1.6),(12,71,1.6),(14,73,1.3)]]
b=[[(0,78,5.3),(6,76,1.4),(8,73,3.8),(13,69,2)],
   [(0,71,3),(4,73,1.8),(7,74,1.7),(10,73,2.8),(14,71,1)],
   [(0,69,3),(4,73,1),(6,76,6),(13,73,2)],
   [(0,71,2),(3,68,2),(6,66,6.7)],
   [(0,78,4.1),(5,76,1),(7,78,2.5),(10,81,4)],
   [(0,83,4.8),(6,81,1.6),(8,80,2),(11,78,1.5),(14,76,1)],
   [(0,78,7),(9,73,2),(12,69,3)],
   [(0,68,2),(3,69,2),(6,68,2),(10,65,3)]]

def write(name,x):
    pk=np.max(abs(x))
    print(name, len(x)/S, 'peak',round(20*np.log10(pk),2),'RMS',round(20*np.log10(np.std(x)),2),flush=True)
    with sf.SoundFile(OUT/(name+'.ogg'),'w',S,2,format='OGG',subtype='VORBIS',compression_level=.43) as handle:
        for i in range(0,len(x),4096):handle.write(x[i:i+4096])
    assert sf.info(OUT/(name+'.ogg')).frames==len(x)
def track(boss):
    prog=([FS,D,A,E,BM,D,FS,DOM] if boss else
          [FS,D,A,E,FS,D,BM,DOM]+[D,E,FS,CS,D,E,A,DOM]+[FS,D,A,E,D,E,FS,DOM]+[BM,CS,D,E,BM,D,E,DOM])
    n=len(prog)*76800
    def layer():return np.zeros((n,2),np.float32)
    drums,low,pad,arp,riff,solo=map(lambda _:layer(),range(6))
    duck=np.ones(n)
    def put(dest,s,x,g,pan=0):
        j=round(s*.1*S)%n
        val=x[:,None]*np.array([np.sqrt(1-pan),np.sqrt(1+pan)])*g
        end=min(n-j,len(x))
        dest[j:j+end]+=val[:end]
        if end<len(x):dest[:len(x)-end]+=val[end:]
    for bar,(root,notes) in enumerate(prog):
        h=bar%8
        step=bar*16
        intense=boss or 16<=bar<24
        half=not boss and (24<=bar<28 or bar<2)
        fill=h==7
        drop=fill and not boss
        kick=[0,6,10] if half else ([0,3,8,10] if boss and bar%2 else [0,4,8,12])
        if h in (3,6):kick+=[14]
        if fill:kick=[0,4,8,11] if boss else [0,4,8]
        for i in kick:
            put(drums,step+i,K,.66 if i%4==0 else .52)
            j=(step+i)*4800
            shape=1-.78*np.exp(-clock(.20)*15)
            duck[j:j+len(shape)]=np.minimum(duck[j:j+len(shape)],shape)
        for i in ([8] if half else [4,12]):
            put(drums,step+i,SN,.48)
        if h%2:put(drums,step+10.08,SN,.1,-.28)
        if fill:
            for i in [6,9,10,11,12,12.5,13,13.5]:
                put(drums,step+i,SN,.12+(i-6)*.028,(i-10)*.13)
        if h==3:put(drums,step+15,SN,.21,.24)
        for i in range(16):
            if drop and i>=14:break
            if i%2==0:
                openhat=i%4==2 and not half
                put(drums,step+i+.014,OH if openhat else CH,.162 if openhat else .11,-.34)
            elif not half:put(drums,step+i+.08,SHAKE,.064 if i%4==3 else .039,.46)
            if i in [3,6,11,14] and h in (2,3,6):put(drums,step+i+.05,RIM,.105,.42)
        if h==0 or h==4 and intense:put(drums,step,CRASH,.226,.28)
        if h==7 or h==3 and intense:
            t=clock(1.51)
            put(drums,step,noise(t,1800,8700)*(t/1.51)**2*env(t,1.37,.01,.14),.23,-.18)
        seq=[(0,5),(6,1.7),(9,3),(14,1.3)] if half else [(0,2),(2.55,1),(4,1.25),(6,1.65),(8,2.3),(11,1.2),(12.6,1.1),(14,1.43)]
        for j,(i,d) in enumerate(seq):
            if drop and i>=13:break
            k=root+12 if i in (11,2.55) and h%2 else root
            put(low,step+i,bass(k,d*.1),.348)
            if intense or bar>=28 or (i in (0,6,11) and bar>=4):
                for side in [-1,1]:
                    put(riff,step+i+.058*side,chug(k+12,min(d*.10,.22)),.135 if intense else .093,side*.67)
        for k in notes:
            for pan in [-.88,.88]:
                put(pad,step,keybed(k,1.27 if drop else 1.52,'left' if pan<0 else 'right'),.086,pan)
        for idx,i in enumerate([0,3,6,8,10,12,14,15] if not half else [0,6,9,14]):
            if drop and i>=12:continue
            k=notes[[0,2,1,3,2,1,2,3][idx]%len(notes)]+12
            put(arp,step+i,keybed(k,.13,'pluck'),.155 if not intense else .10,.53*(-1)**idx)
        phrase=(b if intense else a)[h]
        if not boss and bar<8:
            phrase=[] if h in (0,1,4,5) else a[h][:3]
        if 24<=bar<28:phrase=[(0,notes[2]+12,6),(10,notes[1]+12,2)]
        for i,k,d in phrase:
            if boss and h==4:k-=2
            put(solo,step+i,lead(k,d*.1,-2 if d>2.2 else 0,int(intense)),.22 if intense else .19)
            if intense and d>2:
                put(solo,step+i+.086,lead(k-12,d*.094,0,0),.093,-.26)
    # Phase-locked rhythm and lead stems. Transition intensity is set in-game.
    bed=(room(drums,.072)+low*duck[:,None]+room(pad,.195)*(.29+.71*duck[:,None])+echo(arp,.30,.4)*.86)
    top=room(echo(solo,.30,.34),.17)+riff*.92
    bed=filt(bed,31,'highpass')
    top=filt(top,130,'highpass')
    if boss:write('redline',.935*np.tanh((bed+top)*1.13))
    else:
        write('overpass',.922*np.tanh(bed*1.19))
        write('lights',.92*np.tanh(top*1.19))
if __name__=='__main__':
    track(False)
    track(True)
