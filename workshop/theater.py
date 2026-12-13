"""Build the local Exposure screening room from renderer exports only.

    python theater.py
    python theater.py --check

Check mode performs the same in-memory build and integrity checks with the
Exposure encodes, turntable and both render sets. It never writes a preview.
"""
from base64 import b64encode, b64decode
from io import BytesIO
from pathlib import Path
import json
import shutil
import subprocess
import sys

import imageio_ffmpeg
from PIL import Image

HERE = Path(__file__).resolve().parent.parent / 'cine'
OUTPUT = HERE.parent / 'outputs'
STILLS = (
    (28068, '升空'), (31018, '机库'), (36768, '云中伴飞'),
    (40268, '九号舱'), (40278, '舱体解离'), (45613, '舱内失重'),
    (48222, '穿越烟幕'), (48852, '环架解体'), (48922, '穿过桁架'),
)
MIME = {'webm': 'video/webm', 'mp4': 'video/mp4'}

def encode(data):
    return b64encode(data).decode('ascii')

def still(path):
    with Image.open(path) as shot:
        if shot.size != (960, 346) or shot.format != 'PNG':
            raise ValueError(f'Unexpected render dimensions or format in {path.name}')
        buf = BytesIO()
        shot.convert('RGB').save(buf, format='JPEG', quality=95, subsampling=0, optimize=True)
        return 'data:image/jpeg;base64,' + encode(buf.getvalue())

def inspect_movie(path):
    # Choose the instant of separation for the paused print so the
    # poster remains visible before a click, even when a codec is unavailable.
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    frame = subprocess.run(
        [exe, '-v', 'error', '-nostdin', '-ss', '7.63', '-i', str(path),
         '-map', '0:v:0', '-frames:v', '1', '-an', '-pix_fmt', 'yuvj420p',
         '-c:v', 'mjpeg', '-q:v', '2', '-f', 'image2pipe', 'pipe:1'],
        check=True, stdout=subprocess.PIPE, timeout=45,
    ).stdout
    with Image.open(BytesIO(frame)) as poster:
        poster.load()
        w, h = poster.size
        if abs(w / h - 16 / 9) > .02 or poster.convert('L').getextrema()[1] < 25:
            raise ValueError('Missing widescreen poster')
    probe = imageio_ffmpeg.read_frames(str(path))
    try:
        meta = next(probe)
        if next(probe, None) is None:
            raise ValueError(f'No frames in {path.name}')
    finally:
        probe.close()
    return ('data:image/jpeg;base64,' + encode(frame), meta)

def timecode(frame):
    return f'{frame//1440:02}:{frame//24%60:02}:{frame%24:02}'

