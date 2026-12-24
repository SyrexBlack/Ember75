"""Original Campfire effect as a generator. No keyboard access."""
import math,random,time
# USB layout and frame protocol: AkselDinh/Aula-S75Pro-SignalRGB-Plugin 35b5693
# LED addresses from installed S75Pro layouts/rgb-keyboard.xml
rows=[[*range(1,14),119],[*range(19,32),103,117],[*range(37,50),67,120],
      [*range(55,67),85],[*range(73,85),101],[91,92,93,94,95,96,98,99,100,102]]
xs=[list(range(len(r))) for r in rows[:4]]+[[0,*range(2,14)],[0,1,2,6,9,10,11,12,13,14]]
keys=[(k,x,5-i) for i,r in enumerate(rows) for k,x in zip(r,xs[i])]
assert len(keys)==len(set(k for k,x,y in keys))==80

def flames():
    sparks=[]
    heat=[[0.0]*15 for _ in range(6)]
    start=time.monotonic()
    last=start-.04
    next_spark=.25
    shown={}
    while True:
        now=time.monotonic()
        t=now-start
        dt=min(.08,now-last)
        last=now
        travel=1-math.exp(-dt*14)
        for y in range(4,0,-1):
            below=heat[y-1]
            for x in range(15):
                v=.51*below[x]+.24*below[max(0,x-1)]+.1*below[min(x+1,14)]+.15*heat[y][x]
                cool=.128+.028*y+.065*math.sin(1.47*x-5.3*t+1.1*y)+.035*math.sin(8*t+.83*x-y)
                heat[y][x]+=travel*(max(0,v-cool)-heat[y][x])
        for x in range(15):
            heat[0][x]=min(1,.84+.21*math.sin(1.05*x-7*t)+.14*math.sin(1.7*x+5*t)+.085*math.sin(2.1*x-9.3*t))
        if t>=next_spark:
            next_spark=t+random.uniform(.32,.68)
            x=max(random.sample(range(1,14),4),key=heat[0].__getitem__)
            heat[1][x]=max(.79,heat[1][x])
            sparks.append((t,x,random.uniform(5.2,8.5),random.uniform(-1.5,1.5)))
        sparks=[p for p in sparks if (t-p[0])*p[2]<5]
        data=bytearray()
        for k,x,y in keys:
            h=heat[y][x]
            r=int(252*min(1,h/.56)**1.65)+3
            g=int(172*h**3.25)
            b=int(13*h**6)
            for born,u,speed,drift in sparks:
                age=t-born
                dy=1.65+age*speed-y
                dx=x-u-age*drift
                power=max(0,1-abs(dx)*.93)*max(0,1-abs(dy)*(.82 if dy>0 else 1.65))
                r=max(r,int(255*power))
                g=max(g,int((228-24*y)*power**2))
                b=max(b,int(48*power**3))
            alpha=1-math.exp(-dt/(.078 if y<3 else .060))
            prev=shown.get(k,(r,g,b))
            shown[k]=tuple(u+alpha*(v-u) for u,v in zip(prev,(r,g,b)))
            data.append(k)
            data.extend(round(v) for v in shown[k])
        yield bytes(data)
