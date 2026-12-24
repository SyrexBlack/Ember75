import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from install import normal,loaders
from metrics import sample
if len(normal())!=1 or loaders():sys.exit('STOP: need exactly one matching application and no ISP device')
print('AULA-S75Pro 0C45:800A 0110 IF3 FF13:1. Enumeration only.')
s=sample()
try:
 for _ in range(3):print('CPU RAM GPU TEMP',next(s))
except Exception as e:sys.exit("STOP before reset. NVIDIA sensors unavailable: "+str(e))
finally:s.close()

