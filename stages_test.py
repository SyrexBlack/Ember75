"""Only virtual keyboards and local files. Never open HID."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src'))
from install import before,STOCK_CS,OPEN_CS
from image import verified,stock,check
from model import Model
from metrics import report
for stage,expected in [(3,STOCK_CS),(4,OPEN_CS),(7,OPEN_CS),(8,OPEN_CS)]:
    for info in (STOCK_CS,OPEN_CS,expected[:4]+bytes(4),bytes(8)):
        try:before(bytes(8)+info,stage)
        except RuntimeError:check(info!=expected,'incorrect refusal')
        else:check(info==expected,'invalid starting state')
p=report(2,37)
expected=p[:3]+bytes([1])+p[4:12]+b'PC03'+bytes(48)
for image,label in [(stock(),'stock'),((root/'rc3/S75-V110-PANEL-RC3.bin').read_bytes(),'RC3'),(verified(),'RC4')]:
    reply=Model(image).send(p)
    check((reply==expected)==(label=='RC3'),label+' misidentified')
print('PASS: stage options and PC03 discrimination on three emulated images')
