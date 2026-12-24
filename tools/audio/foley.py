"""Original Maid Shooter Foley. Rebuild with Python, numpy, scipy and soundfile.

Make a single seekable 48 kHz mono sprite. Times are exact integer sample cuts.
All voices are synthesized here; there are no third-party samples.
"""
import io
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal as dsp

root = Path(__file__).resolve().parents[2]
sr = 48000
tau = 2*np.pi
rng = np.random.default_rng(53387)
def time(length):
    return np.arange(round(length*sr))/sr

def rms(x):
    return np.sqrt(np.mean(x*x))

def band(x,lo,hi):
    sos = dsp.butter(2,[lo,hi],btype='bandpass',fs=sr,output='sos')
    return dsp.sosfilt(sos,x)

def noise(t,lo,hi):
    s = band(rng.normal(size=len(t)),lo,hi)
    return s/rms(s)

def sine(freq, phase=0):
    return np.sin(tau*np.cumsum(freq)/sr + phase)

def env(t,attack,decay,delay=0):
    a = np.maximum(t-delay,0)
    return (1-np.exp(-a/attack))*np.exp(-a/decay)

def curve(t,*values):
    return np.interp(t,values[::2],values[1::2])

def delay(sig,sec):
    i = round(sec*sr)
    return np.pad(sig[:-i],(i,0))

def edge(sig,dur=.014):
    i = round(dur*sr)
    sig[-i:] *= np.linspace(1,0,i)**2
    return sig

def pop(t,at,low,snap,decay):
    """A blow with a fast downward pitch transient."""
    return env(t,.00055,decay,at)*sine(low+snap*np.exp(-np.maximum(0,t-at)/(.35*decay)))

def ping(t,at,hz,dur):
    # Two off-axis body modes make the ringing detune as it decays.
    return (np.sin(t*tau*hz)+.52*np.sin(t*tau*hz*1.023+2)+.36*np.sin(t*tau*hz*1.63))*env(t,.0002,dur,at)

def clack(t,at,f=1):
    body = .65*ping(t,at,f*1474,.007)+.34*ping(t,at,f*3023,.011)
    rough = noise(t,1060*f,7200*f)*env(t,.00012,.0035,at)
    return body+rough+.46*delay(rough,.0028)

def reflections(x,amount):
    dull = band(x,160,3200)
    return x+amount*(delay(dull,.0194)-.72*delay(dull,.0327)+.55*delay(dull,.063)+.25*delay(dull,.103))

def gun(size):
    """Fast pressure spike, expanding gas, street slap, cycling metal action."""
    t = time(round(.255*size,3))
    pitch = rng.uniform(.95,1.045)/size
    ts = t*pitch
    spike = 1.45*(1-ts/.00088)*np.exp(-ts/.00077)
    shock = pop(ts,0,91*pitch,222*pitch,.019)
    thump = noise(t,100*pitch,335*pitch)*env(ts,.0007,.024)
    bark = noise(t,370*pitch,1760*pitch)*env(ts,.00015,.014)
    crack = noise(t,1900*pitch,7860*pitch)*env(ts,.00009,.0056)
    body = np.tanh(2.6*spike + 1.43*shock + .94*thump + .76*bark + .62*crack)
    body += .18*noise(t,510,2600)*env(ts,.002,.034,.013)
    body += .16*noise(t,118,545)*env(ts,.006,.051,.02)
    body = reflections(body,.26)
    bolt = .34*clack(t,.005,1.15*pitch)+.28*clack(t,.038*size,pitch)
    bolt += .18*clack(t,.066*size,.72*pitch)+.05*ping(t,.047*size,2711,.029)
    return edge(band(np.tanh(body+bolt),60,11300))

def metal():
    t=time(.146)
    clang = .54*ping(t,.0002,870,.027)+.42*ping(t,0,1825,.036)+.23*ping(t,0,3244,.021)
    ricochet = .14*sine(1320+900*np.exp(-t/.008))*env(t,.0006,.024)
    return edge(np.tanh(clang+ricochet+clack(t,0,1)+.38*pop(t,0,278,675,.015)))

def flesh(big):
    t=time(.288 if big else .126)
    hit=1.3*pop(t,0,79,283,.032) + .66*noise(t,220,1270)*env(t,.0004,.019)
    hit+=.55*noise(t,1750,5140)*env(t,.0004,.007)
    # Wet impacts scatter into separate small splats.
    wet=noise(t,880,3870)
    for i in range(18 if big else 6):
        at=rng.exponential(.042 if big else .014)+.006
        hz=rng.uniform(295,890)
        hit+=rng.uniform(.11,.31)*(pop(t,at,hz,hz*2,.005)+wet*env(t,.0004,.004,at))
    if big:
        hit+=.6*noise(t,102,790)*env(t,.006,.043,.011)
        hit+=.6*pop(t,.029,60,149,.048)
        hit+=.22*noise(t,1400,3700)*env(t,.005,.032,.033)
    return edge(np.tanh(hit*1.6))

