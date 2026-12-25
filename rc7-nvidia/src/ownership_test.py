"""Only virtual keyboards. Observe the actual two BL call sites."""
from radio_test import *
from model import UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from pathlib import Path
def exercise(fw,tag):
    a=Model(fw)
    hits=[];writes=[]
    for addr in [0xdbb0,0xe504]:
        a.u.hook_add(UC_HOOK_CODE,lambda u,pc,*_:hits.append(pc),begin=addr,end=addr)
    a.u.hook_add(UC_HOOK_MEM_WRITE,lambda u,t,p,*_:writes.append(p),begin=RAM+0x1838,end=RAM+0x1ba9)
    def loop(end=0x7d0):
        hits.clear();writes.clear()
        a.u.ctl_remove_cache(0x7c0,0x7d4)
        a.execute(0x7c0,end)
        return tuple(hits),len(writes)
    stockcalls=(0xdbb0,0xe504)
    check(loop(0x7c8)[0]==stockcalls,'idle')
    def start():
        check(deliver(a,packet(v,tag))[27:30]==b'RC'+tag[-1:],'ACK')
    start()
    first=loop()
    if tag==b'S75PC6':
        check(first[0]==stockcalls and first[1]>=240,'RC6 baseline')
        print('RC6: stock calls and flame in same loop',first)
        return
    check(first==((),240),'exclusive first frame')
    check(loop()==((),0),'duplicate frame')
    for j in range(32):
        a.call(1)
        check(loop()==((),240 if j==31 else 0),'cadence')
    for _ in range(160):check(loop()==((),0),'LCD loop')
    check(a.send(report(5,2))[25:29]==bytes(v),'monitor')
    deliver(a,packet(v,b'S75PC5'))
    check(loop(0x7c8)[0]==stockcalls,'monitor only')
    start()
    check(loop()==((),240),'restart')
    a.send(report(0,3))
    check(loop(0x7c8)[0]==stockcalls,'stop')
    start()
    for _ in range(60000):a.call(1)
    check(loop(0x7c8)[0]==stockcalls,'timeout')
    start()
    check(a.send(bytes([4,32])+bytes(6)+bytes([8])+bytes(55))[3]==1,'RGB')
    check(loop(0x7c8)[0]==stockcalls,'wired priority')
    print('RC7: exclusive, cadence, screen, PC5, stop, timeout and USB priority PASS')
old=Path(__file__).resolve().parents[2]/'rc6'/'S75-V110-PANEL-RC6.bin'
if old.exists():exercise(old.read_bytes(),b'S75PC6')
exercise(fw,b'S75PC7')