def build(check=False):
    previous = HERE / 'final2'
    current = HERE / 'final3'
    title = 'Exposure'
    movies = {'mp4': OUTPUT / f'{title}-720p.mp4', 'webm': OUTPUT / f'{title}.webm'}
    poster, mp4 = inspect_movie(movies['mp4'])
    _, webm = inspect_movie(movies['webm'])
    if abs(mp4['duration']-webm['duration']) > .3:
        raise ValueError('Preview encodes do not cover the same time interval')
    frames = round(mp4['duration'] * mp4['fps'])
    chapter_sets = {
        653: [(0,'升空'),(69,'机库'),(134,'九号舱'),(225,'定格环绕'),
              (295,'观察舱'),(334,'失重'),(377,'掠过缆索'),(451,'环架解体')],
        440: [(0,'升空'),(48,'九号舱'),(120,'定格环绕'),(174,'观察舱'),
              (210,'掠过缆索'),(284,'环架解体')],
    }
    chapters = [[round(k/mp4['fps'], 4), name] for k,name in chapter_sets.get(frames, [])]
    shots = []
    for frame,name in STILLS:
        pair = [folder/f'{frame}.png' for folder in (previous,current)]
        if not all(p.is_file() for p in pair):
            continue
        shots.append([name,timecode(frame),*(still(p) for p in pair)])
    if not shots:
        raise FileNotFoundError('No matching numbered renderer PNGs in final2 and final3')
    # One file contains the smaller complete video. The second codec stays
    # adjacent on disk. Relative basenames remain valid after moving the folder.
    internal = min(movies, key=lambda k: movies[k].stat().st_size)
    external = 'mp4' if internal == 'webm' else 'webm'
    raw = movies[internal].read_bytes()
    meta = {'embedded':internal, 'other':external, 'filename':movies[external].name,
            'mime':MIME[internal], 'chapters':chapters, 'shots':shots}
    from sweep import fingerprint
    orbit=HERE/'orbit'
    manifest=json.loads((orbit/'manifest.json').read_text())
    assert manifest['scene_sha256']==fingerprint()
    assert manifest['count']==96 and len(manifest['frames'])==3
    turns=[]
    for n in manifest['frames']:
        frameset=[]
        for i in range(manifest['count']):
            data=(orbit/f'{n}-{i}.webp').read_bytes()
            with Image.open(BytesIO(data)) as photo:
                photo.load()
                assert photo.size==(960,540)
            frameset.append('data:image/webp;base64,'+encode(data))
        turns.append([timecode(n),frameset])
    meta['turns']=turns
    script = JS.replace('__META__', json.dumps(meta,ensure_ascii=False,separators=(',',':')))
    page = TEMPLATE.replace('__POSTER__', poster).replace('__PLAYER__', script)
    page = page.replace('__DESC__', f'{mp4["duration"]:.1f} 秒　/　{webm["source_size"][1]}p · {mp4["source_size"][1]}p　/　{mp4["fps"]:g} fps')
    page = page.replace('__VIDEO__', encode(raw))
    embedded = page.split('id="embedded">',1)[1].split('</script>',1)[0]
    if b64decode(embedded,validate=True) != raw or page.count('data:image/jpeg;base64,') != 2*len(shots)+1:
        raise ValueError('Embedded assets failed validation')
    if 'http://' in page or 'https://' in page or 'autoplay' in page:
        raise ValueError('Expected a local, click-to-play page')
    if shutil.which('node'):
        subprocess.run(['node','--check'],input=script.encode('utf-8'),check=True,timeout=30)
    print(f'{len(shots)} render pairs, {frames} frames, embedded {internal}, alternate {movies[external].name}')
    return page