def blast():
    t=time(.87)
    x = .94*pop(t,0,46,160,.093)
    x += .75*noise(t,42,169)*env(t,.001,.171)
    x += .76*noise(t,165,1320)*env(t,.0006,.067)
    x += .55*noise(t,1600,8800)*env(t,.0001,.016)
    x += .28*noise(t,285,3500)*env(t,.001,.056,.03)
    x += .24*noise(t,68,360)*env(t,.021,.142,.06)
    gravel=noise(t,940,4530)
    for at in rng.uniform(.063,.53,36):
        x+=.11*gravel*env(t,.00022,.007,at)*np.exp(-at/.31)
    return edge(reflections(np.tanh(1.81*x),.35),.075)

def crash():
    t=time(.68)
    x = 1.1*pop(t,0,69,196,.081)+noise(t,71,298)*env(t,.0009,.093)
    x += noise(t,220,3300)*env(t,.0002,.031)
    x += .56*noise(t,377,2480)*env(t,.001,.064,.023)
    x += .5*ping(t,0,348,.081)+.31*ping(t,.022,721,.093)
    x += .32*clack(t,.105,.55)
    for at in rng.uniform(.026,.42,29):
        x += .1*ping(t,at,rng.uniform(1980,5360),.028)*np.exp(-at/.27)
    return edge(reflections(np.tanh(x*1.65),.27))

def monster(boss):
    """Irregular glottal pulses plus turbulent air in a changing vocal tract."""
    t=time(1.66 if boss else .87)
    p=t/t[-1]
    contour=curve(p,0,48,.14,118,.26,89,.33,98,.5,75,.67,68,.91,37,1,27)
    hz=contour*(.78 if boss else 1.21)
    hz*=1+.093*noise(t,8,43)+.042*noise(t,25,340)
    phase=np.cumsum(hz)/sr
    throat=dsp.sawtooth(phase*tau,.17)*(.8+.33*np.sin(phase*np.pi)+.2*noise(t,17,58))
    throat+=.4*np.sin(tau*phase*.489+.33)+.21*noise(t,170,3900)
    throat=np.tanh(1.4*throat)
    def vowel(formants):
        y=0
        for center,width,level in formants:
            z=band(throat,center-width,center+width)
            y=y+level*z/rms(z)
        return y
    aa=vowel([(581,104,1),(1130,99,.66),(2140,320,.3)])
    oo=vowel([(307,102,1),(714,105,.6),(1650,290,.26)])
    mouth=curve(p,0,0,.16,1,.32,.64,.41,.95,.71,.13,1,0)
    vocal=throat*.91+.39*(aa*mouth+oo*(1-mouth))
    x=np.tanh(vocal*1.3)*curve(p,0,0,.06,.47,.15,1,.34,.75,.43,.88,.72,.59,.94,.09,1,0)
    x+=.072*noise(t,500,1960)*curve(p,0,0,.08,1,.35,.6,.82,.97,1,0)
    if boss:
        x+=.27*delay(band(x,95,1080),.049)+.3*noise(t,51,156)*env(t,.19,.65)
    return edge(band(reflections(x,.21),43,5000),.14)

