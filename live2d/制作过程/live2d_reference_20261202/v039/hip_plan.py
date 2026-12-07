from math import sin,cos,atan2,radians,sqrt
def calc(z,hip_roll_hi=2.2,hip_roll_lo=-6.3,left_range=(15,33),right_range=(9.4,17.5)):
    O=(8.08,6.53)
    a=((5.39,1.28),(10.99,1.2))
    joints=((7.24,6.46),(8.43,6.19))
    lengths=((2.44806,3.08650),(2.41661,3.19326))
    roll=hip_roll_hi+(hip_roll_lo-hip_roll_hi)*z
    theta=radians(roll)
    def v(x,y):return cos(theta)*x-sin(theta)*y,sin(theta)*x+cos(theta)*y
    centers=[tuple(p-n for p,n in zip(a[j],v(*(joints[j][i]-O[i] for i in range(2))))) for j in (0,1)]
    D=[sqrt(l*l+m*m+2*l*m*cos(radians(i+(j-i)*z))) for (l,m),(i,j) in zip(lengths,(left_range,right_range))]
    p,q=centers
    dx=q[0]-p[0];dy=q[1]-p[1];d=sqrt(dx*dx+dy*dy)
    u=(D[0]**2-D[1]**2+d*d)/(2*d);k=sqrt(D[0]**2-u*u)
    C=(p[0]+u*dx/d-k*dy/d,p[1]+u*dy/d+k*dx/d)
    return [round(f,3) for f in (roll,*C,*[C[1]+v(x-O[0],y-O[1])[1] for x,y in ((6.7,7.12),(7.12,7.1),(7.5,7.14),(7.75,7.3),(8.54,7.47),(10.46,7.02))])]
for k in (0,.25,.5,.75,1):
    print(k,calc(k))
