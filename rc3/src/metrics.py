import time
from pathlib import Path

def report(action,seq,values=(0,0,0,0)):
    if action not in (0,1,2,3,4) or len(values)!=4:raise ValueError('invalid report')
    if action!=1 and any(values): raise ValueError('expected empty values')
    if any(not 0<=v<=mx for v,mx in zip(values,(100,100,100,150))):raise ValueError('sensor range')
    return bytes([4,125,3,0,80,67,action,seq%256,*values])+bytes(52)

def accepted(packet):
    return packet[:3]+bytes([1])+packet[4:12]+b'PC03'+bytes(48)

def ticks():
    import ctypes as c,psutil,os
    a=c.WinDLL(str(Path(os.environ['SystemRoot'])/'System32'/'atiadlxx.dll'))
    malloc=c.CDLL('msvcrt').malloc
    malloc.restype=c.c_void_p
    malloc.argtypes=[c.c_int]
    ctx=c.c_void_p()
    if a.ADL2_Main_Control_Create(malloc,1,c.byref(ctx)): raise RuntimeError('ADL init')
    try:
        # ADLPMLogDataOutput, sensors 8 (edge) and 19 (graphics activity).
        b=(c.c_int*513)()
        b[0]=c.sizeof(b)
        psutil.cpu_percent()
        while True:
            samples=[]
            for i in range(5):
                if a.ADL2_New_QueryPMLogData_Get(ctx,0,b) or not (b[17] and b[39]):raise RuntimeError('GPU sensors unavailable')
                samples.append(b[40])
                if i<4:yield None
            yield (round(psutil.cpu_percent()),round(psutil.virtual_memory().percent),round(sum(samples)/len(samples)),b[18])
    finally:a.ADL2_Main_Control_Destroy(ctx)


def sample():
    source=ticks()
    try:
        while True:
            time.sleep(.2)
            v=next(source)
            if v is not None:yield v
    finally:source.close()
