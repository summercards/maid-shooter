"""Author long-hair FK on the existing 24 fps performance. Angles are in radians in Blender."""
from pathlib import Path
import json
import math
import importlib.util

from locks import ART, OLD, NAMES, chain

spec=importlib.util.spec_from_file_location('rosalia_r04',OLD/'Tools/motion.py')
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
clips=previous.clips
bone=previous.bone
combo=previous.combo
pivots=json.loads((ART/'pivots.json').read_text())
views={'Left':'L','Back':'B','Right':'R'}

# Travel in frames, air response, wave lag and terminal curl rotation.
locks={
    'Air':    (4.3,1.10,0.,1.06),
    'Thread': (7.3,1.10,2.05,1.15),
    'Core':   (5.5,.59,.65,.68),
    'Wave':   (6.2,.94,.85,1.02),
    'Spiral': (4.6,.82,2.5,1.20)
}
def ease(value):
    u=min(max(value,0.),1.)
    return u*u*(3-2*u)

def bell(t,centre,sigma):
    return math.exp(-.5*((t-centre)/sigma)**2)

def response(kind,frame,delay,phase):
    # Relative wind impulse in the moving head frame. Late sections still carry
    # momentum when the base has reversed. Shorter locks encounter less drag.
    t=frame-1
    if kind=='Idle':
        a=math.tau*t/36
        b=math.tau*(delay+phase)/36
        return .72*(math.sin(a-b)+math.sin(b))+.22*(math.cos(2*a-b*1.65)-math.cos(b*1.65))
    if kind=='Fire':
        s=t-delay*.46-phase*.36
        wave=-.60*bell(s,2.5,.94)+1.02*bell(s,4.7,1.22)-.46*bell(s,7.65,1.02)
        return wave*ease(t/1.9)*ease((11-t)/2.25)
    if kind=='Settle':
        s=t-delay-phase
        wave=(1.02*bell(s,4.9,2.55)-.63*bell(s,11.8,3.0)+.30*bell(s,18.5,2.7)
              -.105*bell(s,24.3,2.25))
        return wave*ease(t/3.7)*ease((34-t)/6)
    s=t-delay-phase
    sweeping=.86*bell(s,12,5.7)-.74*bell(s,24,6.1)+.64*bell(s,33,4.6)-.24*bell(s,43,3.8)
    return sweeping*ease(t/7)*ease((54-t)/8)

def angles(view,lock,kind,f):
    travel,gain,phase,curl=locks[lock]
    lateral=1 if view=='R' else -1
    strength={'Idle':4.7,'Fire':7.3,'Settle':11.7,'Turn':8.0}[kind]
    strength*=gain*{'L':.92,'B':1.08,'R':1.}[view]
    travel*=dict(L=1.,B=.85,R=.97)[view]
    orientation=0.
    values=[]
    for i,amplitude in enumerate([.24,.63,1.,1.23,1.43,1.68]):
        t=i/5
        delay=travel*(t**1.12)
        movement=response(kind,f,delay,phase)
        # Angular velocities propagate along the lock. Let its rolled end open
        # slightly as the main body of hair reverses, then curl back in.
        velocity=response(kind,f,delay+1.15,phase)-movement
        tip=(t**3)*curl*velocity
        absolute=math.radians(lateral*strength*(amplitude*movement+tip*1.35))
        if view=='R' and lock in ('Core','Thread','Wave','Spiral') and i>=4:
            # Let the whole hook roll with segment 05; only a small part of
            # the wave can unwind its inner coil on segment 06.
            softness={'Core':(.57,.41),'Wave':(.49,.45),'Thread':(.87,.64),'Spiral':(.50,.40)}
            absolute=orientation+(absolute-orientation)*softness[lock][i-4]
        if view=='B' and lock in ('Wave','Spiral') and i==5:
            absolute=orientation+.74*(absolute-orientation)
        values.append(absolute-orientation)
        orientation=absolute
    return values

def pivots_for_turn(name,view,pose):
    # Project yaw about the vertical axis through the tie. Bone lengths stay constant
    # in 3D as the tail travels behind the head and changes screen direction.
    u=pose['Turn.Head'][0]
    side='L' if name=='Turn_Left_Back' else 'R'
    start=pivots[view]['Hair']
    target=pivots['B' if view==side else side]['Hair']
    progress=u if view==side else 1-u
    dx=progress*(target[0]-start[0])
    dy=progress*(target[1]-start[1])+8*4*u*(1-u)
    if side=='L':
        yaw=math.radians(51.5*ease(progress/.705) if view=='L' else 22*ease(progress))
    else:
        yaw=math.radians(79*ease(progress/.58))
    pose[bone(view,'Hair')]=(dx/500,-dy/500,0.,yaw*(1 if view=='R' else -1))

def sample(name,frame):
    pose,scale,view,turn,flash,case=previous.sample(name,frame)
    for old_channel in ('Flex.HairMid','Flex.HairTip','Flex.CurlTip'):
        pose.pop(old_channel,None)
    kind=name.split('_')[0]
    active='LB' if name=='Turn_Left_Back' else 'BR' if name=='Turn_Back_Right' else 'LBR'[view]
    for v in active:
        if kind=='Turn':
            pivots_for_turn(name,v,pose)
        for lock in NAMES:
            curve=angles(v,lock,kind,frame)
            if name=='Turn_Left_Back':
                # Bring corresponding hooks together in space as the profile shortens.
                # Shape matching moves from the tie through the next two joints.
                displacement={'Air':4.8,'Thread':3.0,'Core':2.25,'Wave':-2.9,'Spiral':2.45}[lock]
                centre={'Air':25.35,'Thread':29.25,'Core':27.75,'Wave':27.,'Spiral':28.7}[lock]
                correction=math.radians(displacement*(-1. if v=='L' else 1.12))
                for j,share in enumerate((.38,.42,.2)):
                    u=frame-centre-(j-1)*.45
                    curve[j]+=correction*share*ease(1.-abs(u)/10.)
            for n,rotation in zip(chain(v,lock),curve):
                pose[n]=(0.,0.,rotation,0.)
    return pose,scale,view,turn,flash,case