def engine(launch):
    # Render extra road for a seamless 260 ms constant-power overlap.
    t=time(1.8 if launch else 3.46)
    if launch:
        hz=curve(t,0,7,.12,9,.225,18,.34,16,.68,34,.91,47,1.06,48,1.14,32,1.63,48,1.8,51)
    else:
        hz=35.5+1.8*np.sin(t*2.1)+.7*np.sin(t*4.25)
    hz *= 1+.008*noise(t,3,14)+.013*noise(t,20,57)
    phase=np.cumsum(hz)/sr
    fire=np.zeros_like(t)
    # Irregular four-stroke pulse groups in the two cylinder banks.
    shape=[1,.54,.75,.36,.93,.51,.58,.72]
    for i,v in enumerate(shape):
        step=(phase*4-i-rng.uniform(-.068,.068))%8
        fire+=v*(np.exp(-step*7)-.43*np.exp(-step*1.6))
    fire *= 1+.14*noise(t,14,106)
    rpm=band(fire,48,990)
    exhaust=band(fire,71,237)
    crank=.29*np.sin(phase*tau*2)+.093*np.sin(phase*tau*2.5)
    x=np.tanh(rpm*2.86+exhaust*1.9+crank)
    x+=.18*noise(t,96,358)*(.44+np.abs(x))
    x+=.13*noise(t,640,1780)*(.21+3*fire)
    x+=.069*noise(t,337,3544)
    x+=.089*noise(t,31,115)
    if launch:
        x*=curve(t,0,0,.1,.2,.21,.09,.24,1,.43,.59,.89,1,1.11,.53,1.19,.86,1.55,1.2,1.8,0)
        x+=.57*pop(t,.187,56,177,.081)
        x+=.75*clack(t,0,.57)+.57*clack(t,.075,.44)+.33*clack(t,1.063,.68)
        x+=.42*noise(t,209,1242)*env(t,.018,.087,.06)
        return edge(band(np.tanh(x),38,4730),.062)
    x=band(np.tanh(x),38,3910)
    n=round(.26*sr)
    # Cut in the middle of a continuous sound, not at either fade endpoint.
    blend=np.linspace(0,np.pi/2,n)
    x[:n]=np.cos(blend)*x[-n:]+np.sin(blend)*x[:n]
    return np.roll(x[:-n],-n//2)

def swerve():
    t=time(.55)
    sweep=curve(t,0,0,.095,.53,.177,1,.348,.5,.46,.22,.55,0)
    tone=curve(t,0,670,.121,1280,.183,1150,.37,718,.55,627)
    tone*=1+.036*noise(t,15,76)+.024*noise(t,53,235)
    rubber=.16*sine(tone)+.066*sine(tone*1.546)
    skid=.19*noise(t,819,2140)+.15*noise(t,223,5700)
    whoosh=.24*noise(t,87,728)+.26*noise(t,72,224)
    body=.21*clack(t,.03,.57)+.35*pop(t,.015,97,112,.036)
    x=body+(rubber+skid)*sweep**2+whoosh*sweep
    return edge(np.tanh(x*1.55))

def ogg(samples):
    out=io.BytesIO()
    sf.write(out,samples,sr,format='OGG',subtype='VORBIS',compression_level=.24)
    return out.getvalue()

def fixed_serial(blob):
    # libsndfile assigns random Ogg serial numbers. Set one deterministic ID
    # and recompute the page checksums to make repeat builds byte identical.
    data=bytearray(blob)
    table=[]
    for i in range(256):
        reg=i<<24
        for _ in range(8):
            reg=((reg<<1)^(0x04c11db7 if reg>>31 else 0))&0xffffffff
        table.append(reg)
    pos=0
    while pos<len(data):
        assert data[pos:pos+4]==b'OggS'
        start=pos+27
        end=start+data[pos+26]
        stop=end+sum(data[start:end])
        data[pos+14:pos+18]=b'MS22'
        data[pos+22:pos+26]=bytes(4)
        crc=0
        for b in data[pos:stop]:
            crc=((crc<<8)&0xffffffff)^table[(crc>>24)^b]
        data[pos+22:pos+26]=crc.to_bytes(4,'little')
        pos=stop
    return bytes(data)

def render():
    voices={
        'rifle1':gun(1.00),'rifle2':gun(.965),'rifle3':gun(1.048),
        'smg':gun(.765),'heavy':gun(1.41),'metal':metal(),
        'flesh':flesh(False),'down':flesh(True),'blast':blast(),
        'hurt':crash(),'growl':monster(False),'roar':monster(True),
        'motor':engine(False),'start':engine(True),'swerve':swerve(),
    }
    gap=np.zeros(round(.095*sr))
    cut={}
    chunks=[gap]
    head=len(gap)
    for name,x in voices.items():
        cut[name]=slice(head,head+len(x))
        chunks.extend([x/np.max(np.abs(x)),gap])
        head+=len(x)+len(gap)
    pcm=np.concatenate(chunks)
    target=10**(-1/20)
    # Check peaks again after Vorbis decoding, particularly the short cracks.
    for _ in range(3):
        encoded=ogg(pcm)
        decoded,rate=sf.read(io.BytesIO(encoded))
        assert rate==sr and len(decoded)==len(pcm)
        for interval in cut.values():
            peak=np.max(np.abs(decoded[interval]))
            pcm[interval]*=target/peak
    output=root/'public/audio/foley.ogg'
    output.parent.mkdir(parents=True,exist_ok=True)
    data=fixed_serial(encoded)
    assert len(data)<1500000
    output.write_bytes(data)
    check,rate=sf.read(output)
    assert np.array_equal(decoded,check)
    lines=['// Generated by tools/audio/foley.py, 48 kHz mono. [offset, duration] in seconds.',
           'export const foley = {']
    for name,interval in cut.items():
        x=check[interval]
        db=20*np.log10(rms(x))
        pk=20*np.log10(np.max(np.abs(x)))
        assert -1.65<pk<-.35, (name,pk)
        line=f'  {name}: [{interval.start/sr:.3f}, {len(x)/sr:.3f}],  // RMS {db:.1f} dBFS, peak {pk:.1f} dBFS'
        print(line)
        lines.append(line)
    lines.append('} as const\n')
    (root/'src/foley.ts').write_text('\n'.join(lines),encoding='utf-8')
    print(len(data),'bytes')
    x=check[cut['motor']]
    print('Motor loop discontinuity / max step',abs(x[-1]-x[0])/np.max(np.abs(np.diff(x))))

if __name__=='__main__':
    render()
