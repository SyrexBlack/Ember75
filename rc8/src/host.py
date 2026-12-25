"""S75 RC7 Windows sender. Default: local simulation. No boot or firmware I/O."""
import argparse,ctypes,sys,time
from pathlib import Path
from contextlib import contextmanager
from metrics import report,accepted,ticks
from flames import flames,keys

RGB_START=bytes([4,32])+bytes(6)+bytes([8])+bytes(55)
RGB_END=bytes([4,2])+bytes(62)
class Link:
    def __init__(self,io):
        self.io=io
        self.seq=0
        self.ready=False
        self.idle=True
    def panel(self,action,values=(0,0,0,0)):
        if not self.idle or (action!=2 and not self.ready):raise RuntimeError('No verified RC7 session')
        self.seq=(self.seq+1)&255
        data=report(action,self.seq,values)
        self.idle=False
        self.io.set_report(data)
        reply=self.io.get_report()
        if reply!=accepted(data):
            raise RuntimeError('PC04 response missing or rejected. Check RC7 and the home page.')
        self.ready=True
        self.idle=True
    def fire(self,frame):
        if not self.ready or not self.idle:raise RuntimeError('No verified RC7 session')
        if len(frame)!=320 or frame[::4]!=bytes(k for k,x,y in keys):raise ValueError('key layout')
        self.idle=False
        for packet in [RGB_START,RGB_END]:
            self.io.set_report(packet)
            resp=self.io.get_report()
            if len(resp)!=64 or resp[:2]!=packet[:2] or resp[3]!=1:raise IOError('RGB not acknowledged')
            if packet==RGB_START:
                data=frame+bytes(192)
                for pos in range(0,512,64):self.io.set_report(data[pos:pos+64])
        self.idle=True

class HidIO:
    def __init__(self,d):self.d=d
    def set_report(self,p):
        if len(p)!=64:raise ValueError(f'Invalid report size {len(p)}')
        start=time.perf_counter()
        n=self.d.send_feature_report(bytes(1)+p)
        if n!=65:
            elapsed=round((time.perf_counter()-start)*1000)
            try:detail=self.d.error()
            except Exception:detail='unavailable'
            raise IOError(f'SET_REPORT returned={n} expected=65 elapsedMs={elapsed} HID={detail}')
    def get_report(self):
        time.sleep(.007)
        out=bytes(self.d.get_feature_report(0,65))
        if len(out)==65 and out[0]==0:return out[1:]
        if len(out)==64:return out
        raise IOError('Short GET_REPORT')

@contextmanager
def exact_device():
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
    k.CreateMutexW.restype=ctypes.c_void_p
    k.CloseHandle.argtypes=[ctypes.c_void_p]
    ctypes.set_last_error(0)
    h=k.CreateMutexW(None,False,r'Local\AulaCampfire800A')
    error=ctypes.get_last_error()
    if not h:raise ctypes.WinError(error)
    try:
        if error==183:raise RuntimeError('Campfire or another panel client is running. Nothing sent.')
        import hid
        if getattr(hid,'__version__',None)!='0.16.0':raise RuntimeError('Expected hidapi 0.16.0')
        matches=[v for v in hid.enumerate(0x0c45,0x800a) if
            (v['interface_number'],v['usage_page'],v['usage'],v['release_number'],v['product_string'])
            ==(3,0xff13,1,0x110,'AULA-S75Pro')]
        if len(matches)!=1:raise RuntimeError('Need one matching AULA S75 Pro V1.10 over USB')
        d=hid.device()
        d.open_path(matches[0]['path'])
        try:yield HidIO(d)
        finally:d.close()
    finally:k.CloseHandle(h)

def run(io,limit,with_fire,preview=None):
    stream=ticks()
    effect=flames() if with_fire else None
    client=Link(io)
    count=0
    frames=0
    try:
        client.panel(2)
        client.panel(3)
        start=time.monotonic()
        tick_at=start+.2
        fire_at=start
        while not limit or count<limit:
            now=time.monotonic()
            if now>=tick_at:
                v=next(stream)
                tick_at=max(tick_at+.2,now+.05)
                if v is not None:
                    client.panel(1,v)
                    count+=1
                    print('CPU %d%%  RAM %d%%  GPU %d%%  TEMP %d C'%v,flush=True)
                    if preview is not None:
                        for _ in range(150 if count==1 else 36):io.call(2);io.call(3)
                        io.lcd.image().save(preview)
            if with_fire and now>=fire_at:
                client.fire(next(effect))
                frames+=1
                fire_at=now+.029
            until=min(tick_at,fire_at) if with_fire else tick_at
            time.sleep(max(.001,until-time.monotonic()))
    except KeyboardInterrupt:
        print('Stopping')
    finally:
        try:
            if client.ready and client.idle:
                client.panel(0)
                if preview is not None:
                    io.call(2)
                    if not io.returned:raise RuntimeError('Missing home page')
                    print('Simulated RGB frames',frames,'LCD windows',io.lcd.windows,
                          'external SPI data bytes',io.lcd.spi_flash,'home requests',io.returned)
        finally:stream.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device',action='store_true',help='Use physical HID only on a bench unit with RC7 installed')
    parser.add_argument('--campfire',action='store_true',help='Interleave the existing flame animation')
    parser.add_argument('--samples',type=int,help='Stop after this many seconds of samples')
    parser.add_argument('--preview',type=Path,default=Path('snapshot.png'),help='Offline PNG destination')
    parser.add_argument('--lock',action='store_true',help='Disable panel until MCU restart')
    args=parser.parse_args()
    if args.lock:
        if not args.device or args.campfire:parser.error('Use --device --lock alone')
        with exact_device() as io:
            link=Link(io)
            link.panel(2)
            link.panel(4)
            print('RC7 locked until MCU restart')
        return
    if args.samples is not None and args.samples<=0:parser.error('expected a positive sample count')
    if args.device:
        with exact_device() as io:run(io,args.samples,args.campfire)
    else:
        from image import verified
        from model import Model
        print('Offline simulation only')
        run(Model(verified()),args.samples or 3,args.campfire,args.preview)
if __name__=='__main__':main()
