"""One FF60 version query by default, --live requires RC7 ACK on every frame."""
from pathlib import Path
import sys,time,argparse
from metrics import sample

import hid
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--monitor-only',action='store_true')
    args=parser.parse_args()
    x,=[x for x in hid.enumerate(0x5ac,0x24f) if (x['product_string'],x['interface_number'],x['usage_page'],x['usage'],x['release_number'])==('2.4G Dongle',3,0xff60,97,0x138)]
    if hid.enumerate(0xc45,0x800a):raise RuntimeError('Wired keyboard present')
    expected=(Path(__file__).resolve().parents[2]/'S75-V110-BASE.bin').read_bytes()[0x8f80:0x8f9c]
    root=Path(__file__).resolve().parents[1]
    stop=root/'radio.stop'
    if args.live:stop.unlink(missing_ok=True)
    d=hid.device();d.open_path(x['path'])
    stream=sample()
    try:
        for i,v in enumerate(stream):
            if args.live and hid.enumerate(0xc45,0x800a):return
            ending=args.live and stop.exists()
            tag=b'S75PC5' if ending or args.monitor_only else b'S75PC7'
            f=bytes([2,10,(38+i)%256])+tag+bytes(v)+bytes(18)
            f+=bytes([sum(f)%256])
            if d.write(bytes(1)+f)!=33:raise IOError('Short output')
            b=bytes(d.read(32,1500))
            if len(b)!=32 or b[:3]!=f[:3] or sum(b[:31])%256!=b[31] or b[3:27]!=expected[:24]:
                raise IOError('Unverified response. Wake keyboard and check receiver.')
            if b[3:31]==expected:
                print('V1.10 metadata match. No RC7 telemetry acknowledgment. Stopped.');return
            if b[27:30]!=b'RC'+tag[-1:]:raise IOError('Unrecognized firmware')
            if ending:
                (root/'radio.txt').write_text('Stopped. PC5 acknowledged.')
                return
            print('ACK',v,'setup',b[30],flush=True)
            if not args.live:return
            (root/'radio.txt').write_text(time.strftime('%H:%M:%S ')+f'ACK {i+1} {v} setup={b[30]}')
    finally:
        stream.close();d.close()
if __name__=='__main__':
    import ctypes as c
    k=c.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.restype=c.c_void_p
    k.CreateMutexW.argtypes=[c.c_void_p,c.c_int,c.c_wchar_p]
    k.CloseHandle.argtypes=[c.c_void_p]
    c.set_last_error(0)
    h=k.CreateMutexW(None,False,r'Local\Ember75Radio')
    if not h:raise c.WinError(c.get_last_error())
    duplicate=c.get_last_error()==183
    try:
        if duplicate:raise SystemExit('Radio client already active')
        main()
    finally:k.CloseHandle(h)
