import time
from pathlib import Path

def report(action,seq,values=(0,0,0,0)):
    if action not in (0,1,2,3,4,5,6) or len(values)!=4:raise ValueError('invalid report')
    if action not in (1,6) and any(values): raise ValueError('expected empty values')
    if any(not 0<=v<=mx for v,mx in zip(values,(100,100,100,150))):raise ValueError('sensor range')
    return bytes([4,125,3,0,80,67,action,seq%256,*values])+bytes(52)

def accepted(packet):
    return packet[:3]+bytes([1])+packet[4:12]+(b'PC08' if packet[6]==6 else b'PC04')+bytes(48)

class Counters:
    def __init__(self):
        import win32pdh as pdh
        self.p=pdh
        self.q=pdh.OpenQuery()
        try:
            self.cpu=pdh.AddEnglishCounter(self.q,r'\Processor Information(_Total)\% Processor Time')
            self.gpu=pdh.AddEnglishCounter(self.q,r'\GPU Engine(*)\Utilization Percentage')
            pdh.CollectQueryData(self.q)
        except Exception:
            self.close()
            raise
    def close(self):
        self.p.CloseQuery(self.q)
    def read(self):
        p=self.p
        p.CollectQueryData(self.q)
        cpu=p.GetFormattedCounterValue(self.cpu,p.PDH_FMT_DOUBLE)[1]
        totals={}
        for name,val in p.GetFormattedCounterArray(self.gpu,p.PDH_FMT_DOUBLE).items():
            if '_luid_' not in name:continue
            key=name.split('_luid_',1)[1].split('_engtype_',1)[0]
            totals[key]=totals.get(key,0)+max(0,val)
        if not totals:raise RuntimeError('No GPU counters')
        return tuple(min(100,max(0,round(v))) for v in (cpu,max(totals.values())))

def ticks():
    import ctypes as c,psutil,os
    a=c.WinDLL(str(Path(os.environ['SystemRoot'])/'System32'/'atiadlxx.dll'))
    malloc=c.CDLL('msvcrt').malloc
    malloc.restype=c.c_void_p
    malloc.argtypes=[c.c_int]
    ctx=c.c_void_p()
    if a.ADL2_Main_Control_Create(malloc,1,c.byref(ctx)): raise RuntimeError('ADL init')
    counters=None
    try:
        # ADLPMLogDataOutput, sensors 8 (edge) and 19 (graphics activity).
        b=(c.c_int*513)()
        b[0]=c.sizeof(b)
        psutil.cpu_percent()
        try:counters=Counters()
        except Exception:pass
        while True:
            samples=[]
            for i in range(5):
                if a.ADL2_New_QueryPMLogData_Get(ctx,0,b) or not (b[17] and b[39]):raise RuntimeError('GPU sensors unavailable')
                samples.append(b[40])
                if i<4:yield None
            cpu,gpu=round(psutil.cpu_percent()),round(sum(samples)/len(samples))
            try:
                if counters is None:counters=Counters()
                else:cpu,gpu=counters.read()
            except Exception:
                if counters:counters.close()
                counters=None
            yield cpu,round(psutil.virtual_memory().percent),gpu,b[18]
    finally:
        if counters:counters.close()
        a.ADL2_Main_Control_Destroy(ctx)


def sample():
    source=ticks()
    try:
        while True:
            time.sleep(.2)
            v=next(source)
            if v is not None:yield v
    finally:source.close()
