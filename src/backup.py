if not __debug__:raise SystemExit("Disable Python optimization")
import sys,struct,time,subprocess
from pathlib import Path
from model import Model,CTX
from image import stock,word_sum
from unicorn import UC_HOOK_CODE
import hid
base=stock()
plans=[(5,1,0x8f80),(16,9,0x9400),(18,1,0x9800),(20,48,0xa000),(22,1,0x9000),(34,9,0x9c00),(38,9,0xac00)]
def get(io,op,n):
 assert (op,n) in [(a,b) for a,b,c in plans]
 io.set_report(bytes([4,op])+bytes(6)+bytes([n])+bytes(55))
 ack=io.get_report()
 frames=[] if ack[:4]==bytes([4,op,0,1]) else [ack]
 for _ in range(n-len(frames)):
  if isinstance(io,Model):io.call(0)
  frames.append(io.get_report())
 data=b''.join(frames)
 if isinstance(io,Model):io.call(0)
 extra=io.get_report()
 if not isinstance(io,Model):print('extra',hex(op),set(extra)=={255},sum(extra))
 if isinstance(io,Model):io.call(0)
 io.set_report(bytes([4,2])+bytes(62))
 end=io.get_report()
 assert end[:4]==bytes([4,2,0,1]),end[:4]
 assert int.from_bytes(end[4:8],'little')==sum(data)+sum(extra),(sum(data),end[:8])
 return data
sim=Model(base)
def deny(*args):raise ValueError('flash function')
for p in (0x132d0,0x132fe):sim.u.hook_add(UC_HOOK_CODE,deny,begin=p,end=p)
for a,n,p in plans:
 data=get(sim,a,n)
 print(hex(a),hex(p),len(data),data==base[p:p+len(data)],sim.get(CTX))
 assert data==base[p:p+len(data)] and not sim.get(CTX)
class Real:
 def set_report(self,p):
  time.sleep(.075)
  if d.send_feature_report(bytes(1)+p)!=65:raise IOError()
 def get_report(self):
  time.sleep(.05)
  buf=bytes(d.get_feature_report(0,65))
  if len(buf)!=65 or buf[0]:raise IOError()
  return buf[1:]

if sys.argv[1:]==['simulate']:sys.exit(0)
if sys.argv[1:] not in (['before'],['after']):sys.exit('simulate | before | after')
from host import exact_device
with exact_device() as dev:
 d=dev.d
 io=Real()
 import hashlib,json,zipfile
 dest=Path(__file__).resolve().parents[1]/(sys.argv[1]+'.zip')
 results=[]
 for k in range(2):
  files={}
  for a,n,p in plans:
   time.sleep(.13)
   data=get(io,a,n)
   if a==5:assert data==base[p:p+64]
   files[f'{p:04X}-04{a:02X}.bin']=data
  results.append(files)
 assert results[0]==results[1]
 manifest={key:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest(),different_bytes=sum(a!=b for a,b in zip(v,base[int(key[:4],16):]))) for key,v in files.items()}
 with zipfile.ZipFile(dest,'x') as z:
  for key,v in files.items():z.writestr(key,v)
  z.writestr('manifest.json',json.dumps(manifest,indent=2))
 with zipfile.ZipFile(dest) as z:assert z.testzip()==None and all(z.read(key)==v for key,v in files.items())
 print('verified',dest,[(key,m['different_bytes']) for key,m in manifest.items()])
