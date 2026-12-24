"""Download pinned V1.10. The updater is never executed or written to disk."""
import hashlib,io,os,subprocess,tempfile,zipfile
from pathlib import Path

URL='https://mykeeb.com/wp-content/uploads/2026/10/aula-s75pro-s1-2808-3mode-display-firmware-v1.10.zip'
ZIP_SHA='782297d0e7f8877755470995ded448f5291be714fb393ca376c8605cfbfacd8c'
EXE_SHA='9ab6371fd6664f318d224a9d72701e5a557c672ef64e9ad34768ec876cfdd577'
BASE_SHA='bcc5f633d21f6219b9eebfec2c00b76a4f6bc3246babbe2e157478b26398d598'
SIZE=1136703

def checked(data,size,expected,label):
    if len(data)!=size or hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError(f'{label} size or SHA-256 mismatch. Stop. Do not change the pins.')
    return data

def extract(data):
    checked(data,SIZE,ZIP_SHA,'ZIP')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entry,=archive.infolist()
        if entry.file_size!=2276864:raise ValueError('Unexpected updater size')
        exe=checked(archive.read(entry),2276864,EXE_SHA,'EXE')
    # Only for the exact updater above: RCDATA 4000, file offset, not RVA.
    return checked(exe[0x1baa4c:0x1faa4c],262144,BASE_SHA,'BASE')

def download():
    curl=Path(os.environ['SystemRoot'])/'System32'/'curl.exe'
    print('Fetching pinned V1.10 ZIP from',URL,flush=True)
    return subprocess.check_output([str(curl),'-q','--fail','--silent','--show-error',
        '--proto','=https','--connect-timeout','12','--max-time','60','--retry','1',
        '--max-filesize',str(SIZE),URL],timeout=135)

def ensure(path,offline=False):
    if path.exists():
        checked(path.read_bytes(),262144,BASE_SHA,'Existing BASE')
        print('Local BASE verified. No download.')
        return
    if offline:raise FileNotFoundError('Offline mode needs '+path.name)
    if os.name!='nt':raise OSError('Automatic extraction requires Windows')
    base=extract(download())
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged=Path(tmp)/'verified.bin'
        staged.write_bytes(base)
        checked(staged.read_bytes(),262144,BASE_SHA,'Staged BASE')
        staged.rename(path)
    print('ZIP, EXE and BASE verified. Saved',path.name,BASE_SHA)
