"""Maid Shooter: acoustic rock drum stems, 168 bpm. Run with numpy, scipy,
soundfile, curl, Python 3.10+. Samples cached outside the game in /tmp/beat23/kit.

Austin McMahon performing Virtuosity Drums, Versilian Studios and Karoryfer.
https://versilian-studios.com/virtuosity-drums/
CC0 1.0. Sample mirror and license listing, pinned below with SHA256s:
https://github.com/backmeupplz/drumkit-kits/tree/04c2ad754456ce48c75b01e8a508ed73a2ec082c/virtuosity-jazz
https://github.com/backmeupplz/drumkit-kits/blob/04c2ad754456ce48c75b01e8a508ed73a2ec082c/README.md
This arrangement, voicing, fills and processing were written for this game.
"""
from pathlib import Path
import concurrent.futures as cf
import hashlib
import subprocess
import numpy as np
import soundfile as sf
from scipy import signal

ROOT=Path('/tmp/beat23')
CACHE=ROOT/'kit'
BASE='https://raw.githubusercontent.com/backmeupplz/drumkit-kits/04c2ad754456ce48c75b01e8a508ed73a2ec082c/virtuosity-jazz/'
FS=48000
STEP=FS*60/(168*4)
groups={
 'kick':['36_v4_rr1','36_v4_rr3','35_v4_rr2','35_v4_rr4'],
 'snare':['38_v36','38_v32','38_v35','38_v28','39_v35','40_v12'],
 'ghost':['38_v13','38_v17'],
 'floor':['41_v16','41_v14','43_v12'],
 'medium':['45_v10','45_v9'],
 'high':['48_v15','48_v12'],
 'tight':['42_v4_rr1','42_v3_rr2','42_v3_rr4'],
 'open':['46_v3_rr1','46_v4_rr1','46_v4_rr2'],
 'crash':['49_v3_rr1','57_v3_rr2','49_v3_rr4'],
 'ride':['51_v3_rr2','51_v3_rr3','51_v2_rr1'],
 'bell':['53_v3_rr2','53_v2_rr3'],
}
hashes={
  '36_v4_rr1':'6e068507ef8d3d0ba13262b4a07438711904216dbe57277fa190b69ff8ff0075',
  '36_v4_rr3':'d04622dfa222d8f4dc1f5b4487d580a680582ef81e36424f9bf6c003075099fe',
  '35_v4_rr2':'9cd178da3946fec30b6aca6900a1b9d9061a9dfbf523a298bea016ef2f73a283',
  '35_v4_rr4':'085809407fd30e187626cbcd7e2448a793be031d0ce3e2c0293b5cc531afa177',
  '38_v36':'f4bd64ee945d25a20298385b3347295d9708ba2653c3ef89113e1eaab009df53',
  '38_v32':'9934002a5b8aa53ebe23a47fdf3ee58e449d2adec035fa01193aa6a763f0deab',
  '38_v35':'6f2293367ad4cbbddf495c4f8cdde802f50f690371da66336ca9b8dc847bba95',
  '38_v28':'66b8030fbe9d351e91f0f53b30852ea190eba47b81d35294f74423576e217ed6',
  '39_v35':'97d35ec993df6363b994da99313157951bbca180a4c8cc33574cb513bcb5637d',
  '40_v12':'332243e8f317603393dc544e184288c00a73e714dd86d69b7889513d5f1cda89',
  '38_v13':'7deba4e10a317088bc62c121378df0661ec1d8b90b526423b1a443afc753e776',
  '38_v17':'6aad572fbe2c343f5832ce11fedd97c99a400531346b542d879543d468f20b7f',
  '41_v16':'aceb38c9d9bee98f51ba682197b77e86dede04f9e2ecffb88226630114792605',
  '41_v14':'05887c6b2983814c7d3d31480affd01b62b27f103e0c41cb5d8a309f5ef89a28',
  '43_v12':'d89506e6987820e6e779328ded8f7b2f4e0de2fe5c3f44cb08e998606e861ee3',
  '45_v10':'bc49b973c148f09369bbddb64d2ab9af86ae82688d6c42d8ad50fa150ecb026a',
  '45_v9':'e2b23ed4c289621684c4e5ca0ea4ddb993071dea4585992b8a07720e6578a485',
  '48_v15':'7c95cf8ee07a474e7bf57f4fad7a34848d506a130ae0d9ed5e8bee226162d551',
  '48_v12':'ecbaf08df703c5202aec29ae85f0298906625ebb4382ab735f0a702ae628888a',
  '42_v4_rr1':'10c42de80360028df4b588606d5b36da0cf3fdcccaff035171947410bf7924c6',
  '42_v3_rr2':'20a5db83202d36a3b6aa2633bdd6fe6c09f10151ad751bd30916c0a884a2b045',
  '42_v3_rr4':'eec06b5037a38ce8192bb1c013b4737c1036e2ce3692ad50d830b7802dc761ad',
  '46_v3_rr1':'6266d4e22e2aeedf29b84f93c29970d108e1a78384e608b41cea3c31710bfbe5',
  '46_v4_rr1':'5bc63479c29b4c5f65fede9fe196af568fb99a49aa41adaa44eb11b987b8051c',
  '46_v4_rr2':'2447f9c0f368950132a4c20ce6c1a4ea8204b63d4e1530562bb5a008c8a8a3ce',
  '49_v3_rr1':'97d03af9fbce99dc49296d95e72c95a9a1a1562c885f392afcf8c81022402028',
  '57_v3_rr2':'90a29511f9e3da224f36e7e382b19141bbf4f9aeb68f2efb1a33a99b28ff1e69',
  '49_v3_rr4':'cfc7378bbeb9f3d243725886eb7633aa877c84598528871f7d6af5bb713db6a2',
  '51_v3_rr2':'dfbd4bb64e0bfe9641e380e52be77840ecdc76d9372a1bc541a84cb0c6c4200d',
  '51_v3_rr3':'22f1f5ae416389d2e689b9c7f3dc96f9f7cf10519edd8d5451b88a63d3fe7356',
  '51_v2_rr1':'0e0ce059de46d953bb9c59b0d5de560858dc55927153376c0437f02b1b531937',
  '53_v3_rr2':'7db7737b52da05617471d3bb994f65ac193b5e4e0ffe63f61ae57b3bc4f9b412',
  '53_v2_rr3':'bf6518995e2c229157adc1b685ce8340fd552d26cdfd5f995e0b40f3a55199cd',
}