TEMPLATE = '''<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>太空电梯 · 现场摄影机</title>
<style>
:root{color-scheme:dark;--ink:#e9edec;--muted:#a6b5ba;--gold:#f4bc81;--rule:#2a343b}
*{box-sizing:border-box}body{margin:0;color:var(--ink);background:#080c10;font:14px/1.6 system-ui,"Microsoft YaHei",sans-serif}
main{width:min(94vw,1340px,max(750px,141vh));margin:auto;padding:24px 0 54px}
header,.row,.toolbar,.formats,nav{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header,.row,.toolbar{justify-content:space-between}
header{margin:0 0 15px}h1,h2{margin:0;font-weight:570;letter-spacing:.08em;font-size:clamp(19px,2vw,25px)}
h2{font-size:19px}small,.mono{font:12px/1.5 Consolas,monospace;color:var(--muted);letter-spacing:.075em}
small{display:inline-block;padding-left:16px;font-size:11px;color:var(--gold);letter-spacing:.17em}
a{color:inherit;text-underline-offset:5px}button,a{touch-action:manipulation}
button{cursor:pointer;font:inherit;background:none;border:1px solid var(--rule);border-radius:5px;padding:6px 13px;color:#c5d0d4}
button:hover,button:focus-visible,a:focus-visible{color:white;border-color:#8b9eaa}
button[aria-pressed=true]{background:#32261d;border-color:#735335;color:var(--gold)}
#stage{position:relative;aspect-ratio:16/9;background:#020508;isolation:isolate;overflow:hidden}
video{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
#start{position:absolute;inset:0;display:grid;place-items:center;z-index:1;border:none;width:100%;border-radius:0;background:linear-gradient(transparent 55%,#03050650)}
#start span{display:grid;place-items:center;width:clamp(62px,7vw,86px);aspect-ratio:1;border-radius:50%;background:#061018b3;box-shadow:0 0 0 1px #f2f4efb0,0 5px 36px #0006;transition:.2s}
#start span:before{content:"";margin-left:8%;border:12px solid transparent;border-left:20px solid white;border-right:0}
#start:hover span{background:#161b21e0;transform:scale(1.08)}
#start:focus-visible{outline:2px solid var(--gold);outline-offset:-3px}
.toolbar{margin-top:13px;gap:12px}.formats,nav{gap:7px}
#status{font-size:13px;color:var(--muted)}.formats{font-size:13px}.formats a{margin-left:8px;color:var(--muted)}
section{margin-top:32px;padding-top:19px;border-top:1px solid var(--rule)}
nav{margin:15px 0 0}nav button{font-size:13px;padding:5px 10px}
#chapters button{border-color:transparent;background:#10181e}
#chapters button[aria-pressed=true]{color:var(--gold);background:#211d19}
#compare{--split:50%;position:relative;aspect-ratio:960/346;overflow:hidden;background:#030508;margin-top:13px;user-select:none}
#compare img,#compare input{position:absolute;inset:0;width:100%;height:100%;margin:0}
#old{clip-path:inset(0 calc(100% - var(--split)) 0 0)}
#bar{position:absolute;inset:0 auto 0 var(--split);width:2px;background:white;box-shadow:0 0 6px #000a}
#bar:after{content:"◀　▶";display:block;position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);white-space:nowrap;font-size:10px;padding:8px 11px;border-radius:22px;background:#0a1018d9;border:1px solid white}
#compare input{opacity:0;cursor:ew-resize;touch-action:pan-y}
#compare:focus-within{outline:2px solid var(--gold);outline-offset:3px}
.tag{position:absolute;top:5%;background:#080e16bf;padding:4px 9px;border-radius:3px;font-size:12px}
#left{left:2%}#right{right:2%;color:var(--gold)}
p{margin:.45rem 0;color:var(--muted);font-size:13px}
[hidden]{display:none!important}
@media(max-width:680px){main{padding-top:13px}header{gap:3px}small{padding-left:7px;font-size:10px}.mono{font-size:11px}.toolbar{gap:8px}
#compare{margin-top:10px}.tag{font-size:11px;padding:2px 6px}section{margin-top:22px}.formats a{margin:0 0 0 3px}nav{gap:5px}nav button{padding:4px 8px}}
#orbit{position:relative;margin-top:15px;overflow:hidden;background:#050605;aspect-ratio:16/9}
#orbit img{display:block;width:100%;height:100%;user-select:none;touch-action:pan-y;cursor:grab}
#orbit img:active{cursor:grabbing}
#orbitNav{display:flex;align-items:center;gap:16px;padding-top:15px}
#angle{flex:1;min-width:70px;accent-color:var(--gold)}
#degrees{min-width:60px;text-align:right;font-variant-numeric:tabular-nums}
#orbit:fullscreen{width:100vw;height:100vh}
#orbit:fullscreen img{object-fit:contain}
#expand{position:absolute;right:14px;top:14px;background:#080c10bf}
#capture{position:absolute;left:14px;bottom:12px;color:#fbf6e7;text-shadow:0 1px 4px #000;pointer-events:none}
section p{color:#aab3b9;margin:.45em 0}
[hidden]{display:none!important}
</style></head><body>
<main><header><h1>太空电梯 <small>WITNESS  /  EXPOSURE</small></h1><span class="mono">三维实机导览　__DESC__</span></header>
<div id="stage">
<video id="movie" playsinline preload="metadata" controls poster="__POSTER__" aria-label="太空电梯三维实机导览"></video>
<button id="start" aria-label="播放三维实机导览"><span></span></button>
</div>
<div class="toolbar"><span id="status" role="status">点击画面播放</span>
<div class="formats" aria-label="视频格式"><button id="webm">WebM</button><button id="mp4">H.264</button><a id="open" target="_blank" rel="noopener">单独打开视频</a></div></div>
<nav id="chapters" aria-label="跳到场景"></nav>
<section id="turntable"><div class="row"><h2>定格环看 · 九号舱</h2><span class="mono">360°　/　96 个机位</span></div>
<p>按住画面左右拖动，或用方向键绕舱观察。切换时刻会保留当前角度。桌面版可自由飞行。</p>
<nav id="times" aria-label="爆炸时刻"></nav>
<div id="orbit"><img id="turn" tabindex="0" draggable="false" alt="绕九号舱环看的定格画面"><button id="expand">全屏</button><span id="capture" class="mono"></span></div>
<div id="orbitNav"><button id="spin" aria-pressed="false">自动环绕</button><input id="angle" aria-label="环绕角度" type="range" min="0" max="95" value="0"><span class="mono" id="degrees"></span></div>
</section>
<section><div class="row"><h2>同一时刻，两版现场</h2><span class="mono" id="clock"></span></div>
<p>两侧均为本机三维程序渲染。左右拖动分隔线比较细节，部分镜头调整了机位。</p>
<nav id="shots" aria-label="对照场景"></nav>
<div id="compare"><img id="new" alt="新版实机画面"><img id="old" alt="上版实机画面">
<span class="tag" id="left">上一版</span><span class="tag" id="right">本次重做</span><div id="bar"></div>
<input type="range" min="0" max="100" step=".1" value="50" aria-label="上一版画面占比" id="split"></div>
</section>
<noscript>请在本机 Edge 或 Chrome 中启用 JavaScript 后打开。</noscript>
</main>
<script type="application/octet-stream" id="embedded">__VIDEO__</script>
<script>__PLAYER__</script>
</body></html>'''

