"""Capture loopback WebGL frames, not the Windows desktop."""
import functools,sys,os,json,time,http.server,threading,re,uuid
def attach(a):
 a.on('pageerror',lambda e:print('browser error',str(e),flush=True))
def wait(a,all=True):
 a.wait_for_function("()=>!$('failure').hidden||(theatre?.running&&theatre.stream.stats.complete)")
 error=a.evaluate("()=>$('errMessage').textContent")
 if error:raise RuntimeError(error)
 a.evaluate("()=>{theatre.pause(false);theatre.reveal(100000)}")
from playwright.sync_api import sync_playwright
from pathlib import Path
base=Path(__file__).parent
jobs=Path(os.environ.get('TAKE_ROOT',base/'trailer'))
jobs.mkdir(exist_ok=True)
class Recorder(http.server.SimpleHTTPRequestHandler):
 protocol_version='HTTP/1.1'
 def log_message(self,*args):pass
 def do_POST(self):
  match=re.fullmatch(r'/'+self.server.token+r'/([a-z0-9][a-z0-9_-]{0,48})\.jpg',self.path)
  if not match or self.headers.get('Origin')!='http://127.0.0.1:'+str(self.server.server_port):
   return self.send_error(401)
  n=int(self.headers.get('Content-Length','0'))
  if not 100<n<12000000:return self.send_error(400)
  data=self.rfile.read(n)
  if not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'):return self.send_error(400)
  (self.server.dest/(match[1]+'.jpg')).write_bytes(data)
  self.send_response(204);self.end_headers()

def serve(path):
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Recorder,directory=str(Path(os.environ.get('RUHUA_SITE',base/'distribution'/'ruhua')))))
 server.token=uuid.uuid4().hex
 server.dest=path
 threading.Thread(target=server.serve_forever,daemon=True).start()
 return 'http://127.0.0.1:%d/'%server.server_port,server

def list_work(args,folder):
 w=int(os.getenv('CAPTURE_WIDTH','832'))
 if args and args[0]=='take':
  start=int(args[1]) if len(args)>1 else 0
  end=int(args[2]) if len(args)>2 else 36*48
  fps=int(os.environ.get('FPS','48'))
  for j in range(start,end):
   t=j/fps
   if 4<t<5.9:continue
   if (t<4 or 19<=t<=19.92 or (26.5<=t<28 and os.environ.get("TAKE")!="reverse") or t>=33) and j%2==1:continue
   yield {'t':t,'width':w,'name':f't{j:05}'}
  if os.environ.get('UPRIGHT')!='1' and start<=26.5*fps and end>=20*fps and os.environ.get("TAKE")!="reverse":
   for j in range(20*24,27*24):
    yield {'t':j/24,'width':768,'small':True,'name':f's{j:04}'}
 else:
  for t in map(float,args or [0,2,4,6.25,7,7.75,8.5,9,9.99,10.5,11,11.5,12,12.5,13,13.5,13.99,14,14.2,14.6,14.8,15,15.5,16,17,18,19,20,20.5,21,22,23,24,25,25.5,26,26.49,26.5,27.9,28,28.5,29,29.95,30,30.6,31.2,31.7,32.4,32.95,33,34,35.5]):
   yield {'t':t,'width':w,'name':'t'+('%0.3f'%t).replace('.','p')}

def execute(folder,work):
 folder.mkdir(parents=True,exist_ok=True)
 entries=list(work)
 for z in entries:
  z['upright']=os.environ.get('UPRIGHT')=='1'
  z['overrun']=os.environ.get('TAKE')=='reverse'
 url,s=serve(folder)
 start=time.perf_counter()
 report=folder/'frames.json'
 result=json.loads(report.read_bytes()) if report.exists() else {}
 try:
  with sync_playwright() as p:
   b=p.chromium.launch(channel='chrome',headless=True)
   a=b.new_page(viewport={'width':1280,'height':720})
   attach(a);a.set_default_timeout(75000);a.goto(url+'?lab')
   wait(a,True)
   a.evaluate((base/'shots.js').read_text('utf-8'))
   a.evaluate('window.location.hash=""')
   print('prepared %.2f'%(time.perf_counter()-start),'s',len(entries),'images',flush=True)
   for begin in range(0,len(entries),48):
    group=entries[begin:begin+48]
    sub=a.evaluate('''async ({frames,token})=>{
     const out={};
     for(const config of frames){
        const {info,jpg}=await direct.render(config);
        let res;
        for(let tr=0;tr<4;tr++){
          try{res=await fetch('/'+token+'/'+config.name+'.jpg',{method:'POST',body:await jpg.arrayBuffer(),signal:AbortSignal.timeout(4200)});break}
          catch(e){if(tr===3)throw e;await new Promise(r=>setTimeout(r,180*(tr+1)));}
        }
        if(!res.ok)throw Error(res.status);
        out[config.name]=info;
     }
     return out;
    }''',{'frames':group,'token':s.token})
    result.update(sub)
    report.write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding='utf-8')
    hits=[(k,v['source']) for k,v in sub.items() if v['blocked']]
    print(begin,len(group),'%.2fs'%(time.perf_counter()-start),len(hits),'blocked',hits[:6],flush=True)
   b.close()
 finally:s.shutdown();s.server_close()

if __name__=='__main__':
 dest=jobs/os.environ.get('TAKE','test')
 records=list(list_work(sys.argv[1:],dest))
 for batch in range(0,len(records),480):execute(dest,records[batch:batch+480])
