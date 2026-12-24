"""Startup tests against the linked image. Stop at ROM, never simulate an ISP ACK."""
from image import verified,stock,check,SLOT,EARLY,reverse,MANIFEST
from model import Model,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_HOOK_CODE,RAM,CMD
from unicorn.arm_const import UC_ARM_REG_PRIMASK,UC_ARM_REG_R0
from tests import boot
from rescue import recognize,HFD,enter
import json

USB=0x4005c000
def setup(data):
    m=Model(data)
    u=m.u
    u.mem_write(RAM,boot(data,0xa5))
    for p in (0x40000000,0x40002000,0x40004000,0x40006000,0x4000a000,0x40044000,0x40048000,0x4005e000,0x40060000,0xe000e000,0x1fff0000,0x40010000):
        u.mem_map(p,4096)
    def deny(u,addr,size,user):
        raise AssertionError('unexpected execution at '+hex(addr))
    for a,b in [(SLOT,EARLY-1),(0x132d0,0x132fe),(0xb086,0xb086),(0xeda4,0xeda4)]:
        u.hook_add(UC_HOOK_CODE,deny,begin=a,end=b)
    def skip_delay(u,addr,size,user):
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    # Accelerate only the inner clock-dependent delay.
    u.hook_add(UC_HOOK_CODE,skip_delay,begin=0x7f4c,end=0x7f4c)
    u.mem_map(0x40062000,4096)
    u.mem_write(0x40060008,(64).to_bytes(4,'little'))
    def clock(u,pc,size,user):
        u.mem_write(0x4006000c,(0x44).to_bytes(4,'little'))
    u.hook_add(UC_HOOK_CODE,clock,begin=0x13c10,end=0x13c10)
    u.emu_start(0x775,0x778,count=100000)
    check(u.reg_read(UC_ARM_REG_PC)==0x778,'USB init')
    check(int.from_bytes(u.mem_read(USB+16,4),'little')==0xf8000004,'USB CFG')
    check(int.from_bytes(u.mem_read(0xe000e100,4),'little')&2,'IRQ1 not enabled')
    return m

def window(fw,stop_at,bad):
    m=setup(fw);u=m.u
    waits=[]
    def count(u,addr,size,user):
        waits.append(u.reg_read(UC_ARM_REG_R0))
        if len(waits)==stop_at:u.emu_stop()
    u.hook_add(UC_HOOK_CODE,count,begin=0x7f78,end=0x7f78)
    u.emu_start(0x779,0x77e,count=700000)
    check(waits[0]==100 and all(v==1 for v in waits[1:]),'delay arguments')
    if not stop_at:
        check(len(waits)==4501 and u.reg_read(UC_ARM_REG_PC)==0x77e,'startup timeout')
        check(not recognize(bytes(u.mem_read(CMD,64))),'stale beacon')
        return
    check(len(waits)==stop_at and not u.reg_read(UC_ARM_REG_PRIMASK),'window or interrupts')
    # Run GET at its stock handler, without allowing the normal panel poll.
    from unicorn.arm_const import UC_ARM_REG_SP
    m.sp=u.reg_read(UC_ARM_REG_SP)
    m.sub(0x1c38)
    packet=bytes(m.fifo)
    check(recognize(packet) and packet[9]==bad,'beacon contents')
    # Inject completed USB transactions via the original IRQ vector.
    irq=int.from_bytes(fw[0x44:0x48],'little')
    check(irq==0xedf,'USB vector')
    m.fifo=bytearray(HFD+bytes(192))
    m.put(RAM+0x135a,1)
    u.mem_write(USB+4,(1<<21).to_bytes(4,'little'))
    before=m.usb_writes
    # Interrupted stack is deliberately retained during the simulated ISR.
    u.reg_write(UC_ARM_REG_LR,0x3f001)
    u.emu_start(irq,0x3f000,count=10000)
    check(u.reg_read(UC_ARM_REG_PC)==0x3f000 and m.usb_reads==16,'SET interrupt failed')
    u.mem_write(USB+4,(1<<22).to_bytes(4,'little'))
    u.emu_start(irq,0x1fff0300,count=30000)
    check(u.reg_read(UC_ARM_REG_PC)==0x1fff0300 and m.usb_writes-before==64,'ROM handoff failed')

def run():
    fw=verified()
    window(fw,0,False)
    window(fw,2,False)
    window(fw,4490,False)
    print('PASS: USB init, IRQ1 enabled, timeout, early/late ROM entry before application')
    for off in (0,1024,2048):
        broken=bytearray(fw)
        broken[SLOT+off:SLOT+off+1024]=bytes([255])*1024
        window(bytes(broken),5500,True)
    broken=bytearray(fw)
    broken[SLOT:EARLY]=bytes(3072)
    broken[0xb086:0xb088]=bytes.fromhex('fee7')
    window(bytes(broken),5500,True)
    print('PASS: all three single-page losses and entire extension loss, held past timeout, ROM entry')
    class Reject:
        def set_report(self,p):raise AssertionError('should not send')
    for bad in (bytes(64),b'S75RC2USB'+bytes(55),b'S75RC4USB'+bytes([2])+bytes(54)):
        try:enter(Reject(),bad)
        except ValueError:pass
        else:raise AssertionError('bad identity accepted')
    meta=json.loads(MANIFEST.read_text())
    restored=reverse(fw,meta['module_size'])
    check(restored==stock(),'file restore')
    check(boot(restored,0xff)==boot(stock(),0xff),'stock reset')
    print('PASS: false markers rejected. Reversed file identical to BASE, stock reset to CRT.')
    print('Not tested: physical enumeration, ROM execution, erase, programming or device rollback.')
if __name__=='__main__':run()