JS = r"""
'use strict';
const meta=__META__, $=id=>document.getElementById(id), video=$('movie');
const names={webm:'WebM　540p',mp4:'H.264　720p'}, statusLine=$('status');
const urls={[meta.other]:meta.filename};
const packed=$('embedded').textContent.trim(), parts=[];
for(let i=0;i<packed.length;i+=131072){
  const bin=atob(packed.slice(i,i+131072)), part=new Uint8Array(bin.length);
  for(let j=0;j<bin.length;j++)part[j]=bin.charCodeAt(j);
  parts.push(part);
}
urls[meta.embedded]=URL.createObjectURL(new Blob(parts,{type:meta.mime}));
$('embedded').remove();
let format='', failed=new Set(), position=0, wantsPlay=false, epoch=0;
const label=()=>names[format]+(format===meta.embedded?' · 已内嵌':' · 同目录文件');
function play(){
  const turn=epoch;
  wantsPlay=true;
  video.play().catch(err=>{
    if(turn!==epoch || err.name==='AbortError' || video.error)return;
    wantsPlay=false;
    $('start').hidden=false;
    statusLine.textContent='请点击播放，或切换视频格式';
  });
}
function change(next,manual=false){
  if(manual)failed.clear();
  if(format===next&&!video.error)return;
  const keepPlaying=!video.paused||wantsPlay;
  if(Number.isFinite(video.duration)&&!video.error)position=video.currentTime;
  ++epoch;
  format=next;
  for(const key of Object.keys(names))$(key).setAttribute('aria-pressed',String(key===format));
  $('open').href=urls[format];
  const stamp=epoch;
  video.onloadedmetadata=()=>{
    if(stamp!==epoch)return;
    if(position>0&&position<video.duration)video.currentTime=position;
    if(!keepPlaying)statusLine.textContent=label()+'　·　点击画面播放';
  };
  video.onerror=()=>{
    if(stamp!==epoch)return;
    failed.add(format);
    const fallback=format===meta.embedded?meta.other:meta.embedded;
    if(!failed.has(fallback)){change(fallback);return;}
    wantsPlay=false;
    $('start').hidden=true;
    statusLine.textContent='无法解码。请用 Edge 或 Chrome 打开，或在同一文件夹中直接打开视频。';
  };
  statusLine.textContent=label();
  video.src=urls[format];
  video.load();
  if(keepPlaying)play();
}
video.onplaying=()=>{wantsPlay=false;$('start').hidden=true;statusLine.textContent=label()+'　·　播放中';};
video.onpause=()=>{if(!video.error&&!wantsPlay)statusLine.textContent=label()+'　·　暂停';};
video.onended=()=>{position=0;$('start').hidden=false;statusLine.textContent='播放结束　·　点击画面重播';};
$('start').onclick=play;
for(const key of Object.keys(names))$(key).onclick=()=>change(key,true);
function buttons(host,labels,click){
  $(host).hidden=!labels.length;
  return labels.map((name,i)=>{
    const b=document.createElement('button');
    b.textContent=name;
    b.onclick=()=>click(i);
    $(host).appendChild(b);
    return b;
  });
}
const activate=(buttons,k)=>buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(j===k)));
const chapters=buttons('chapters',meta.chapters.map(s=>s[1]),i=>{
  position=meta.chapters[i][0];video.currentTime=position;play();
});
video.ontimeupdate=()=>{
  if(!video.error&&video.readyState>=2)position=video.currentTime;
  let current=0;
  meta.chapters.forEach(([sec],i)=>{if(sec<=position)current=i;});
  activate(chapters,current);
};
const buttonsStill=buttons('shots',meta.shots.map(s=>s[0]),selectStill);
function selectStill(i){
  const [name,clock,before,after]=meta.shots[i];
  $('old').src=before;$('new').src=after;
  $('clock').textContent=clock+'　/　24 fps';
  activate(buttonsStill,i);
}
$('split').oninput=()=>{
  $('compare').style.setProperty('--split',$('split').value+'%');
  $('left').hidden=Number($('split').value)<16;
  $('right').hidden=Number($('split').value)>84;
};
selectStill(Math.max(0,meta.shots.findIndex(s=>s[0]==='九号舱')));
// Three independent turns share one set of camera positions.
const turn=$('turn'),angle=$('angle'),N=meta.turns[0][1].length;
let shot=1, heading=0, drag=null, rotation=0, lastStep=0;
function updateTurn(i) {
  heading=((Math.round(i)%N)+N)%N;
  const [clock,views]=meta.turns[shot];
  turn.src=views[heading];angle.value=heading;
  $('degrees').textContent=(360*heading/N).toFixed(1)+'°';
  $('capture').textContent=clock+'   /   '+String(heading+1).padStart(2,'0')+' of '+N;
  activate(times,shot);
}
function pauseSpin(){
  cancelAnimationFrame(rotation);rotation=0;
  $('spin').setAttribute('aria-pressed','false');$('spin').textContent='自动环绕';
}
function cycle(now){
  if(now-lastStep>70){updateTurn(heading+1);lastStep=now;}
  rotation=requestAnimationFrame(cycle);
}
const times=buttons('times',meta.turns.map((s,i)=>['爆闪','分离','余焰'][i]+'　'+s[0]),i=>{
  video.pause();shot=i;updateTurn(heading);
});
$('spin').onclick=()=>{
  if(rotation){pauseSpin();return;}
  video.pause();$('spin').textContent='停止环绕';$('spin').setAttribute('aria-pressed','true');
  rotation=requestAnimationFrame(cycle);
};
video.addEventListener('play',pauseSpin);
document.addEventListener('visibilitychange',()=>{if(document.hidden)pauseSpin();});
$('expand').onclick=async()=>{
  try{if(document.fullscreenElement)await document.exitFullscreen();else await $('orbit').requestFullscreen();}
  catch(err){$('expand').hidden=true;}
};
document.addEventListener('fullscreenchange',()=>{$('expand').textContent=document.fullscreenElement?'退出全屏':'全屏';});
angle.oninput=()=>{pauseSpin();updateTurn(Number(angle.value));};
turn.onpointerdown=e=>{
  video.pause();pauseSpin();turn.setPointerCapture(e.pointerId);
  drag=[e.pointerId,e.clientX,heading];
};
turn.onpointermove=e=>{
  if(drag&&drag[0]===e.pointerId)updateTurn(drag[2]+(drag[1]-e.clientX)*N/turn.clientWidth);
};
turn.onlostpointercapture=()=>{drag=null;};
turn.onkeydown=e=>{
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
    e.preventDefault();pauseSpin();updateTurn(heading+(e.key==='ArrowRight'?1:-1));
  }
};
updateTurn(0);
activate(chapters,0);
change(meta.embedded);
"""

if __name__ == '__main__':
    check = '--check' in sys.argv
    html = build(check)
    if check:
        print('Self-test passed, preview not written')
    else:
        target = OUTPUT / 'Exposure.html'
        tmp = target.with_suffix('.html.tmp')
        tmp.write_bytes(html.encode('utf-8'))
        tmp.replace(target)
        print(target, target.stat().st_size, 'bytes')
