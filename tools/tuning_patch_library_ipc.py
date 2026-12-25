"""One-shot structured IPC CLI; user starts the game-side IPC explicitly."""
from __future__ import print_function
import argparse, json, os, sys, time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,'tuning_patch_library'))
sys.path.insert(0,os.path.join(ROOT,'tuning_patch_library','src'))
from host.ipc_server import IpcServer
from tuning_patch_library.patches import loads
from tuning_patch_library.store import PatchStore

def main(argv=None):
 p=argparse.ArgumentParser(prog='tuning-patch-library-ipc')
 p.add_argument('operation',choices=('search_tuning','inspect_tuning','install','uninstall','list'))
 p.add_argument('--query',default=''); p.add_argument('--tuning-type',default='BUFF'); p.add_argument('--limit',type=int,default=25)
 p.add_argument('--manager',default='buff'); p.add_argument('--tuning-id'); p.add_argument('--field')
 p.add_argument('--patch-file'); p.add_argument('--store',help='optional workspace store to journal the outcome'); p.add_argument('--wait',type=float,default=90.0); p.add_argument('--port',type=int,default=47632)
 p.add_argument('--game-version',help='observed game version supplied for install/uninstall compatibility checks')
 a=p.parse_args(argv)
 payload={}
 if a.operation=='search_tuning': payload={'query':a.query,'tuning_type':a.tuning_type,'limit':a.limit}
 elif a.operation=='inspect_tuning':
  if not a.tuning_id or not a.field: p.error('inspect_tuning requires --tuning-id and --field')
  payload={'manager':a.manager,'tuning_type':a.tuning_type,'tuning_id':a.tuning_id,'field':a.field}
 elif a.operation in ('install','uninstall'):
  if not a.patch_file: p.error(a.operation+' requires --patch-file')
  if not a.game_version: p.error(a.operation+' requires --game-version (observed game version)')
  with open(a.patch_file,'rb') as f: payload={'document':loads(f.read(65537).decode('utf-8'))}
  payload['game_version']=a.game_version
 server=IpcServer(port=a.port).start()
 print(json.dumps({'status':'waiting_for_game','token':server.token,'port':server.port},sort_keys=True),flush=True)
 deadline=time.time()+max(1,min(a.wait,600))
 try:
  while time.time()<deadline and not server.connected.is_set():
   if server.error: raise RuntimeError('IPC server failed: '+server.error)
   time.sleep(.1)
  if not server.connected.is_set(): raise TimeoutError('game IPC did not connect before deadline')
  result=server.send_api(a.operation,payload)
  if a.store and a.operation in ('install','uninstall'):
   store=PatchStore(a.store)
   status=result.get('value',{}).get('status','unknown') if isinstance(result.get('value'),dict) else 'failed'
   for patch in payload['document']['patches']:
    store.record(a.operation,patch['id'],status,result)
  print(json.dumps(result,sort_keys=True,separators=(',',':')))
  value=result.get('value')
  if a.operation in ('install','uninstall'):
   expected='installed' if a.operation=='install' else 'uninstalled'
   return 0 if result.get('ok') and isinstance(value,dict) and value.get('status')==expected else 2
  return 0 if result.get('ok') else 2
 except Exception as exc:
  print(json.dumps({'status':'error','error':str(exc)[:500]},sort_keys=True),file=sys.stderr); return 2
 finally: server.stop()
if __name__=='__main__': sys.exit(main())
