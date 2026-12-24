"""Regression tests at AULA V1.10 parser and screen-service boundaries."""
from image import stock,verified,check
from model import Model,Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_ARM_REG_SP,UC_ARM_REG_PC,CTX,RAM,struct
from metrics import report,accepted
from compare import compare,changed_pages
from host import Link,HidIO
from flames import flames

def files(fw):
    base=stock()
    compare(base,base,base)
    for pair in [(base[:-1],base[:-1]),(base,fw),(fw,fw)]:
        try:compare(*pair,base)
        except ValueError:pass
        else:raise AssertionError('unsafe dump check')
    check(changed_pages(base,fw)==[0,0x400,0x19800,0x1a000,0x1a400,0x1a800,0x1ac00],'unexpected flash regions')
    print('PASS: synthetic file checks, refusal of truncated, inconsistent and wrong input')

def client_test(fw):
    class Loopback:
        def __init__(self,img,prefix):self.m=Model(img);self.prefix=prefix
        def send_feature_report(self,data):
            check(len(data)==65 and data[0]==0,'Windows HID prefix')
            self.m.set_report(data[1:])
            return len(data)
        def get_feature_report(self,rid,n):
            check((rid,n)==(0,65),'GET_REPORT length')
            return self.prefix+self.m.get_report()
    wrong=Link(HidIO(Loopback(stock(),bytes(1))))
    try:wrong.panel(2)
    except RuntimeError:pass
    else:raise AssertionError('stock ACK accepted')
    check(not wrong.ready,'host enabled on stock')
    for prefix in (bytes(1),bytes()):
        bus=Loopback(fw,prefix)
        client=Link(HidIO(bus))
        client.panel(2)
        client.panel(3)
        client.panel(1,(47,76,45,43))
        client.fire(next(flames()))
        client.panel(0)
        bus.m.call(2)
        check(bus.m.returned==1,'failed to leave display')
    print('PASS: Windows report framing through loopback, stock guard, real Campfire packet layout')

def boot(raw,pattern):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    u.mem_map(0,len(raw))
    u.mem_write(0,raw)
    u.mem_protect(0,len(raw),5)
    u.mem_map(RAM,0x8000)
    u.mem_write(RAM,bytes([pattern])*0x8000)
    for a in (0x40062000,0x4005e000,0x40034000):u.mem_map(a,0x1000)
    sp,entry=struct.unpack_from('<II',raw)
    u.reg_write(UC_ARM_REG_SP,sp)
    u.emu_start(entry,0x12c,count=150000)
    check(u.reg_read(UC_ARM_REG_PC)==0x12c and u.reg_read(UC_ARM_REG_SP)==sp,'startup did not reach CRT')
    return bytes(u.mem_read(RAM,0x8000))

def cold_start(fw):
    for pattern in (0xa5,0xff):
        base=boot(stock(),pattern)
        trial=boot(fw,pattern)
        check(base[:0x2e68]==trial[:0x2e68] and base[0x2e88:]==trial[0x2e88:],'startup damaged SRAM')
        check(base[0x2e68:0x2e88]==bytes([pattern])*32 and trial[0x2e68:0x2e88]==bytes(32),'new state not cleared')
    print('PASS: reset vector -> CRT, two nonzero RAM patterns, only the extra 32 bytes differ')

