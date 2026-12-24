"""Unicorn model of the prebuilt BIN. This module has no HID device access."""
import argparse,struct
from PIL import Image
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR
from image import Path,verified,check,SITES
from metrics import sample,report,accepted

class Screen:
    def __init__(self):
        self.pixels=bytearray(135*240*2)
        self.mode=None
        self.buf=bytearray()
        self.command=False
        self.count=0
        self.windows=0
        self.rect=[]
        self.spi_flash=0
    def write(self,u,access,addr,size,val,data):
        if addr==0x4004a028: self.command=True
        elif addr==0x4004a024:self.command=False
        elif addr==0x4001c01c:
            if self.command:
                self.flush()
                self.mode=val&255
            else:self.buf.append(val&255)
            self.count+=1
        elif addr==0x4005801c:
            self.spi_flash+=1
            u.emu_stop()
    def flush(self):
        if self.mode is None:return
        if self.mode in [42,43]:
            lo,hi=struct.unpack('>HH',self.buf)
            # Original orientation 0 from 0x7ccc and 0x7aa2.
            offset=52 if self.mode==42 else 40
            if self.mode==42:self.rect=[]
            self.rect.extend((lo-offset,hi-offset))
        elif self.mode==44:
            x,x1,y,y1=self.rect
            check(0<=x<=x1<135 and 0<=y<=y1<240,repr(self.rect))
            stride=(x1+1-x)*2
            check(len(self.buf)==stride*(y1-y+1),'wrong LCD data size')
            for j in range(y1-y+1):
                a=((y+j)*135+x)*2
                self.pixels[a:a+stride]=self.buf[j*stride:(j+1)*stride]
            self.windows+=1
        else:raise ValueError(('unexpected LCD opcode',self.mode))
        self.buf.clear()
        self.mode=None
    def image(self):
        self.flush()
        out=Image.new('RGB',(135,240))
        out.putdata([((x>>11)*255//31,((x>>5)&63)*255//63,(x&31)*255//31) for (x,) in struct.iter_unpack('>H',self.pixels)])
        return out

RAM=0x20000000
CTX=RAM+0xbc
FLAGS=RAM+0x3c
CMD=RAM+0x135c
class Model:
    def __init__(self,fw):
        self.lcd=Screen()
        self.u=u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
        u.mem_map(0,len(fw));u.mem_write(0,fw)
        u.mem_protect(0,len(fw),5)
        u.mem_map(RAM,0x8000)
        self.sp=struct.unpack_from('<I',fw)[0]
        u.reg_write(UC_ARM_REG_SP,self.sp)
        # Work at the main loop boundary, with an initialized portrait panel.
        u.mem_write(RAM+0x20b,bytes([52,40]))
        self.put(RAM+0x239,1)
        self.put(RAM+0x2b4,1)
        for addr in [0x4001c000,0x40046000,0x4004a000,0x40058000,0x4005c000]:
            u.mem_map(addr,0x1000)
        for addr,stop in [(0x4001c01c,0x4001c01c),(0x4004a024,0x4004a028),(0x4005801c,0x4005801c)]:
            u.hook_add(UC_HOOK_MEM_WRITE,self.lcd.write,begin=addr,end=stop)
        self.returned=0
        self.fifo=bytearray(64)
        self.usb_reads=self.usb_writes=0
        def fifo(emu,access,addr,size,value,data):
            # The SET and GET handlers access 16 words by offset. Emulate the
            # EP0 buffer and completion, not a physical USB link.
            ctl=0x4005c080
            cmd=int.from_bytes(emu.mem_read(ctl,4),'little')
            if cmd==0:return
            offset=int.from_bytes(emu.mem_read(ctl-8,4),'little')
            check(offset%4==0 and 0<=offset<=252,'FIFO word out of bounds')
            if cmd==2:
                self.usb_reads+=1
                emu.mem_write(ctl-4,bytes(self.fifo[offset:offset+4]))
            elif cmd==1:
                self.usb_writes+=1
                self.fifo[offset:offset+4]=emu.mem_read(ctl-4,4)
            else:raise ValueError('unsupported USB operation')
            emu.mem_write(ctl,bytes(4))
        u.hook_add(UC_HOOK_MEM_READ,fifo,begin=0x4005c080,end=0x4005c080)
        def home(emu,addr,size,data):self.returned+=1
        u.hook_add(UC_HOOK_CODE,home,begin=0xfe96,end=0xfe96)
        def rtc(emu,addr,size,data):
            # Skip only the physical RTC read. Stock queueing runs unchanged.
            emu.reg_write(UC_ARM_REG_PC,emu.reg_read(UC_ARM_REG_LR))
        u.hook_add(UC_HOOK_CODE,rtc,begin=0x13a4e,end=0x13a4e)
    def get(self,a):return self.u.mem_read(a,1)[0]
    def put(self,a,b):self.u.mem_write(a,bytes([b]))
    def execute(self,p,end):
        u=self.u
        try:u.emu_start(p|1,end,count=400000)
        except Exception as e:raise RuntimeError('at %x'%u.reg_read(UC_ARM_REG_PC)) from e
        check(not self.lcd.spi_flash,'unexpected external flash traffic')
        check(u.reg_read(UC_ARM_REG_PC)==end and u.reg_read(UC_ARM_REG_SP)==self.sp,'execution did not return cleanly')
    def call(self,idx):
        p=SITES[idx]
        self.execute(p,p+4)
    def sub(self,p):
        self.u.reg_write(UC_ARM_REG_LR,0x3f001)
        self.execute(p,0x3f000)
    def set_report(self,packet):
        check(len(packet)==64,'report length')
        self.fifo[:]=packet
        self.put(RAM+0x135a,1)
        self.u.mem_write(RAM+0x1344,(1<<15).to_bytes(4,'little'))
        self.u.mem_write(0x4005c004,(1<<24).to_bytes(4,'little'))
        before=self.usb_reads
        self.sub(0x1924)
        check(self.usb_reads==before+16 and bytes(self.u.mem_read(CMD,64))==packet,'SET_REPORT')
        self.sub(0x187e)
        self.call(0)
    def get_report(self):
        before=self.usb_writes
        self.sub(0x1c38)
        check(self.usb_writes==before+16,'GET_REPORT')
        self.call(0)
        return bytes(self.fifo)
    def send(self,packet):
        self.set_report(packet)
        return self.get_report()
    def update(self,values,seq,active=True):
        if active and not getattr(self,'started',False):
            arm=report(3,seq)
            check(self.send(arm)==accepted(arm),'arm rejected')
            self.started=True
        frame=report(int(active),seq,values)
        reply=self.send(frame)
        check(reply==accepted(frame),'metrics rejected')
        for _ in range(150 if not self.lcd.windows else 36):
            self.call(2);self.call(3)
        return self.lcd.image()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--live',type=int,default=0,help='number of samples from the Windows PC, 0 runs fixtures')
    parser.add_argument('--out',type=Path,default=Path('preview.png'))
    args=parser.parse_args()
    m=Model(verified())
    cases=[(100,100,100,110),(0,0,0,0),(42,61,83,56)]
    src=sample() if args.live else iter(cases)
    try:
        for i in range(args.live or len(cases)):
            v=next(src)
            img=m.update(v,i)
            print('input',v,'LCD windows',m.lcd.windows,'external flash bytes',m.lcd.spi_flash,flush=True)
            img.save(args.out)
    finally:
        if args.live:src.close()
if __name__=='__main__':main()
