import sys,time,traceback
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/'src'))
from host import exact_device,flames,ticks,report,accepted,RGB_START,RGB_END
stop=base/'stop.flag'
def status(s):
 (base/'live.txt').write_text(time.strftime('%H:%M:%S ')+s,encoding='utf8')
def run(io):
 seq=0
 def exchange(p,expect=None):
  io.set_report(p)
  for _ in range(10):
   time.sleep(.006)
   b=bytes(io.d.get_feature_report(0,65))[1:]
   if len(b)==64 and b[:3]==p[:3]:
    if b[3]==255 and (not expect or b[4:8]==p[4:8]):return False
    if expect and p[6]==5 and b[:16]==expect[:16]:return b
    if b==expect or (expect is None and b[3]==1):return True
  if expect:
   with (base/"trace.txt").open("a") as log:print(p[:12].hex(),b[:16].hex(),file=log)
   return False
  raise IOError(b[:16].hex())
 def panel(a,v=(0,)*4):
  nonlocal seq
  seq=(seq+1)%256
  p=report(a,seq,v)
  for attempt in range(5):
   result=exchange(p,accepted(p))
   if result:return result
   time.sleep(.035*(attempt+1))
  return False
 if not panel(2):raise IOError('RC4 query rejected')
 stream=ticks();fire=flames()
 frames=updates=rejects=0
 tick=time.monotonic()
 last=None;refresh=0;shown=None
 try:
  while not stop.exists():
   now=time.monotonic()
   if now>=tick:
    tick=max(now+.1,tick+.2)
    v=next(stream)
    if v:last=v;refresh=0
   if last and now>=refresh:
    refresh=now+.48
    if not updates and not panel(3):raise IOError("Arm failed")
    if not panel(1,last):
     rejects+=1
     status(f'Waiting {last} {frames}');time.sleep(.4);panel(3);continue
    updates+=1
    if updates%2==1:
     b=panel(5)
     if not b:continue
     status(f'CPU RAM GPU TEMP {last} updates={updates} frames={frames} rejected={rejects} active={b[16]} setup={b[17]} starts={b[18]} exits={b[19]} events={b[20]} ttl={int.from_bytes(b[23:25],"little")} shown={tuple(b[25:29])}')
    if updates==1:time.sleep(.55)
   data=next(fire)+bytes(192)
   if exchange(RGB_START):
    for pos in range(0,512,64):io.set_report(data[pos:pos+64])
    if exchange(RGB_END):frames+=1
    else:rejects+=1
   else:rejects+=1
   time.sleep(max(.002,.029+now-time.monotonic()))
  panel(0)
  status('Stopped')
 finally:stream.close()
def main():
 import ctypes as c
 k=c.WinDLL('kernel32',use_last_error=True)
 k.CreateMutexW.restype=c.c_void_p
 k.CreateMutexW.argtypes=[c.c_void_p,c.c_int,c.c_wchar_p]
 k.CloseHandle.argtypes=[c.c_void_p]
 h=k.CreateMutexW(None,False,r'Local\AulaRC4Launcher800A')
 if not h:raise c.WinError(c.get_last_error())
 try:
  if c.get_last_error()==183:return
  stop.unlink(missing_ok=True)
  while not stop.exists():
   try:
    with exact_device() as io:run(io)
    break
   except Exception:
    status(traceback.format_exc())
    for _ in range(25):
     if stop.exists():return
     time.sleep(.2)
 finally:k.CloseHandle(h)
if __name__=='__main__':main()
