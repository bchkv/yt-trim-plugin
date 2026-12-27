from pathlib import Path
import tempfile,runpy,json,struct,subprocess
root=Path(__file__).resolve().parents[1]
setup=runpy.run_path(str(root/'package/setup.py'))
ids=json.loads((root/'ids.json').read_text())
with tempfile.TemporaryDirectory() as home:
 home=Path(home)
 setup['configure'](home)
 setup['configure'](home)
 paths=list(home.rglob('local.yt_trim.export.json'))
 assert len(paths)==2
 for p in paths:
  item=json.loads(p.read_text())
  args=[item['path']]
  if 'allowed_origins' in item:args+=item['allowed_origins']
  else:args+=[str(p)]+item['allowed_extensions']
  for packet,ok in [({'action':'check'},True),({'action':'export','video':'fake','start':10,'end':9999},False),({'action':'copy','name':'../../escape.mp4'},False)]:
   buf=json.dumps(packet).encode()
   proc=subprocess.run(args,input=struct.pack('<I',len(buf))+buf,capture_output=True,timeout=5,check=True)
   result=json.loads(proc.stdout[4:])
   assert result['ok']==ok,result
 setup['configure'](home,True)
 assert not any(p.is_file() for p in home.rglob('*'))
 print('PASS temporary setup, repeat setup, registered helper checks, invalid requests and removal')
