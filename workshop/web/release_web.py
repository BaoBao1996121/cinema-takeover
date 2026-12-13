"""Ship only files referenced by this version of the movie player."""
import argparse,base64,hashlib,json,re,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def build(stage:Path,standalone:Path,dest:Path):
    index=(stage/'index.html').read_bytes()
    assert b'const edition=' in index
    data=json.JSONDecoder().raw_decode(index.split(b'const edition=',1)[1].decode())[0]
    assert len(data['cues'])==12 and data['frames']==846
    assert len(data['files'])==22 and 'score' in data['files']
    assert len(data['originals'])==len(data['cues'])
    for c in data['cues']:
        clip=data['originals']['original'+str(c['shot'])]
        assert (clip['start'],clip['at'],len(clip['samples']))==(c['start'],c['at'],c['end']-c['start'])
        assert clip['samples'][0][1]>0
        assert all(p>=0 and n and p+abs(n)<=clip['size'] for p,n in clip['samples'])
    worker=(stage/'sw.js').read_bytes()
    assert worker.count(sha(index).encode())==2
    entries={'index.html':index,'sw.js':worker,'README.md':(HERE/'PAGES.md').read_bytes()}
    for k in ('.gitattributes','.nojekyll','NOTICE.txt','LICENSE-MediaPipe.txt'):
        entries[k]=(stage/k).read_bytes()
    offline=standalone.read_bytes()
    assert offline.startswith(b'<!DOCTYPE html>')
    for key,record in (data['files']|data['originals']).items():
        assert re.fullmatch(r'[A-Za-z0-9]+-[a-f0-9]{18}\.bin',record['file'])
        path='assets/'+record['file']
        blob=(stage/path).read_bytes()
        assert len(blob)==record['size'] and sha(blob)==record['hash']
        assert len(blob)<24*1024**2
        tag=('id="asset-'+key+'">').encode()
        at=offline.index(tag)+len(tag)
        end=offline.index(b'</script>',at)
        assert sha(base64.b64decode(offline[at:end],validate=True))==record['hash']
        entries[path]=blob
    assert not re.search(rb'<(?:script|video|iframe|audio)\b[^>]*\bsrc=',index,re.I)
    # Everything up to the assets and from the final script onwards must match.
    a=index.index(b"\n<script>\n'use strict';")
    assert offline.startswith(index[:a]) and offline.endswith(index[a:]),"Rebuild the embedded version and site together"
    dest.mkdir(parents=True,exist_ok=True)
    out=dest/'入画-太空电梯.html'
    zipname=dest/'入画-GitHub-Pages.zip'
    tmp=zipname.with_suffix('.preparing')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for name,b in entries.items():
            item=zipfile.ZipInfo(name,(2026,12,13,0,0,0))
            item.external_attr=0o100644<<16
            item.compress_type=zipfile.ZIP_STORED if name.endswith('.bin') else zipfile.ZIP_DEFLATED
            z.writestr(item,b)
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(entries)
        for k,v in entries.items():assert sha(z.read(k))==sha(v)
    tmp.replace(zipname)
    local=out.with_suffix('.preparing')
    local.write_bytes(offline)
    assert sha(local.read_bytes())==sha(offline)
    local.replace(out)
    report={'version':data['version'],'frames':data['frames'],'fps':24,'cues':data['cues'],
            'entryBytes':len(index),'payloadBytes':sum(d['size'] for d in data['files'].values()),
            'originalBytes':sum(d['size'] for d in data['originals'].values()),
            'originalFrames':sum(len(d['samples']) for d in data['originals'].values()),
            'siteTotalBytes':sum(len(v) for v in entries.values()),'portableBytes':len(offline),
            'zipBytes':zipname.stat().st_size,'selfContainedAndSiteMatch':True,
            'manifest':{k:{'bytes':len(v),'sha256':sha(v)} for k,v in entries.items()}}
    (dest/'验证').mkdir(exist_ok=True)
    (dest/'验证'/'网站文件校验.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
    print('Files',len(entries),'shell',len(index),'packed payload',report['payloadBytes'])
    print(out,out.stat().st_size,sha(offline))
    print(zipname,zipname.stat().st_size,sha(zipname.read_bytes()))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for name in ('stage','standalone','dest'):ap.add_argument('--'+name,required=True,type=Path)
    build(**vars(ap.parse_args()))
