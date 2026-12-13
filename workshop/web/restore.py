"""Rebuild the HTML client and its release from a previously exported site.

Uses only the Python standard library. Reads material data, not JS programs,
from a known local production bundle. All new code comes from this checkout.
"""
import argparse,base64,hashlib,json,re,zipfile
from pathlib import Path
from release_web import build
HERE=Path(__file__).resolve().parent
SCRIPTS='decode gpu navigation flight quay smoke stream reel monitor player showcase cast room route start'.split()
def source(name):return (HERE/name).read_text(encoding='utf-8-sig')
def digest(data):return hashlib.sha256(data).hexdigest()
def restore(archive:Path,root:Path,dest:Path):
    site=root/'distribution'/'ruhua'
    portable=root/'full.html'
    if archive.resolve()==(dest/'入画-GitHub-Pages.zip').resolve():
        raise ValueError('Choose a separate folder to preserve the source archive')
    site.mkdir(exist_ok=True,parents=True)
    (site/'assets').mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        if any(i.file_size>24*1024**2 for i in z.infolist()):
            raise ValueError('Unexpected item size')
        index=z.read('index.html').decode('utf8')
        shader=re.search(r'const compressedCode=("[A-Za-z0-9+/=]+");',index).group(1)
        cover=re.search(r':root\{--cover:url\("data:image/webp;base64,[A-Za-z0-9+/=]+"\)\}',index).group(0)
        plan=json.JSONDecoder().raw_decode(index.split('const edition=',1)[1])[0]
        if len(plan.get('originals',{}))!=12 or len(plan['files'])!=22 or plan['frames']!=846 or len(plan['cues'])!=12:
            raise ValueError('Expected a 1.5 bundle with all 12 original clips')
        meta=json.dumps(plan,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
        script='\n'.join(source(x+'.js') for x in SCRIPTS)
        script=script.replace('/*GPU*/null',shader).replace('/*DATA*/null',meta)
        css=source('screen.css')+source('monitor.css')+'\n'+cover+'\n'
        template=source('index.html').replace('/*STYLE*/',css).replace('/*PLAYER*/',script)
        template=template.replace('<!--EDITION-->','太空电梯 · 互动版')
        head,tail=template.split('<!--EMBED-->')
        html=(head+tail).encode()
        (site/'index.html').write_bytes(html)
        (site/'sw.js').write_bytes(source('sw.js').replace('/*VERSION*/',digest(html)).encode())
        for key in ('.gitattributes','.nojekyll','LICENSE-MediaPipe.txt','NOTICE.txt'):
            (site/key).write_bytes(z.read(key))
        temp=portable.with_suffix('.tmp')
        with temp.open('wb') as f:
            f.write(head.encode())
            for key,record in (plan['files']|plan['originals']).items():
                name=record['file']
                if not re.fullmatch(r'[A-Za-z0-9]+',key) or not re.fullmatch(r'[A-Za-z0-9]+-[a-f0-9]{18}\.bin',name):
                    raise ValueError('Unexpected asset identifier')
                data=z.read('assets/'+name)
                if len(data)!=record['size'] or digest(data)!=record['hash']:
                    raise ValueError('Asset checksum mismatch for '+key)
                (site/'assets'/name).write_bytes(data)
                f.write(f'<script type="application/octet-stream" id="asset-{key}">'.encode())
                f.write(base64.b64encode(data))
                f.write(b'</script>\n')
            for key in ('NOTICE.txt','LICENSE-MediaPipe.txt'):
                notice=(site/key).read_text('utf-8-sig')
                if '</script' in notice.lower():raise ValueError('Invalid notice')
                f.write(('<script type="text/plain">'+notice+'</script>\n').encode())
            f.write(tail.encode())
        temp.replace(portable)
    build(site,portable,dest)
    print('Same index as input:',html==index.encode())
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--dest',type=Path,required=True)
    restore(**vars(parser.parse_args()))
