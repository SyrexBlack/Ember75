import time
from pathlib import Path

def report(action,seq,values=(0,0,0,0)):
    if action not in (0,1,2,3,4,5,6) or len(values)!=4:raise ValueError('invalid report')
    if action not in (1,6) and any(values): raise ValueError('expected empty values')
    if any(not 0<=v<=mx for v,mx in zip(values,(100,100,100,150))):raise ValueError('sensor range')
    return bytes([4,125,3,0,80,67,action,seq%256,*values])+bytes(52)

def accepted(packet):
    return packet[:3]+bytes([1])+packet[4:12]+(b'PC08' if packet[6]==6 else b'PC04')+bytes(48)

def read_gpu(nv,device):
    load=int(nv.nvmlDeviceGetUtilizationRates(device).gpu)
    temp=int(nv.nvmlDeviceGetTemperature(device,nv.NVML_TEMPERATURE_GPU))
    if not (0<=load<=100 and 0<temp<=150):raise ValueError('Invalid NVIDIA readings')
    return load,temp

def ticks():
    import psutil,pynvml as nv
    nv.nvmlInit()
    try:
        if nv.nvmlDeviceGetCount()!=1:
            raise RuntimeError('Expected exactly one NVIDIA GPU')
        device=nv.nvmlDeviceGetHandleByIndex(0)
        print('NVIDIA NVML:',nv.nvmlDeviceGetName(device),flush=True)
        psutil.cpu_percent()
        while True:
            for _ in range(4):yield None
            gpu,temp=read_gpu(nv,device)
            yield round(psutil.cpu_percent()),round(psutil.virtual_memory().percent),gpu,temp
    finally:
        nv.nvmlShutdown()

def sample():
    source=ticks()
    try:
        while True:
            time.sleep(.2)
            v=next(source)
            if v is not None:yield v
    finally:source.close()
