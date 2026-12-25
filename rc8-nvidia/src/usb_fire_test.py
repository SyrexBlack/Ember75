from model import Model,verified,CTX,RAM,UC_HOOK_MEM_WRITE
from metrics import report,accepted
m=Model(verified())
a=report(3,1)
p=report(6,2,(37,59,80,61))
assert m.send(p)[3]==255
assert m.send(a)==accepted(a)
writes=[]
m.u.hook_add(UC_HOOK_MEM_WRITE,lambda u,t,p,*_:writes.append(p),begin=RAM+0x1838,end=RAM+0x1ba9)
for i in range(240):
 if i%20==0:
  assert m.send(p)==accepted(p) and m.get(CTX)==0
 for _ in range(4):m.call(1)
 m.call(5)
 m.call(6)
 m.call(2)
assert len(writes)==31*240,len(writes)
assert m.send(report(5,3))[25:29]==p[8:12]
assert m.send(report(0,4))[3]==1
print('PASS USB PC08, 31 local frames, LCD values, idle CTX, stop')
