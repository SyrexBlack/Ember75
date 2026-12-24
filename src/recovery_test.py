"""Only virtual devices. No hardware I/O or programming."""
from image import verified,stock,check,reverse,SLOT,MANIFEST
from model import Model,RAM,UC_ARM_REG_PC,UC_HOOK_CODE,UC_ARM_REG_LR
from tests import boot
from metrics import report,accepted
import json

DRAW=SLOT+2048
def rom(m):
    u=m.u
    for p in (0x40000000,0x40002000,0x40004000,0x40006000,0x4000a000,0x40044000,0x40048000,0x4005e000,0x40060000,0xe000e000,0x1fff0000):
        u.mem_map(p,4096)
    m.fifo=bytearray(bytes.fromhex('aa42895aff7162cc')+bytes(248))
    m.put(RAM+0x135a,1)
    n=m.usb_writes
    m.sub(0x1924)
    u.emu_start(0x187f,0x1fff0300,count=30000)
    check(u.reg_read(UC_ARM_REG_PC)==0x1fff0300 and m.usb_writes-n==64,'ROM entry')
def forbid(u,pc,size,data):
    raise AssertionError('renderer executed in safe mode')
def protected(m):
    m.u.hook_add(UC_HOOK_CODE,forbid,begin=DRAW,end=DRAW+1023)
    for p in (0x132d0,0x132fe):
        m.u.hook_add(UC_HOOK_CODE,forbid,begin=p,end=p)
    return m
def exchange(m,action,ok=True):
    p=report(action,21,(35,71,21,49) if action==1 else (0,0,0,0))
    r=m.send(p)
    check(r==accepted(p) if ok else r[3]==255,'unexpected reply '+str(action))
def safe(m):
    exchange(m,2)
    exchange(m,1,False)
    for i in [0,1,2]:m.call(i)
    # Stock painter streams assets from the external chip. Verify dispatch only.
    seen=[]
    def painter(u,*args):
        seen.append(1)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    m.u.hook_add(UC_HOOK_CODE,painter,begin=0xedfa,end=0xedfa)
    m.call(3)
    check(seen==[1],'missing stock painter')
    p=bytes([4,5])+bytes(6)+bytes([1])+bytes(55)
    check(m.send(p)[3]==1,'stock USB info')
    m.call(0)
    check(m.get_report()==stock()[0x8f80:0x8fc0],'device info mismatch')
    m.call(0)
    check(m.send(bytes([4,2])+bytes(62))[3]==1,'stock USB end')
    rom(m)
def verify():
    fw=verified()
    rom(Model(stock()))
    safe(protected(Model(fw)))
    print('PASS: V1.10 and RC4 reach ROM entry. Unarmed telemetry rejected.')
    m=Model(fw)
    m.update((51,64,28,47),1)
    protected(m)
    exchange(m,4)
    m.call(2)
    check(m.returned==1,'home redraw')
    exchange(m,3,False)
    exchange(m,0)
    exchange(m,3,False)
    safe(m)
    print('PASS: lock during rendering session, no re-arm, stock USB and ROM entry')
    m=Model(fw)
    exchange(m,3);exchange(m,1)
    m.u.hook_add(UC_HOOK_CODE,lambda u,*args:u.emu_stop(),begin=DRAW,end=DRAW+1023)
    m.u.emu_start(0x7c9,0x7cc,count=30000)
    check(DRAW<=m.u.reg_read(UC_ARM_REG_PC)<DRAW+1024,'renderer interruption')
    state=m.u.mem_read(RAM+0x2e68,32)
    check(any(state),'no active state')
    init=boot(fw,0xa5)
    check(init[0x2e68:0x2e88]==bytes(32),'reset')
    m=protected(Model(fw))
    m.u.mem_write(RAM+0x2e68,init[0x2e68:0x2e88])
    safe(m)
    print('PASS: interruption inside draw, new startup clears state, stock USB and ROM entry')
    broken=bytearray(fw)
    for variant in (0,1):
        if variant==0:broken[DRAW]^=1
        else:broken[DRAW:DRAW+1024]=bytes([255])*1024
        m=protected(Model(bytes(broken)))
        exchange(m,3,False)
        safe(m)
    print('PASS: corrupt byte and missing display page, activation blocked, ROM entry reached')
    m=Model(fw)
    exchange(m,3)
    for i in range(60000):m.call(1)
    safe(protected(m))
    base=reverse(fw,json.loads(MANIFEST.read_text())['module_size'])
    check(base==stock(),'file restoration')
    print('PASS: expired activation, offline reversal to exact BASE. No physical rollback tested.')
if __name__=='__main__':verify()