def traffic(fw):
    m=Model(fw)
    old=Model(stock())
    for i in [0,1,2,3]:
        m.call(i)
        old.call(i)
    check(m.u.mem_read(RAM,0x2a68)==old.u.mem_read(RAM,0x2a68),'changed stock idle behavior')
    query=report(2,212)
    check(old.send(query)!=accepted(query),'positive query on unmodified keyboard')
    check(m.send(query)==accepted(query),'RC not detected')
    m.call(2);m.call(3)
    check(not m.lcd.count,'query started drawing')
    check(m.send(report(3,80))[3]==1,"arm failed")
    m.put(RAM+0x239,2)
    check(m.send(report(1,1,(4,5,6,7)))[3]==255,'non-home update')
    m.put(RAM+0x239,1)
    m.put(RAM+0x2b4,0)
    check(m.send(report(1,1,(4,5,6,7)))[3]==255,'asleep update')
    m.put(RAM+0x2b4,1)
    m.update((41,53,62,47),255)
    old=Model(stock())
    for a in (old,m):
        header=bytes([4,32])+bytes(6)+bytes([8])+bytes(55)
        check(a.send(header)[3]==1 and a.get(CTX)==2,'RGB header')
        for k in range(8):
            words=bytes(v for j in range(16) for v in (1+j+16*k,163,j+50,4)) if k<5 else bytes(64)
            a.set_report(words)
            check(a.get(CTX+12)==7-k,'incorrect number of RGB buffers')
        check(a.get(CTX)==3,'RGB not done')
        check(a.send(bytes([4,2])+bytes(62))[3]==1 and a.get(CTX)==0,'RGB commit')
    for addr,n in [(0x1838,3*0x126),(0xbc,40)]:
        check(m.u.mem_read(RAM+addr,n)==old.u.mem_read(RAM+addr,n),'stock RGB mismatch')
    check(any(m.u.mem_read(RAM+0x1838,0x126)),'no palette data')
    m.put(RAM+0x218,99);m.put(RAM+0x219,2)
    m.put(RAM+0x235,0);m.put(RAM+0x236,49);m.put(RAM+0x21a8+49,14)
    m.call(2);m.call(3)
    check(m.get(RAM+0x219)==99 and m.get(RAM+0x236)==0,'clock queue')
    pic=m.update((57,77,30,50),256)
    check(pic.tobytes()==Model(fw).update((57,77,30,50),0).tobytes(),'screen glitch after RGB')
    print('PASS: USB SET/GET FIFO, stock query rejection, idle, page guards, 8 RGB blocks + commit, clock queue, seq wrap')

def verify(fw):
    m=Model(fw)
    valid=bytes([4,125,3,0,80,67,1,113,36,68,25,54])+bytes(52)
    for index,value in [(2,0),(3,1),(4,0),(6,2),(8,101),(9,101),(10,101),(11,151),(63,1)]:
        packet=bytearray(valid);packet[index]=value
        check(m.send(bytes(packet))[3]==255,'invalid packet was accepted')
    check(m.lcd.count==0,'bad report rendered')
    # Feed stock per-key RGB header with and without our dispatcher.
    normal=Model(stock())
    rgb=bytes([4,32])+bytes(6)+bytes([8])+bytes(55)
    for a in [normal,m]:
        r=a.send(rgb)
        check(r[3]==1 and a.get(CTX)==2 and a.get(CTX+2)==1 and a.get(CTX+12)==8,'RGB header')
    check(m.u.mem_read(CTX,40)==normal.u.mem_read(CTX,40),'RGB context mismatch')
    m=Model(fw)
    full=m.update((100,100,100,150),0)
    for j in range(4):
        check(full.getpixel((128,67+52*j))!=full.getpixel((0,0)),'bar ended too early')
    low=m.update((0,0,0,0),1)
    check(low.tobytes()==Model(fw).update((0,0,0,0),3).tobytes(),'stale digits')
    saved=m.lcd.count
    m.update((0,0,0,0),2)
    check(m.lcd.count==saved,'unchanged frame was redrawn')
    m.update((0,0,73,0),3)
    check(m.lcd.count>saved and not m.lcd.spi_flash,'GPU-only render')
    new=m.lcd.image()
    for y in range(240):
        if not (133<=y<185):
            check(new.crop((0,y,135,y+1)).tobytes()==low.crop((0,y,135,y+1)).tobytes(),'changed unrelated row')
    check(m.send(valid)[3]==1,'accepted frame')
    for _ in range(59999):m.call(1)
    m.call(2)
    check(not m.returned,'premature timeout')
    m.call(1)
    m.call(2)
    check(m.returned==1 and m.get(RAM+0x218)!=m.get(RAM+0x219),'no home request on timeout')
    check(m.send(report(3,85))[3]==1,'re-arm failed')
    check(m.send(valid)[3]==1,'restart failed')
    stop=report(0,89)
    check(m.send(bytes(stop))[3]==1,'stop failed')
    m.call(2)
    check(m.returned==2,'no home request on stop')
    check(not m.lcd.spi_flash,'external flash activity')
    print('PASS: bad packets, RGB header, full-scale and zero, no stale pixels, dirty rows, timeout and stop, no external flash data')
if __name__=='__main__':
    fw=verified()
    files(fw)
    cold_start(fw)
    traffic(fw)
    client_test(fw)
    verify(fw)
