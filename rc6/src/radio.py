"""One FF60 version query by default, --live requires RC6 ACK on every frame."""
from pathlib import Path
import sys,time,argparse
from metrics import sample

import hid
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true')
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
            if args.live and (stop.exists() or hid.enumerate(0xc45,0x800a)):return
            f=bytes([2,10,(38+i)%256])+b'S75PC6'+bytes(v)+bytes(18)
            f+=bytes([sum(f)%256])
            if d.write(bytes(1)+f)!=33:raise IOError('Short output')
            b=bytes(d.read(32,1500))
            if len(b)!=32 or b[:3]!=f[:3] or sum(b[:31])%256!=b[31] or b[3:27]!=expected[:24]:
                raise IOError('Unverified response. Wake keyboard and check receiver.')
            if b[3:31]==expected:
                print('V1.10 metadata match. No RC6 telemetry acknowledgment. Stopped.');return
            if b[27:30]!=b'RC6':raise IOError('Unrecognized firmware')
            print('ACK',v,'setup',b[30],flush=True)
            if not args.live:return
            (root/'radio.txt').write_text(time.strftime('%H:%M:%S ')+f'ACK {i+1} {v} setup={b[30]}')
    finally:
        stream.close();d.close()
if __name__=='__main__':raise SystemExit('RC6 disabled: observed rapid flicker. Use RC5 monitoring only.')
