"""Build Phase 8 runtime + structured IPC as a separate CPython 3.7 artifact."""
from __future__ import print_function
import hashlib, importlib.util, json, marshal, os, struct, sys, time, zipfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_ROOT=os.path.join(ROOT,'tuning_patch_library','src')
OUTPUT=os.path.join(ROOT,'dist','TuningPatchLibrary-phase8-r4.ts4script')
MANIFEST=OUTPUT+'.manifest.json'
def main():
 if sys.version_info[:2] != (3,7): print('Build requires CPython 3.7.x; got '+sys.version,file=sys.stderr); return 2
 if os.path.exists(OUTPUT) or os.path.exists(MANIFEST): print('Refusing to overwrite existing Phase 8 deliverable.',file=sys.stderr); return 2
 files=[]
 for current,dirs,names in os.walk(SOURCE_ROOT):
  dirs[:]=sorted(d for d in dirs if d!='__pycache__')
  for name in sorted(names):
   if name.endswith('.py'):
    path=os.path.join(current,name); rel=os.path.relpath(path,SOURCE_ROOT).replace(os.sep,'/')
    files.append((path,rel[:-3]+'.pyc'))
 os.makedirs(os.path.dirname(OUTPUT),exist_ok=True); now=int(time.time())
 with zipfile.ZipFile(OUTPUT,'x',zipfile.ZIP_DEFLATED) as archive:
  for path,member in files:
   with open(path,'rb') as f: raw=f.read()
   code=compile(raw,path,'exec')
   pyc=importlib.util.MAGIC_NUMBER+struct.pack('<I',0)+struct.pack('<I',now)+struct.pack('<I',len(raw))+marshal.dumps(code)
   archive.writestr(member,pyc)
 digest=hashlib.sha256(open(OUTPUT,'rb').read()).hexdigest()
 with open(MANIFEST,'w') as f: json.dump({'archive':os.path.basename(OUTPUT),'sha256':digest,'python':sys.version.split()[0],'pyc_magic':importlib.util.MAGIC_NUMBER.hex(),'members':[m for _,m in files],'purpose':'explicit patch API and structured authenticated loopback IPC; no auto-apply'},f,indent=2,sort_keys=True); f.write('\n')
 print('created '+OUTPUT); print('sha256 '+digest); print('pyc_magic '+importlib.util.MAGIC_NUMBER.hex()); print('members '+str(len(files))); return 0
if __name__=='__main__': sys.exit(main())
