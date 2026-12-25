import runpy,time
from pathlib import Path
from model import Model,verified,CTX
r=runpy.run_path(str(Path(__file__).resolve().parents[1]/'Live.pyw'))['run']
g=r.__globals__
logs=[]
g.update(event=print,status=logs.append,ticks=lambda:((42,53,64,70) for _ in range(100)))
class Fake:
 def __init__(self):
  self.m=Model(verified());self.d=self;self.actions=[];self.start=time.perf_counter()
 def set_report(self,p):
  assert p[:2]==bytes((4,125))
  self.actions.append(p[6]);self.m.set_report(p)
 def get_feature_report(self,*a):return bytes(1)+self.m.get_report()
 def exists(self):
  for _ in range(20):
   self.m.call(1);self.m.call(5);self.m.call(6);self.m.call(2)
  return time.perf_counter()-self.start>2
io=Fake()
g['stop']=io
r(io)
print(io.actions,logs)
assert io.actions[:4]==[2,5,3,6] and io.actions[-1]==0 and 5 in io.actions and io.m.get(CTX)==0 and 'shown=(42, 53, 64, 70)' in logs[-2]
