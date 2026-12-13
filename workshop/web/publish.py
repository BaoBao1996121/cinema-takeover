"""Assemble a relative-path static site and a self-contained local copy."""
from pathlib import Path
import argparse,base64,gzip,json,hashlib,shutil,sys,io
from PIL import Image
from meshpack import wire,sha,ASSET,HERE,ROOT
from glsl_es import shaders
from cutlist import Edit
from captions import CUES,TIMECARD

def text(file):return (HERE/file).read_text('utf-8-sig')
def b64(data):return base64.b64encode(data).decode()
def prepare(root,description,frames):
    import outside,assets
    from reduce_models import process
    cache=root/'build'
    cache.mkdir(parents=True,exist_ok=True)
    def add(key,s):
        data=wire(s.emit(cache))
        (cache/(key+'.json')).write_bytes(data)
    for k,fn in outside.BUNDLES.items():
        if description is None or k in description:add(k,fn())
    if description is None or 'walk' in description:add('walk',assets.travel())
    if description is None or 'audio' in description:add('audio6' if frames==502 else 'audio',assets.audio(frames))
    if frames>502:
        if description is None or 'score' in description:add('score',assets.score())
        import interior
        if description and set(description).isdisjoint(interior.labels()):return
        process(root/'reduced',['1','2','3','4','cabin'])
        interior.produce(root,description)

def assemble(base,site,offline,cover,full=True):
    build=base/'build'
    site.mkdir(parents=True,exist_ok=True)
    (site/'assets').mkdir(exist_ok=True)
    edit=Edit('extended' if full else 'outside')
    description='太空电梯 · 互动版' if full else '太空电梯 · 外景版'
    keys={'ascent':'电梯','walk':'移动空间','clouds':'云层','audio':'声音','port':'港区','harbour':'车流与烟雾','livery':'近景材质'}
    group=['orbit','port']
    files=['decode','gpu','navigation','flight','quay','smoke','stream','reel','monitor','player','showcase']
    if full:
        import interior
        keys.update(interior.labels())
        keys['score']='演示配乐'
        group+=['room']
        files+=['cast','room','route']
    files+=['start']
    specs={}
    for k,label in keys.items():
        key='audio6' if k=='audio' and not full else k
        entry=json.loads((build/(key+'.json')).read_bytes())
        src=build/entry['file']
        raw=src.read_bytes()
        if sha(raw)!=entry['hash'] or len(raw)!=entry['size']:raise RuntimeError('rebuild '+k)
        (site/'assets'/entry['file']).write_bytes(raw)
        specs[k]=dict(entry,label=label)
    source_files=json.loads((build/'originals.json').read_bytes())
    originals={}
    for cue in edit.rails:
        k='original'+str(cue.shot)
        rec=source_files[k]
        if (rec['start'],rec['at'],len(rec['samples']))!=(cue.start,cue.at,cue.length):
            raise ValueError('Re-cut reference for '+k)
        raw=(build/rec['file']).read_bytes()
        if len(raw)!=rec['size'] or sha(raw)!=rec['hash']:raise ValueError('Verify '+k)
        (site/'assets'/rec['file']).write_bytes(raw)
        originals[k]=rec
    webcode=wire({k:shaders(k) for k in group})
    edition=dict(version='RH WEB 1.5' if full else 'RH WEB EX 1.5',cues=[vars(c) for c in edit.rails],
                 words=[x for x in CUES if any(x[0]<c.end and x[1]>c.start for c in edit.rails)],
                 card=TIMECARD,frames=edit.length,files=specs,originals=originals)
    script='\n'.join(text(x+'.js') for x in files)
    script=script.replace('/*GPU*/null',json.dumps(b64(gzip.compress(webcode,mtime=0))))
    script=script.replace('/*DATA*/null',wire(edition).decode())
    img=io.BytesIO()
    source=Image.open(cover).convert('RGB')
    source.thumbnail((1280,462),Image.Resampling.LANCZOS)
    source.save(img,format='WEBP',method=5,quality=88)
    style=text('screen.css')+text('monitor.css')+'\n:root{--cover:url("data:image/webp;base64,'+b64(img.getvalue())+'")}\n'
    template=text('index.html').replace('/*STYLE*/',style).replace('/*PLAYER*/',script)
    template=template.replace('<!--EDITION-->',description)
    head,tail=template.split('<!--EMBED-->')
    html=(head+tail).encode('utf-8')
    (site/'index.html').write_bytes(html)
    (site/'sw.js').write_bytes(text('sw.js').replace('/*VERSION*/',sha(html)).encode())
    (site/'.nojekyll').write_bytes(b'')
    (site/'.gitattributes').write_bytes(b'*.html -text\n*.js -text\n*.bin binary\n')
    if full:
        for file in ('NOTICE.txt','LICENSE-MediaPipe.txt'):
            shutil.copyfile(ASSET/'crew01'/file,site/file)
    if offline:
        offline.parent.mkdir(parents=True,exist_ok=True)
        out=offline.with_suffix('.tmp')
        with out.open('wb') as f:
            f.write(head.encode())
            for key,spec in (specs|originals).items():
                f.write(('<script type="application/octet-stream" id="asset-'+key+'">').encode())
                f.write(base64.b64encode((build/spec['file']).read_bytes()))
                f.write(b'</script>\n')
            if full:
                for file in ('NOTICE.txt','LICENSE-MediaPipe.txt'):
                    content=(site/file).read_text('utf-8-sig')
                    f.write(('<script type="text/plain">'+content+'</script>\n').encode())
            f.write(tail.encode())
        out.replace(offline)
        print('standalone:',offline,offline.stat().st_size)
    print('site:',site,'shell:',len(html),'total:',sum(s['size'] for s in (specs|originals).values())+len(html))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,required=True,help='Working cache directory')
    ap.add_argument('--site',type=Path,required=True,help='Static site staging folder')
    ap.add_argument('--offline',type=Path)
    ap.add_argument('--cover',type=Path,required=True,help='An exterior still rendered by the player')
    ap.add_argument('--outside',action='store_true')
    ap.add_argument('--make',nargs='*',help='Rebuild all or selected bundles')
    a=ap.parse_args()
    if a.make is not None:prepare(a.root,a.make or None,502 if a.outside else 846)
    assemble(a.root,a.site,a.offline,a.cover,not a.outside)

if __name__=='__main__':main()
