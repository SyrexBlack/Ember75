from image import verified,stock,check
from model import Model,RAM
from metrics import report
def packet(v,tag=b'S75PC5'):
    f=bytes([2,10,38])+tag+bytes(v)+bytes(18)
    return f+bytes([sum(f)%256])
def deliver(m,f,bad=False):
    b=b'\x81'+f
    m.u.mem_write(RAM+0x26bc,b+bytes([(sum(b)+bad)%256]))
    m.call(4)
    return bytes(m.u.mem_read(RAM+0x14d5,32))
fw=verified()
m=Model(fw)
v=(25,62,81,57)
for data,bad in [(packet(v,b'ABCDEF'),False),(packet(v),True),(packet((101,2,3,4)),False)]:
    a=deliver(m,data,bad)
    check(a[27:30]!=b'RC5','false activation')
    check(m.send(report(5,1))[16]==0,'invalid data rendered')
for i,values in enumerate([v,(62,75,1,55)]):
    a=deliver(m,packet(values))
    check(a[27:30]==b'RC5' and a[31]==sum(a[:31])%256,'radio ACK '+a.hex())
    for _ in range(160):m.call(2);m.call(3)
    status=m.send(report(5,2))
    check(status[16:20]==bytes([1,115,1,0]) and status[25:29]==bytes(values),'render')
    check(m.lcd.image().tobytes()==Model(fw).update(values,1).tobytes(),'LCD mismatch')
check(m.send(report(0,3))[3]==1,'stop')
print('PASS: UART wrapped version frames, bad checksum, foreign tag, range, two renders, USB stop')
