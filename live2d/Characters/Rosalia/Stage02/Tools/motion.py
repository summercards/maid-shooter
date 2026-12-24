"""Rosalia's image-plane performance. Return local animation channels for a 24 fps sample."""
import math,json
from pathlib import Path
P=Path(__file__).resolve().parents[2]
anchors=json.loads((P/'Art/pivots.json').read_text())
soles={v:j['Rosalia']['sole'] for v,j in json.loads((P/'Review/Checks/三姿对齐.json').read_text()).items()}
names={'Left':'L','Back':'B','Right':'R'}
clips={**{k+'_'+v:n for k,n in [('Idle',37),('Fire',12)] for v in names},'Turn_Left_Back':55,'Turn_Back_Right':55,'Settle_Left':35,'Settle_Right':35}
def bone(v,n):return n if v=='L' else v+'.'+n
def smooth(t):
    t=min(1,max(0,t));return t*t*(3-2*t)
def pulse(f,a,b):
    return math.sin(math.pi*(f-a)/(b-a))**2 if a<f<b else 0.
def damp(f):
    # Smooth attack to the first peak then alternate with decaying inertia.
    key=[(1,0),(3,.32),(6,1),(9,.86),(13,.25),(17,-.24),(21,-.09),(25,.065),(30,-.018),(35,0)]
    if f<1 or f>35:return 0
    for (x,a),(y,b) in zip(key,key[1:]):
        if f<=y:return a+(b-a)*smooth((f-x)/(y-x))
    return 0.
