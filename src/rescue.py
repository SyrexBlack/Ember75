"""Early RC4 USB helper. Contains no erase, program or protection commands."""
import sys,time,argparse
from host import exact_device

BEACON=b'S75RC4USB'
HFD=bytes.fromhex('aa42895aff7162cc')+bytes(56)
INFO=bytes.fromhex('01aa5500')+bytes(60)
RETURN=bytes.fromhex('07aa5500')+bytes(60)

def recognize(packet):
    return len(packet)==64 and packet[:9]==BEACON and packet[9] in (0,1) and not any(packet[10:])

def enter(io,beacon,leave=False,delay=time.sleep):
    if not recognize(beacon):raise ValueError('Missing early RC4 identification')
    io.set_report(HFD)
    delay(1.5)
    io.set_report(INFO)
    delay(.18)
    reply=io.get_report()
    if len(reply)!=64 or reply[:10]!=bytes.fromhex('01aa5500fafafafa2005'):
        raise IOError('Loader identity unconfirmed. Stop and inspect the device.')
    print('SN32F29x loader replied. Option bytes',reply[12:16].hex(' '))
    if leave:
        io.set_report(RETURN)
        print('Return requested. Verify normal USB enumeration and typing.')
    else:print('Loader left active. No firmware or options written.')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--listen',action='store_true',help='Only read the RC4 startup marker')
    mode.add_argument('--probe-return',action='store_true',help='Enter ROM, check family, request return')
    mode.add_argument('--enter',action='store_true',help='Enter ROM for service, leave it active')
    args=parser.parse_args()
    print('Waiting up to 60 seconds. Start wired RC4 with Campfire and all other clients closed.',flush=True)
    end=time.monotonic()+60
    while time.monotonic()<end:
        matched=False
        try:
            with exact_device() as io:
                packet=io.get_report()
                if recognize(packet):
                    matched=True
                    print('RC4 startup marker. Panel check:', 'FAILED' if packet[9] else 'OK',flush=True)
                    if not args.listen:enter(io,packet,args.probe_return)
                    return
        except RuntimeError as err:
            if not str(err).startswith('Need one matching'):raise
        except OSError:
            if matched:raise
        time.sleep(.15)
    sys.exit('No RC4 startup marker. No mode change requested.')
if __name__=='__main__':main()
