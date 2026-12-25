from radio_test import *
from flames import keys
from struct import unpack
m=Model(fw)
base=RAM+0x1838
slots={fw[0x14cfe+k] for k,x,y in keys}
check(len(slots)==80,'layout')
def fill():
    m.u.mem_write(base,bytes([0xab])*882)
def colors():
    return unpack('<441H',m.u.mem_read(base,882))
fill()
deliver(m,packet(v,b'S75PC5'))
m.call(2)
check(all(a==0xabab for a in colors()),'old protocol changed LEDs')
a=deliver(m,packet(v))
check(a[27:30]==b'RC7','RC7 ACK')
frames=set()
for j in range(64):
    fill()
    for _ in range(32):m.call(1)
    m.call(5);m.call(6);m.call(2)
    c=colors()
    for i,val in enumerate(c):
        check((val<=210 if i%147 in slots else val==0xabab),'slot '+str(i))
    frames.add(c)
check(len(frames)==64 and any(max(c[:14])>180 for c in frames),'motion/sparks')
m.send(report(1,1,v))
fill();m.call(2)
check(all(a==0xabab for a in colors()),'USB takeover')
print('PASS: 64 distinct frames, sparks, exact 80-key map, no adjacent writes, PC5 and USB priority')