def sample(name,f):
    kind=name.split('_')[0];N=clips[name];phase=(f-1)/(N-1)
    poses={};scales={};turn=0.;flash=case=0.
    def setp(v,n,x=0,y=0,a=0,d=0):
        poses[bone(v,n)]=(x/500,-y/500,math.radians(a),d)
    if kind=='Turn':
        src,dst=('L','B') if name=='Turn_Left_Back' else ('B','R')
        tt=smooth(phase);turn=(10 if src=='L' else 20)+phase;v=src if phase<.51 else dst
        # Transfer like landmarks to a common intermediate pose before exchanging their drawing.
        # Control bones all have the same image-plane basis. Solve inherited translations
        # top-down while feet and knees remain on independent root branches.
        for vv,op,factor in [(src,dst,tt),(dst,src,1-tt)]:
            q=anchors[vv];other=anchors[op];m=1 if vv!='R' else -1
            targets={}
            for n,parent in [('Hips',None),('Chest','Hips'),('Head','Chest'),('Shoulder','Chest'),('Elbow','Shoulder'),('Grip','Chest'),('Knee.L',None),('Knee.R',None),('Foot.L',None),('Foot.R',None),('Hem','Hips'),('Bow','Hips')]:
                if n.startswith('Foot'):
                    j=0 if n.endswith('L') else 1;a,b=soles[vv][j],soles[op][j]
                else:a,b=q[n],other[n]
                ratio=1. if n.startswith(('Foot','Knee','Hips','Head','Hem','Bow')) else .90
                dx=(b[0]-a[0])*factor*ratio;dy=(b[1]-a[1])*factor*ratio
                # The support transfers under a small arc. The distal leg stays pinned at the sole.
                if not n.startswith('Foot'):
                    dy+=4.2*math.sin(math.pi*phase)**2
                px,py=targets.get(parent,(0,0))
                # Sleeves, fingers and prop use the same upper-frame displacement.
                # This keeps the local wrist lap intact throughout the perspective change.
                if n in ('Shoulder','Elbow','Grip'):
                    dx,dy=px,py
                elif n=='Chest':
                    dx=px+max(-14,min(14,(dx-px)*.25))
                    dy=py+max(-8,min(8,(dy-py)*.18))
                elif n=='Head':
                    dx=px+max(-17,min(17,(dx-px)*.24))
                    dy=py+max(-5,min(5,(dy-py)*.20))
                targets[n]=(dx,dy);setp(vv,n,dx-px,dy-py)
            for n,s in [('Hair',1.),('Curl',.8),('Fringe',.28),('Hem.L',.5),('Hem.R',-.55)]:
                swing=math.sin(2*math.pi*phase)*math.sin(math.pi*phase)
                setp(vv,n,2.5*s*swing,-1.4*s*swing,.55*m*s*swing)
            # The chest and its complete arm chain share foreshortening. Both hands
            # remain coincident with the held prop and the sleeve uses the same basis.
            if vv!='B':scales[bone(vv,'Chest')]=(1-.22*smooth(factor/.70),1,1)
    else:
        v=names[name.split('_')[-1]];m=-1 if v=='R' else 1
        lateral={'L':1,'R':.85,'B':.26}[v]
        if kind=='Idle':
            def wave(lag):
                # A breathing cycle settles at both seams; delayed details retain a separate crest.
                base=math.sin(math.pi*phase)**2
                return base*(.82+.18*math.cos(2*math.pi*(phase-lag/36))) + .33*math.sin(2*math.pi*(phase-lag/36))*base
            core=wave(0);trail=wave(3.2);tip=wave(5.2)
            dx=2.3*m*lateral*math.sin(2*math.pi*phase)*math.sin(math.pi*phase)
            setp(v,'Hips',dx,3.7*core,-.18*m*core)
            setp(v,'Chest',.55*m*core,(4.0 if v=='L' else 2.2)*core,.26*m*core)
            setp(v,'Head',-.52*m*trail,-1.35*trail,-.38*m*trail)
            setp(v,'Grip',-.7*m*trail,-1.3*trail,.16*m*trail)
            for i,side in enumerate('LR'):
                setp(v,'Knee.'+side,dx*.45+(i*2-1)*1.7*core,2.4*core)
            setp(v,'Elbow',-.5*m*trail,1.15*trail);setp(v,'Shoulder',.25*m*core,-.52*core)
            cloth=.85*trail;hair=.95*tip
            bust=-1.6*math.sin(2*math.pi*(phase-.08))*math.sin(math.pi*phase)**2
            hem=-2.2*math.sin(2*math.pi*(phase-.14))*math.sin(math.pi*phase)**2
        elif kind=='Fire':
            def table(values):return values[int(f)-1]
            hit=table([0,-.12,.87,1,.58,.19,-.12,-.15,-.08,-.025,-.006,0])
            core=table([0,-.04,.15,.70,1,.76,.32,-.07,-.13,-.065,-.015,0])
            cloth=table([0,0,-.08,-.21,.22,.79,1,.40,-.32,-.22,-.055,0])
            hair=table([0,0,0,-.12,-.24,.07,.74,1,.25,-.34,-.14,0])
            setp(v,'Hips',-4.0*m*lateral*core,2.5*core,-.35*m*lateral*core)
            setp(v,'Chest',-5.3*m*lateral*hit,(-2.4 if v!='B' else 2.)*hit,.58*m*hit)
            setp(v,'Head',1.8*m*lateral*hit,-1.25*core,-.60*m*core)
            setp(v,'Grip',-3.5*m*lateral*hit,-1.5*hit,.45*m*hit)
            setp(v,'Shoulder',-1.6*m*lateral*hit,-.8*hit);setp(v,'Elbow',-2.2*m*lateral*hit,.95*core)
            for i,side in enumerate('LR'):setp(v,'Knee.'+side,(i*2-1)*1.4*core,1.7*core)
            bust=2.9*cloth;hem=3.2*hair
            flash=1. if f in (3,4) else 0.
            case={4:.05,5:.21,6:.42,7:.61,8:.80,9:1.}.get(f,0.)
        else:
            core=damp(f);lag=damp(f-2);cloth=damp(f-4);hair=damp(f-6)
            tail=smooth((35-f)/8)
            lag*=tail;cloth*=tail;hair*=tail
            setp(v,'Hips',-m*13.5*core,4.6*core,-.38*m*core)
            setp(v,'Chest',-m*4.8*lag,-1.7*lag,-.65*m*lag)
            setp(v,'Head',m*2.1*lag,-.8*cloth,1.0*m*lag)
            setp(v,'Grip',m*1.35*lag,-1.0*cloth,.3*m*lag)
            setp(v,'Elbow',-m*1.1*lag,.8*cloth);setp(v,'Shoulder',-.6*m*lag,0)
            for i,side in enumerate('LR'):setp(v,'Knee.'+side,-m*6.0*core+(i*2-1)*1.8*core,2.5*core)
            bust=3.2*(lag-.8*core);hem=3.8*(cloth-.64*lag)
        for n,x,y,r in [('Hair',-2.7,-1.75,-.85),('Curl',-2.6,-1.55,-.75),('Fringe',-.6,-.44,-.35),('Rose',-.38,-.37,.24),('Hem',0,-2.4,.32),('Hem.L',-2.1,-2.9,-.70),('Hem.R',1.7,-2.4,.65),('Lining',-.35,-.9,.18),('Bow',.82,-.81,.46),('Charm',1.2,.55,1.2)]:
            value=hair if n in ('Hair','Curl','Fringe','Rose') else cloth
            setp(v,n,m*x*value,y*value,m*r*value)
        if v!='B':
            setp(v,'Bust',m*.32*bust,bust);setp(v,'Bust.Lower',m*.44*hem,hem)
    return poses,scales,'LBR'.index(v),turn,flash,case
