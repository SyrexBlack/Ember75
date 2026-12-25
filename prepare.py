"""Reproduce the firmware images locally from pinned V1.10. No device I/O."""
import hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RC3='74b0c9488bffee76a83762a8613f3ea27ed0ee7d63ccffbf6e9a9526bde18dcf'
RC4='d783ea3fb6d3a38ffd7aec4f7ae719d991d638f0005265c9df0a6bf2f361d61a'
def main():
    import argparse
    from stock_v110 import ensure
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true',help='Require a local BASE, never download')
    args=parser.parse_args()
    ensure(ROOT/'S75-V110-BASE.bin',args.offline)
    pending=[]
    for label,folder,pin in [('RC3',ROOT/'rc3',RC3),('RC4',ROOT,RC4),
        ('RC5',ROOT/'rc5','b9a3c4130a313f3080ba9f9cd21d5aad02de377d60c453cb8e2343ca0c0cd8fb'),
        ('RC6',ROOT/'rc6','5b3f241ab5ad8d5ed2f3a8b5692f9f2a091c0e655aaa01314518678be41cb263'),
        ('RC7',ROOT/'rc7','984975cc21e5a21c1d40e9cb6ea9b7bf5262442b6e1337788442cd5d76552f82'),
        ('RC7-NVIDIA',ROOT/'rc7-nvidia','098cd146983c61ee0ee4c6e8bf3e8d23e8b10a8042daaadb6250948b1728c6e8'),
        ('RC8',ROOT/'rc8','5be5d7f4b967b0e690c8b7404b21a343f8d24cd3a223fa9f746e5c50c0479f52'),
        ('RC8-NVIDIA',ROOT/'rc8-nvidia','01c69b3015deaaa24795ad7bf26d754ebfed06416bc331e393a35b3a49f53b06')]:
        spec=importlib.util.spec_from_file_location('image_'+label,folder/'src/image.py')
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        def part(name):
            return bytes.fromhex((ROOT/'history'/f'{label}-{name}.hex').read_text('ascii'))
        base=mod.stock()
        raw,meta=mod.build(base,part('panel'),part('early'))
        if hashlib.sha256(raw).hexdigest()!=pin or meta!=json.loads(mod.MANIFEST.read_text('utf8')):
            raise ValueError(label+' mismatch')
        if mod.reverse(raw,meta['module_size'])!=base:raise ValueError('Reversal failed')
        if mod.RC.exists() and mod.RC.read_bytes()!=raw:raise ValueError('Existing image differs: '+label)
        pending.append((mod,raw))
    for mod,raw in pending:
        if not mod.RC.exists():
            with mod.RC.open('xb') as f:f.write(raw)
        print(mod.RC.name,mod.digest(mod.verified()))
if __name__=='__main__':main()
