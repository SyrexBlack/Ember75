"""Read two existing local user-flash dumps. No programmer and no USB access."""
import argparse
from pathlib import Path
from image import stock,digest,verified,check,BASE,RC

def changed_pages(a,b):
    if len(a)!=len(b):raise ValueError('image length mismatch')
    return [i for i in range(0,len(a),1024) if a[i:i+1024]!=b[i:i+1024]]

def compare(a,b,base):
    check(len(a)==len(b)==0x40000,'Expected two full 262144-byte application reads from address 0')
    check(a==b,'Reads disagree. Keep both and stop.')
    check(a==base,'Reads agree but differ from the V1.10 source in %d 1-KiB blocks. Stop.'%len(changed_pages(a,base)))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('read1',type=Path)
    parser.add_argument('read2',type=Path)
    args=parser.parse_args()
    f,g=args.read1,args.read2
    if f.samefile(g) or any(t.samefile(j) for t in (f,g) for j in (BASE,RC)):
        parser.error('Supply two independent programmer reads, not the bundled images or one repeated file')
    a=f.read_bytes()
    b=g.read_bytes()
    base=stock()
    rc=verified()
    compare(a,b,base)
    print('Byte comparison passed. SHA256',digest(a))
    print('RC1 differs in 1-KiB blocks starting at',*[hex(x) for x in changed_pages(a,rc)])
    print('Files alone cannot prove independent reads, boot options, wiring or recoverability.')
if __name__=='__main__':main()
