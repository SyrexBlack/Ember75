"""Reproducibly build and reverse a raw V1.10 application image. No device I/O."""
import hashlib, json, struct, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT.parent/'S75-V110-BASE.bin'
RC=ROOT/'S75-V110-PANEL-RC3.bin'
MANIFEST=ROOT/'layout.json'
BASE_HASH='bcc5f633d21f6219b9eebfec2c00b76a4f6bc3246babbe2e157478b26398d598'
SITES=(0x36e,0x44c,0x7c8,0x7cc)
ORIGINAL=(0x45fe,0x4646,0x104e0,0xedfa)
SLOT=0x1a000
BSS_SIZE=0x19bec
def check(ok,why):
    if not ok: raise ValueError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def word_sum(b):return hex(sum(v for v, in struct.iter_unpack('<H',b))&65535)
def bl(src,dest):
    d=(dest&~1)-src-4
    check(dest&1 and 0<=d<0x400000 and d%2==0,'invalid Thumb branch')
    return struct.pack('<HH',0xf000|(d>>12),0xf800|((d>>1)&2047))
def stock():
    b=BASE.read_bytes()
    check(len(b)==0x40000 and digest(b)==BASE_HASH,'wrong source revision')
    check(struct.unpack_from('<2I',b)==(0x20002e68,0x13aed),'reset vector')
    check(struct.unpack_from('<8I',b,0x19bd4)==(0x19bf4,0x20000000,0x2c0,0x13e14,0x19c74,0x200002c0,0x2ba8,0x104),'scatter table')
    check(set(b[0x19c74:-4])=={255} and b[-4:]==bytes.fromhex('5555aaaa'),'image tail')
    check(b[0x13f08:0x13f0e]==bytes.fromhex('450c0a801001'),'USB IDs')
    for pos,dst in zip(SITES,ORIGINAL):
        check(b[pos:pos+4]==bl(pos,dst|1),'unexpected original instruction @%x'%pos)
    return b
EARLY=0x1ac00
START=0x77a
def panel_check(code):
    a=b=0
    for byte in code.ljust(3072,bytes([255])):
        a+=byte
        b+=a
    return struct.pack('<HH',a&65535,b&65535)
def build(b,code,early):
    check(16<len(code)<=4096 and len(code)%4==0,'module size')
    check(2048<len(code)<=3072 and int.from_bytes(code[16:20],'little')==sum(code[2048:]),'renderer integrity')
    entries=struct.unpack_from('<4I',code)
    check(len(set(entries))==4,'duplicate entry')
    out=bytearray(b)
    out[SLOT:SLOT+len(code)]=code
    struct.pack_into('<I',out,BSS_SIZE,0x2bc8)
    check(16<len(early)<=1024 and early[-4:]==panel_check(code),'early check')
    check(b[START:START+4]==bl(START,0x7f79),'unexpected startup call')
    out[START:START+4]=bl(START,EARLY|1)
    out[EARLY:EARLY+len(early)]=early
    calls=[]
    for p,d,t in zip(SITES,ORIGINAL,entries):
        check(SLOT+16<=t<SLOT+len(code),'entry out of range')
        out[p:p+4]=bl(p,t)
        calls.append(dict(site=hex(p),original=hex(d),replacement=hex(t&~1),
                          before=b[p:p+4].hex(),after=out[p:p+4].hex()))
    out=bytes(out)
    info=dict(application='AULA-S75Pro 0c45:800a bcdDevice 0110, lab RC3',length=len(out),
        stock_sha256=digest(b),rc_sha256=digest(out),module_sha256=digest(code),
        stock_sum_u16le_mod_65536=word_sum(b),rc_sum_u16le_mod_65536=word_sum(out),
        early_offset=hex(EARLY),startup_site=hex(START),early_size=len(early),early_sha256=digest(early),calls=calls,clear_size_offset=hex(BSS_SIZE),clear_before='0x2ba8',clear_after='0x2bc8',
        ram_start='0x20002e68',ram_reserved=32,module_offset=hex(SLOT),module_size=len(code),
        changed_bytes=sum(x!=y for x,y in zip(b,out)))
    return out,info
def reverse(raw,n):
    check(16<n<=4096 and len(raw)==0x40000,'shape')
    check(len(raw)==262144,'bad file size')
    b=bytearray(raw)
    b[START:START+4]=bl(START,0x7f79)
    b[EARLY:EARLY+1024]=bytes([255])*1024
    for p,t in zip(SITES,ORIGINAL):b[p:p+4]=bl(p,t|1)
    struct.pack_into('<I',b,BSS_SIZE,0x2ba8)
    b[SLOT:SLOT+n]=b'\xff'*n
    check(digest(b)==BASE_HASH,'unexpected edits outside the module and call sites')
    return bytes(b)
def verified():
    b=stock()
    data=RC.read_bytes()
    meta=json.loads(MANIFEST.read_text('utf-8'))
    n=meta['module_size']
    raw,info=build(b,data[SLOT:SLOT+n],data[EARLY:EARLY+meta['early_size']])
    check(raw==data and info==meta,'RC differs from layout')
    check(reverse(data,n)==b,'offline reversal failed')
    return data
def write_image(code,early):
    b=stock()
    check(code[16:20]==struct.pack('<I',0x52433221),'guard position')
    code=code[:16]+struct.pack('<I',sum(code[2048:]))+code[20:]
    check(early[-4:]==struct.pack('<I',0x33524321),'early tag')
    out,info=build(b,code,early[:-4]+panel_check(code))
    check(reverse(out,len(code))==b,'offline reversal failed')
    RC.write_bytes(out)
    MANIFEST.write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('Module',len(code),'bytes, changed',info['changed_bytes'],'bytes')
def check_archive(path):
    import io,zipfile
    data=path.read_bytes()
    check(digest(data)=='782297d0e7f8877755470995ded448f5291be714fb393ca376c8605cfbfacd8c','unexpected ZIP')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        exe=archive.read(archive.namelist()[0])
    check(digest(exe)=='9ab6371fd6664f318d224a9d72701e5a557c672ef64e9ad34768ec876cfdd577','unexpected EXE')
    check(exe[0x1baa4c:0x1faa4c]==stock(),'RCDATA 4000 mismatch')
    print('PASS: archive, EXE and embedded image. Nothing extracted or executed.')
if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)==3 and args[0]=='build':write_image(Path(args[1]).read_bytes(),Path(args[2]).read_bytes())
    elif args==['check']:pass
    elif len(args)==2 and args[0]=='source':check_archive(Path(args[1]))
    else:sys.exit('image.py check  |  image.py build linked-module.raw early.raw  |  image.py source archive.zip')
    data=verified()
    print('PASS: V1.10 stock SHA-256, layout, offline reversal, RC3 SHA-256',digest(data))