def get(name):
    path=CACHE/(name+'.wav')
    for _ in range(3):
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==hashes[name]:
            x,f=sf.read(path,always_2d=True)
            assert f==FS
            # Align transients and preserve the room from the stereo overheads.
            head=np.argmax(np.max(abs(x),axis=1)>np.max(abs(x))*.032)
            return x[max(0,head-58):]
        subprocess.run(['curl','-fsSL','--max-time','30','--retry','2',BASE+path.name,'-o',str(path)],check=False)
    raise ValueError('Sample not found or failed verification: '+name)

def band(x,lo,hi,order=2):
    return signal.sosfilt(signal.butter(order,[lo,hi],btype='bandpass',fs=FS,output='sos'),x,axis=0)
def peak(x):return x/(1e-9+np.max(abs(x)))
def tune(x,speed):
    return signal.resample_poly(x,100,round(speed*100),axis=0)

def process(name,x):
    cym=name in ('tight','open','crash','ride','bell')
    d={'crash':2.7,'ride':.9,'tight':.156,'open':.36,'kick':.425}.get(name,.74)
    x=x[:int(d*FS)]
    t=np.arange(len(x))[:,None]/FS
    x=peak(x)
    if name=='kick':
        # Keep the real beater at full speed and tune a second copy of the shell
        # lower for body. Both follow the attack and decay of the same drum hit.
        body=tune(x,.58)[:len(x)]
        x=peak(band(body,39,123))*1.12+peak(band(x,1050,6500))*.64+peak(band(x,50,1190))*.37
        x*=np.exp(-12*t)
    elif name in ('snare','ghost'):
        x=tune(x,.91)[:len(x)]
        x=peak(band(x,125,340))*.54+peak(band(x,560,12100))+.34*x
        x*=np.exp(-1.9*t)
    elif not cym:
        x=tune(x,{'high':.91,'medium':.91,'floor':.708}[name])[:len(x)]
        x=peak(band(x,51,390))*.75+peak(band(x,820,9400))*.62+x*.44
        x*=np.exp(-3.1*t)
    else:
        x=band(x,470 if name=='crash' else 640,13900)
        if name=='crash':x*=np.exp(-.95*t)
        if name=='open':x*=np.exp(-6*t)
        if name=='ride':x*=np.exp(-3*t)
    mid=np.mean(x,axis=1,keepdims=True)
    x=mid+(x-mid)*(.90 if cym else .25)
    x=np.tanh(peak(x)*(1.35 if cym else 2.04))
    x*=np.minimum(1,np.maximum(0,(d-t)/min(.105,d*.38)))
    ref=np.sqrt(np.mean(x[:int(FS*.14)]**2))
    return x/(ref+.000001)*.20

