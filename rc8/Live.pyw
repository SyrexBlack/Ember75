import sys,time,traceback
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/'src'))
from host import exact_device,ticks,report,accepted
stop=base/'stop.flag'
def status(s):
 (base/'live.txt').write_text(time.strftime('%H:%M:%S ')+s,encoding='utf8')
def event(msg):
 try:
  path=base/'timing.log'
  if path.exists() and path.stat().st_size>262144:path.replace(base/'timing.old')
  with path.open('a',encoding='utf8') as f:print(time.strftime('%Y-%m-%d %H:%M:%S'),msg,file=f)
 except OSError:pass

def run(io):
 seq=0
 retries=ff=transport=0
 def exchange(p,expect=None):
  nonlocal retries,ff,transport
  label=f'cmd={p[1]:02X} action={p[6]}'
  for attempt in range(2):
   if attempt:
    retries+=1
    time.sleep(.012)
   try:io.set_report(p)
   except OSError as exc:
    transport+=1
    event(f'{label} {exc}')
    # A failed SET can still have reached the device. Check ACK first.
    if attempt:raise
   sent_at=time.perf_counter()
   for poll in range(3):
    time.sleep(.007)
    raw=bytes(io.d.get_feature_report(0,65))
    b=raw[1:] if len(raw)==65 and raw[0]==0 else raw
    if len(b)!=64 or b[:3]!=p[:3]:continue
    if b[3]==255 and (not expect or b[4:8]==p[4:8]):
     ff+=1
     event(f'FF {label} attempt={attempt+1} ackMs={round(1000*(time.perf_counter()-sent_at))}')
     break
    if expect and p[6]==5 and b[:16]==expect[:16]:return b
    if b==expect or (expect is None and b[3]==1):return True
   else:
    event(f'missing ACK {label} size={len(raw)}')
    return False
  return False
 def panel(a,v=(0,)*4):
  nonlocal seq
  seq=(seq+1)%256
  p=report(a,seq,v)
  for attempt in range(5 if a in (0,2) else 1):
   result=exchange(p,accepted(p))
   if result:return result
   if a in (0,2):time.sleep(.035*(attempt+1))
  return False
 if not panel(2):raise IOError('panel query rejected')
 import threading
 done=threading.Event()
 latest=[None]
 def sensors():
  while not done.is_set():
   stream=ticks()
   try:
    for v in stream:
     if v is not None:latest[0]=(time.perf_counter(),v)
     if done.wait(.2):break
   except Exception as e:
    event('sensor '+str(e))
    done.wait(1)
   finally:stream.close()
 thread=threading.Thread(target=sensors,daemon=True)
 thread.start()
 updates=rejects=misses=0
 refresh=diag=0
 arm=True
 event('USB session started')
 try:
  while not stop.exists():
   now=time.perf_counter()
   sample=latest[0]
   if sample and now-sample[0]<4 and now>=refresh:
    last=sample[1]
    if arm:
     ready=panel(5)
     if not ready or ready[21:23]!=bytes((1,1)):
      if ready:event(f'waiting ready={ready[21]} screen={ready[22]}')
      refresh=now+.5
      continue
     arm=not panel(3)
     refresh=now+.06
    elif panel(6,last):
     updates+=1
     misses=0
     refresh=now+.48
     if updates==1:diag=now+.7
    else:
     misses+=1
     rejects+=1
     refresh=now+.08
     if misses>=3:arm=True;misses=0
   elif updates and now>=diag:
    diag=now+1
    b=panel(5)
    if b:
     status(f'CPU RAM GPU TEMP {last} updates={updates} rejected={rejects} active={b[16]} setup={b[17]} starts={b[18]} exits={b[19]} events={b[20]} ttl={int.from_bytes(b[23:25],"little")} shown={tuple(b[25:29])} ff={ff} retries={retries} transport={transport}')
    else:rejects+=1
   done.wait(.04)
  panel(0)
  status('Stopped')
 finally:
  done.set()
  thread.join(.5)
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
    with exact_device() as io:
     # Leave the early recovery window free of application traffic.
     for _ in range(60):
      if stop.exists():return
      time.sleep(.1)
     run(io)
    break
   except Exception as exc:
    event(traceback.format_exc().splitlines()[-1])
    status(traceback.format_exc())
    for _ in range(3 if "Need one matching" not in str(exc) else 25):
     if stop.exists():return
     time.sleep(.2)
 finally:k.CloseHandle(h)
if __name__=='__main__':main()
