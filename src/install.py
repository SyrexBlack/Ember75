# SPDX-License-Identifier: GPL-3.0-only
# Protocol reference fpb/SonixFlasherC d94d3e9aa091a89f22758e31e5fb7b530166efb0
import hid,sys,struct,time,zipfile,json
from pathlib import Path
from image import verified
from host import exact_device
ROOT=Path(__file__).resolve().parents[1]
REFERENCE={'8F80-0405.bin': 'e7040e7c4eefd392b6c4e8c6aead875080717e181401596131ba96b47323e1e0', '9400-0410.bin': '1a0295f4bf5986c5f74eca9153a6a4cb10b073a01a76ba4a457fd862c78966a4', '9800-0412.bin': '03640cb13e8a8d9d29435ac8c45c3307bfc4c5f007198f58752e0883b354bdf9', 'A000-0414.bin': 'e80232b4d18d0bb7e794be263ba937626f383f9917d4b8a737ba893a8f752293', '9000-0416.bin': 'afacfb0b26a15d02767d72aeef0d4939ef156099384d82648dd89f25d437f69e', '9C00-0422.bin': '1a0295f4bf5986c5f74eca9153a6a4cb10b073a01a76ba4a457fd862c78966a4', 'AC00-0426.bin': '1a0295f4bf5986c5f74eca9153a6a4cb10b073a01a76ba4a457fd862c78966a4'}
def loaders():
 return [x for x in hid.enumerate(0xc45,0) if x['product_id'] in (0x7140,0x7141)]
def normal():
 return [x for x in hid.enumerate(0xc45,0x800a) if (x['interface_number'],x['usage_page'],x['usage'],x['release_number'],x['product_string'])==(3,0xff13,1,0x110,'AULA-S75Pro')]
def check_files():
 for name in ('before','after'):
  with zipfile.ZipFile(ROOT/(name+'.zip')) as z:
   m=json.loads(z.read('manifest.json'))
   require(set(m)==set(REFERENCE) and z.testzip() is None)
   for key,h in REFERENCE.items():
    actual=hashlib.sha256(z.read(key)).hexdigest()
    require(actual==m[key]['sha256'])
    if name=='after' or key.startswith('8F80'):require(actual==h)

import hashlib,ctypes
def require(v):
 if not v:raise RuntimeError('check failed')
def device():
 x,=[x for x in hid.enumerate(0xc45,0x800a) if (x['interface_number'],x['usage_page'],x['usage'],x['release_number'])==(3,0xff13,1,0x110)]
 d=hid.device();d.open_path(x['path'])
 return d
def send(d,p):
 require(len(p)==64 and d.send_feature_report(b'\0'+p)==65)
def ack(d,c):
 for _ in range(12):
  time.sleep(.2)
  a=bytes(d.get_feature_report(0,65))[1:]
  print(a[:16].hex(),a[-4:].hex())
  if len(a)==64 and a[:4]==bytes([c,170,85,0]):
   require(a[4:8]==b'\xfa'*4)
   return a
 raise IOError('no ACK')
def cmd(d,c,data=b''):
 send(d,(bytes([c,170,85,0])+data).ljust(64,b'\0'))
 if c not in (2,7):return ack(d,c)
def rom(d):
 try:send(d,bytes.fromhex('aa42895aff7162cc')+bytes(56))
 finally:d.close()
 time.sleep(1.6)
 return device()
STOCK_CS=bytes.fromhex('20050000ffff5a5a')
OPEN_CS=bytes.fromhex('20050000ffffffff')
D62F=bytes.fromhex('2fd6')
D855=bytes.fromhex('55d8')
NVIDIA=bytes.fromhex('b798')
def before(info,stage):
 require(info[8:16]==(STOCK_CS if stage==3 else OPEN_CS))
def verify(d,target,after=False):
 a=cmd(d,6);b=cmd(d,1)
 require(a[8:10]==target and b[8:10]==b'\x20\x05' and b[12:14]==bytes.fromhex("ffff") and (not after or b[14:16]==bytes.fromhex("ffff")))
def rescue(stage,target):
 for i in range(100):
  time.sleep(.09)
  try:d=device()
  except (ValueError,OSError):continue
  try:a=bytes(d.get_feature_report(0,65))[1:]
  except OSError:d.close();continue
  if a==(b'S75RC3USB' if stage==3 else (b'S75RC7USB' if stage in (7,8) else b'S75RC4USB'))+bytes(55):
   print('BEACON',i)
   d=rom(d)
   try:verify(d,target,True);cmd(d,7);print('RESCUE PASS')
   finally:d.close()
   return
  d.close()
 raise RuntimeError('No confirmed rescue. Do not retry flashing.')