def kit():
    CACHE.mkdir(exist_ok=True,parents=True)
    with cf.ThreadPoolExecutor(5) as pool:raw=dict(zip(hashes,pool.map(get,hashes)))
    return {name:[process(name,raw[key]) for key in names] for name,names in groups.items()}

def play(bank,boss=False):
    rng=np.random.default_rng(4267+int(boss))
    bars=12 if boss else 40
    n=round(bars*16*STEP)
    shells=np.zeros((n,2))
    brass=np.zeros_like(shells)
    amp={'kick':1.0,'snare':.86,'ghost':.275,'high':.65,'medium':.59,'floor':.74,
         'crash':.352,'ride':.213,'bell':.255,'open':.269,'tight':.194}
    pan={'high':-.32,'medium':.085,'floor':.40,'ride':.29,'bell':.325,'tight':-.28,'open':-.28}
    rotations={name:0 for name in bank}
    def hit(name,t,g=1,delay=0):
        rotations[name]+=1
        samples=bank[name]
        x=samples[rotations[name]%len(samples)]
        dest=brass if name in ('crash','ride','bell','open','tight') else shells
        dt=rng.normal(0,1.36 if name=='kick' else 2.48)+delay
        at=round((16*bar+t)*STEP+dt*48)%n
        p=pan.get(name,0)
        if name=='crash':p=.45 if rotations[name]%2==0 else -.42
        a=x*np.sqrt([1-p,1+p])*g*amp[name]*rng.uniform(.958,1.035)
        cut=min(n-at,len(x))
        dest[at:at+cut]+=a[:cut]
        if cut<len(a):dest[:len(a)-cut]+=a[cut:]
    def kicks(seq):
        prev=-10
        for i in seq:
            hit('kick',i,1.07 if i%4==0 else .76 if i-prev==1 else .92)
            prev=i
    def fill(start,pattern):
        for i,code in enumerate(pattern):
            if code=='-':continue
            hand={'s':'snare','h':'high','m':'medium','f':'floor','k':'kick'}[code.lower()]
            hit(hand,start+i,1.01 if code.isupper() else .76,1)
    for bar in range(bars):
        b=bar%4
        if boss:
            # Two alternating feet, with gaps for the tom pickups.
            rolls=[[0,1,2,3,4,6,7,8,9,10,11,12,14],
                   [0,2,3,5,6,7,8,10,12,13,14,15],
                   [0,1,2,3,4,5,6,7,8,10,11,13,14,15],
                   [0,1,2,4,6,7]]
            kicks(rolls[b])
            for i in range(0,8 if b==3 else 16,2):
                if i==0 and b!=1:hit('crash',i)
                elif bar>=8:hit('open',i,1 if i%4==0 else .65)
                else:hit('bell' if i%4==0 else 'ride',i)
            hit('snare',4,1.10,2)
            if b==3:fill(8,['SsHhMsFf','ShSkMhFk','SsHhKkFf'][bar//4])
            else:hit('snare',12,1.10,3)
            if b==1:hit('ghost',10.5)
        elif bar<4:
            if b==3:
                kicks([0,3,6,10,14])
                hit('crash',0)
                fill(0,'S--s--F-SsHhMmFf')
            else:
                kicks([0,3,6,10,12,14] if b!=1 else [0,3,6,7,10,14,15])
                for i in [0,6,10]:hit('crash' if i==0 else 'open',i,.92)
                hit('snare',8,1.09,5)
                for i in [3,6,12,14]:hit('floor',i,.77 if i%4 else .95)
                if b==1:hit('snare',13,.77,1)
        elif 20<=bar<24:
            kicks([[0,3,6,10,11,14],[0,2,7,10,14,15],[0,3,5,6,10,13],[0,3,6,8,11,14]][b])
            for i in range(0,16 if b!=3 else 8,4):
                hit('crash' if i==0 and b%2==0 else 'open',i,.91)
            hit('snare',8,1.08,7)
            hit('ghost',7.73,.89)
            if b==3:fill(9,'sShHmFf')
            else:
                for i in [3,6,11,14]:hit('floor',i,.72)
                if b==1:hit('high',13,.82)
        else:
            chorus=12<=bar<20 or bar>=32
            var=bar>=24
            end=b==3 and bar in (11,19,31,39)
            seqs=([[0,2,6,8,10,14],[0,3,6,8,9,11,14],
                   [0,2,6,7,8,10,13,14],[0,2,3,6,8,10,14,15]]
                   if chorus else [[0,3,6,8,10,14],[0,2,6,7,10,11,14],
                   [0,3,6,8,9,11,14],[0,2,3,6,8,10,13,14]])
            seq=seqs[b].copy()
            if var and b==0:seq.extend([7,15])
            if var and b==2:seq.append(15)
            kicks(sorted(i for i in seq if i<(8 if end else 16)))
            for i in range(0,8 if end else 16,2):
                if i==0 and b in (0,2) or chorus and i==8 and b==1:
                    hit('crash',i,1.04)
                elif chorus:
                    hit('bell' if i in (4,12) else 'ride',i,.65 if i%4 else 1.04)
                else:
                    hit('open' if i in (6,14) or (var and i%4==0) else 'tight',i,.98 if i%4==0 else .75)
            hit('snare',4,1.07,4)
            if end:
                fill(8,{11:'SshhMmfF',19:'SsHkMhF-',31:'HhSsFfkS',39:'SsHhMmFf'}[bar])
                hit('kick',8)
                hit('kick',12)
            else:
                hit('snare',12,1.08,3)
                if b in (0,2):hit('ghost',7,.84)
                if b==1:hit('ghost',10,.64)
                if b==3:fill(13,'hMF')
    # Parallel compression adds weight without cutting the transients.
    t=np.arange(round(FS*.66))/FS
    mix=shells+.142*np.tanh(6.6*shells)+brass
    for ch in range(2):
        h=band(rng.normal(size=len(t)),280,6100)*np.exp(-10.5*t)*np.clip((t-.019)*110,0,1)
        h/=np.linalg.norm(h)
        tail=signal.fftconvolve(shells[:,ch],h)
        wet=tail[:n]
        wet[:len(tail)-n]+=tail[n:]
        mix[:,ch]+=.156*wet
    mix=band(mix,29,16100)
    mix=.96*np.tanh(mix*.92)
    path=ROOT/('boss-kit.wav' if boss else 'kit.wav')
    sf.write(path,mix,FS,subtype='FLOAT')
    print(path,len(mix),'rms',20*np.log10(np.std(mix)),'peak',np.max(abs(mix)))
if __name__=='__main__':
    bank=kit()
    play(bank)
    play(bank,True)
