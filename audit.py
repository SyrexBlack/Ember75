"""Local verification only. No HID, driver, sensor or firmware access."""
from pathlib import Path
import ast,hashlib,json,sys,zipfile,re
root=Path(__file__).resolve().parent
def check(ok,why):
    if not ok:raise ValueError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def audit():
    for line in (root/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,f=line.split('  ',1)
        p=(root/f).resolve()
        check(p.is_relative_to(root) and digest(p.read_bytes())==h,'file mismatch: '+f)
    print('Manifest OK')
def backups():
    source=ast.parse((root/'src/install.py').read_text('utf8'))
    ref=next(ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)=='REFERENCE')
    sizes=[64,576,64,3072,64,576,576]
    snapshots=[]
    for label in ('before','after'):
        with zipfile.ZipFile(root/(label+'.zip')) as z:
            check(len(z.namelist())==8 and set(z.namelist())==set(ref)|{'manifest.json'},'unexpected ZIP layout')
            manifest=json.loads(z.read('manifest.json'))
            check(set(manifest)==set(ref),'wrong manifest keys')
            data={}
            for (key,h),size in zip(ref.items(),sizes):
                check(z.getinfo(key).file_size==size,label+' size '+key)
                b=z.read(key)
                check(digest(b)==manifest[key]['sha256'] and manifest[key]['bytes']==size,label+' integrity '+key)
                if label=='after' or key.startswith('8F80'):check(digest(b)==h,label+' reference mismatch '+key)
                data[key]=b
            snapshots.append(data)
    for k in ref:
        print(k,'changed bytes',sum(x!=y for x,y in zip(snapshots[0][k],snapshots[1][k])))
    print('Two setting archives checked. Not a full firmware backup.')
def history():
    p=root/'history/rc4-amd-to-nvidia.json'
    diffs=json.loads(p.read_text('utf8'))
    b=bytearray((root/'S75-V110-PANEL-RC4.bin').read_bytes())
    for row in diffs:
        i=int(row['offset'],16)
        check(b[i]==row['nvidia'],'unexpected byte')
        b[i]=row['amd']
    check(digest(b)=='5b4dcfce94883f1c421a3614527a73be1697fabaf45ab457224deed93e0b23e8','AMD comparison failed')
    print('AMD to NVIDIA:',len(diffs),'changed bytes verified in memory')
if __name__=='__main__':
    check(sys.argv[1:] in ([],['backups']),'audit.py [backups]')
    audit()
    history()
    if sys.argv[1:]:backups()