def main():
 f4=verified()
 f3=(ROOT/'rc3/S75-V110-PANEL-RC3.bin').read_bytes()
 for raw,pin,total in [(f3,'74b0c9488bffee76a83762a8613f3ea27ed0ee7d63ccffbf6e9a9526bde18dcf',0xd855),(f4,'d783ea3fb6d3a38ffd7aec4f7ae719d991d638f0005265c9df0a6bf2f361d61a',0x98b7)]:
  require(hashlib.sha256(raw).hexdigest()==pin and sum(struct.unpack('<131072H',raw))%65536==total)
 upgrades={
  'amd':('rc7','984975cc21e5a21c1d40e9cb6ea9b7bf5262442b6e1337788442cd5d76552f82',0xd13a,(0xea91,0x07bd,0x4f08)),
  'nvidia':('rc7-nvidia','098cd146983c61ee0ee4c6e8bf3e8d23e8b10a8042daaadb6250948b1728c6e8',0xaf74,(0x98b7,)),
  'amd8':('rc8','5be5d7f4b967b0e690c8b7404b21a343f8d24cd3a223fa9f746e5c50c0479f52',0x7408,(0xd13a,)),
  'nvidia8':('rc8-nvidia','01c69b3015deaaa24795ad7bf26d754ebfed06416bc331e393a35b3a49f53b06',0x5242,(0xaf74,))}
 for folder,pin,total,_ in upgrades.values():
  raw=(ROOT/folder/f'S75-V110-PANEL-{folder[:3].upper()}.bin').read_bytes()
  require(hashlib.sha256(raw).hexdigest()==pin and sum(struct.unpack('<131072H',raw))%65536==total)
 if sys.argv[1:]==['offline']:
  print('RC3, RC4 and both RC7 and RC8 targets pinned. 4096 blocks each.');return
 require(len(sys.argv)>=2)
 upgrade=sys.argv[1] in ('probe-upgrade','upgrade')
 if upgrade:
  require(len(sys.argv)==4 and sys.argv[2] in upgrades)
  folder,pin,total,sources=upgrades[sys.argv[2]]
  source=int(sys.argv[3],16)
  require(source in sources)
 else:require(len(sys.argv)==2 and sys.argv[1] in ('probe','rc3','probe-rc3','rc4'))
 mode=sys.argv[1]
 stage=3 if mode in ('probe','rc3') else 4
 f,target,current=(f3,D855,D62F) if stage==3 else (f4,NVIDIA,D855)
 blocks=[f[i:i+64] for i in range(0,len(f),64)]
 if upgrade:
  stage=int(folder[2])
  f=(ROOT/folder/f'S75-V110-PANEL-{folder[:3].upper()}.bin').read_bytes()
  require(hashlib.sha256(f).hexdigest()==pin)
  target=struct.pack('<H',total)
  current=struct.pack('<H',source)
  blocks=[f[i:i+64] for i in range(0,len(f),64)]
  print('Expected %04X -> RC%d %04X'%(source,stage,total))
  if sys.argv[2] in ('amd','amd8'):
   import importlib.util
   spec=importlib.util.spec_from_file_location('amd_metrics',ROOT/folder/'src/metrics.py')
   mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
   sample=mod.sample
  else:from metrics import sample
 else:from metrics import sample
 stream=sample()
 try:print("CPU RAM GPU TEMP",next(stream))
 finally:stream.close()
 check_files()
 require(len(blocks)==4096 and len(normal())==1 and not loaders())
 require(hid.__version__=='0.16.0')
 with exact_device() as io:
  if stage in (4,7,8):
   packet=bytes([4,125,3,0,80,67,2,37])+bytes(56)
   io.set_report(packet);time.sleep(.07)
   require(io.get_report()==packet[:3]+bytes([1])+packet[4:12]+(b'PC03' if stage==4 else b'PC04')+bytes(48))
  io.set_report(bytes([4,5])+bytes(6)+bytes([1])+bytes(55))
  time.sleep(.075)
  a=io.get_report()
  if a[:4]==bytes([4,5,0,1]):
   time.sleep(.06);a=io.get_report()
  time.sleep(.06);io.get_report()
  io.set_report(bytes([4,2])+bytes(62));time.sleep(.06)
  require(io.get_report()[:4]==bytes([4,2,0,1]) and a==f[0x8f80:0x8fc0])
 if mode in ('rc3','rc4','upgrade'):
  token='ERASE-S75-CS0-RC3' if stage==3 else 'ERASE-S75-RC3-TO-RC4'
  if upgrade:token='ERASE-%04X-TO-RC%d-%04X'%(source,stage,total)
  print('Erase user flash. Preserve FFFF.', 'CS1 -> CS0' if stage==3 else 'Keep CS0')
  require(input('Type '+token+': ')==token)
 d=rom(device())
 try:
  info=cmd(d,1)
  require(info[8:10]==bytes.fromhex('2005'))
  try:
   before(info,stage)
   for _ in range(2):require(cmd(d,6)[8:10]==current)
  except Exception:
   cmd(d,7);raise
  if mode.startswith('probe'):
   cmd(d,7);print('Preflight passed, return requested');return
  opt=info[12:14]
  time.sleep(1);cmd(d,2,opt);time.sleep(1)

  if stage==3:
   cmd(d,3,opt+bytes.fromhex('ffff'));time.sleep(1)
  require(cmd(d,4,struct.pack('<II',0,256))[8:10]==bytes(2))
  time.sleep(1);cmd(d,5,struct.pack('<II',0,len(blocks)))
  for i,p in enumerate(blocks):
   send(d,p)
   if (i+1)%512==0:print(i+1)
  a=ack(d,5)
  require(a[-4:]==f[-4:] and a[8:10]==target)
  time.sleep(2);verify(d,target);cmd(d,7)
 finally:d.close()
 rescue(stage,target)
if __name__=='__main__':
 k=ctypes.windll.kernel32
 require(k.SetThreadExecutionState(0x80000001))
 try:main()
 finally:k.SetThreadExecutionState(0x80000000)
