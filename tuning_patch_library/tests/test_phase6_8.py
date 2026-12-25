import json, os, shutil, sys, tempfile, unittest, time, threading
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,ROOT)
sys.path.insert(0,os.path.join(ROOT,'src'))
from tuning_patch_library.store import PatchStore
from tuning_patch_library.patches import loads
from tuning_patch_library import ipc_game
from tuning_patch_library.ipc_game import _safe_value, _execute
from host.ipc_server import IpcServer
FIX=os.path.join(ROOT,'fixtures','patch_minimal.json')
class StoreAndApiTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.mkdtemp(prefix='tpl-fixture-'); self.store=PatchStore(self.tmp)
  with open(FIX,'rb') as f: self.doc=loads(f.read().decode('utf8'))
 def tearDown(self): shutil.rmtree(self.tmp)
 def test_store_round_trip_and_journal(self):
  self.store.register(self.doc); self.assertEqual(self.doc,self.store.get(self.doc['patches'][0]['id']))
  self.assertEqual('stored_definition',self.store.list()[0]['status']); self.store.remove(self.doc['patches'][0]['id'])
  self.assertEqual(2,len(self.store.journal()))
 def test_store_handles_valid_colon_patch_id_on_windows(self):
  doc=json.loads(json.dumps(self.doc)); doc['patches'][0]['id']='fixture:windows-id'
  self.store.register(doc); self.assertEqual(doc,self.store.get('fixture:windows-id'))

 def test_corrupt_store_reported_without_overwrite(self):
  self.store.register(self.doc); path=self.store._path(self.doc['patches'][0]['id'])
  with open(path,'wb') as f:f.write(b'{broken')
  self.assertEqual('corrupt',self.store.list()[0]['status'])
  with self.assertRaises(ValueError): self.store.get(self.doc['patches'][0]['id'])
 def test_safe_value_bounded_plain_dict_and_ipc_result(self):
  value={'kind':'ok','items':[1,True,None,'s']}
  safe=_safe_value(value); self.assertEqual('ok',safe['kind']); self.assertEqual('list',safe['items']['type']); self.assertEqual([1,True,None,'s'],safe['items']['items'])
  result=_execute({'v':1,'id':'dict-fixture-1','action':'exec','code':"_result={'kind':'ok','items':[1,True,None,'s']}"})
  self.assertTrue(result['ok']); self.assertEqual(safe,result['value'])
 def test_host_structured_request_preserves_protocol_envelope_and_reserved_guard(self):
  server=IpcServer.__new__(IpcServer)
  server._send_request=lambda request, timeout: request
  out=server.send_api('list',{'sample':1})
  self.assertEqual({'action':'api','payload':{'sample':1,'op':'list'}},out)
  with self.assertRaises(ValueError): server.send_api('list',{'action':'exec'})

 def test_public_send_api_end_to_end_with_game_main_thread_dispatch(self):
  server=IpcServer(port=0).start(); old_port=ipc_game.PORT; ipc_game.PORT=server.port
  original_dispatch=ipc_game._dispatch_api; observed=[]; alarms=type('A',(),{})()
  class Alarm:
   def __init__(self, callback): self.callback=callback
   def fire(self): self.callback()
   def cancel(self): pass
  class Clock:
   @staticmethod
   def interval_in_real_seconds(value): return value
  alarms.add_alarm_real_time=lambda owner, timespan, callback, **kwargs: setattr(alarms,'alarm',Alarm(callback)) or alarms.alarm
  try:
   ipc_game.start(server.token,alarms,Clock)
   deadline=time.time()+2
   while time.time()<deadline and not server.connected.is_set(): time.sleep(.01)
   self.assertTrue(server.connected.is_set())
   def dispatch(payload):
    observed.append(dict(payload))
    status=payload.get('fixture_status','known')
    return {'status':status,'patch_ids':['synthetic-only']}
   ipc_game._dispatch_api=dispatch
   holder={}
   def send(): holder['result']=server.send_api('install',{'document':{'fixture':'only'},'game_version':'fixture-version','fixture_status':'failed'},timeout=4)
   thread=threading.Thread(target=send); thread.start()
   deadline=time.time()+2
   while time.time()<deadline and not ipc_game._CLIENT.incoming: time.sleep(.01)
   alarms.alarm.fire(); thread.join(4)
   self.assertFalse(thread.is_alive())
   self.assertEqual({'op':'install','document':{'fixture':'only'},'game_version':'fixture-version','fixture_status':'failed'},observed[0])
   self.assertEqual('failed',holder['result']['value']['status'])
   self.assertTrue(holder['result']['ok'])  # transport succeeded; API result still says failed
   def dispatch_partial(payload): return {'status':'partial_restore','patch_id':'fixture-only'}
   ipc_game._dispatch_api=dispatch_partial
   holder.clear()
   thread=threading.Thread(target=lambda: holder.setdefault('result',server.send_api('uninstall',{'document':{},'game_version':'fixture-version'},timeout=4)))
   thread.start(); deadline=time.time()+2
   while time.time()<deadline and not ipc_game._CLIENT.incoming: time.sleep(.01)
   alarms.alarm.fire(); thread.join(4)
   self.assertFalse(thread.is_alive())
   self.assertEqual('partial_restore',holder['result']['value']['status'])
  finally:
   ipc_game._dispatch_api=original_dispatch; ipc_game.PORT=old_port
   ipc_game.stop('test'); server.stop()

 def test_api_validation_rejects_unsupported_operation(self):
  result=_execute({'v':1,'id':'api-fixture-1','action':'api','payload':{'op':'unknown'}})
  self.assertFalse(result['ok']); self.assertEqual('ValueError',result['error']['type'])
if __name__=='__main__': unittest.main()
