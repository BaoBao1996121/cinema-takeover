"""Zip a tested, private preview. Run from the project root.

python -B pipeline/parcel.py <preview_root> <new_filename.zip>
The preview root contains 入画MVP, 入画验收 and 入画SOP/复查.
The raw film and production workspace are not part of this package.
"""
import hashlib,html,json,re,sys,zipfile,posixpath
from pathlib import Path
from urllib.parse import unquote
HELP="""入画    太空电梯
35.25 秒 · 12 个镜头 · 独立三维放映

请先把压缩包完整解压到一个可写目录。

试玩   打开「入画MVP」里的「入画.exe」。启动需要几秒。
       Tab 接管或交还镜头。空格暂停。M 打开原声。F1 显示按键。
       试试按 2 跟着电梯升空，再按住鼠标右键环绕。约 21 秒进舱。
       进舱后按 1 看整排座位，按 2 到 5 查看四位乘员。
       保留完整的 Engine 文件夹。建议 Windows x64 和 OpenGL 4.5 独显。

对照   用浏览器打开「入画验收」里的「放映室.html」。
       这里可切换同一段的不同录像、查看片源对照和白模、拖动乘员头像换角度。
       录像由同一个三维程序离线采样导出，文件夹内有单独的 mp4。

复查   「入画SOP」的「复查」文件夹内有图文复查、计时数据和漫游记录。
       完整工程、素材和制作依赖留在原工作站。此包仅供本地试用。
       角色、动作、不可见区域和云层均有近似。请同时检查原机位和自由视角。
"""
def sha(b):
    return hashlib.sha256(b).hexdigest()
def rows(b):
    return [s.split('  ',1) for s in b.decode('utf8').splitlines()]
def pack(root,dest):
    root=root.resolve()
    player,show,proof=root/'入画MVP',root/'入画验收',root/'入画SOP'/'复查'
    manifest=player/'SHA256SUMS.txt'
    if dest.suffix.lower()!='.zip' or dest.exists():raise FileExistsError(dest)
    paths={manifest:None}
    for digest,name in rows(manifest.read_bytes()):
        p=player/name
        if not p.resolve().is_relative_to(player) or len(digest)!=64 or p in paths:raise ValueError(name)
        paths[p]=digest
    gallery=['放映室.html','cuts.js','people.js','对白.srt','自由漫游.json','电影机位.json','电影机位.mp4','自由漫游.mp4']
    if (show/'留在原位.mp4').is_file():gallery+=['留在原位.mp4','留在原位.json']
    for f in gallery:
        paths[show/f]=json.loads((show/f).with_suffix('.json').read_text('utf8'))['sha256'] if f.endswith('.mp4') else None
    if (show/'逐镜复查.json').is_file():paths[show/'逐镜复查.json']=None
    if (proof/'passage.json').is_file():
        for f in ('passage.json','passage.jpg'):paths[proof/f]=None
    for pattern in ('stills/*.jpg','angles/*.jpg','0?-*.jpg'):
        paths.update({p:None for p in sorted(show.glob(pattern))})
    for f in ('复查.html','先读我.txt','review.json','test.json','occlusion.json','roam/walk.json','roam/walk.jpg'):
        paths[proof/f]=None
    paths.update({p:None for p in sorted(proof.glob('参考/crew??_*.jpg'))})
    checks={}
    temp=dest.with_suffix('.zip.incomplete')
    with zipfile.ZipFile(temp,'x',zipfile.ZIP_DEFLATED,compresslevel=4) as archive:
        def add(name,buf,digest=None):
            h=sha(buf)
            if digest and h!=digest:raise ValueError('Checksum failed: '+name)
            if name.casefold() in checks or ':' in name or '..' in name.split('/'):raise ValueError(name)
            checks[name.casefold()]=(h,name)
            stored=name.endswith(('.mp4','.jpg','.png','.npz','.zip'))
            archive.writestr(name,buf,compress_type=zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED)
        add('先看这里.txt',HELP.replace('\n','\r\n').encode('utf-8-sig'))
        for path,h in paths.items():
            if not path.resolve().is_relative_to(root):raise ValueError(path)
            add(path.relative_to(root).as_posix(),path.read_bytes(),h)
        content=''.join('%s  %s\n'%pair for pair in checks.values())
        archive.writestr('本包SHA256.txt',content.encode('utf8'))
    with zipfile.ZipFile(temp) as archive:
        names=set(archive.namelist())
        for h,p in rows(archive.read('本包SHA256.txt')):
            buf=archive.read(p)
            if sha(buf)!=h:raise ValueError('Read-back: '+p)
            if p.endswith('.html'):
                doc=re.sub(r'(<script\b[^>]*>).*?</script>',r'\1',buf.decode('utf8'),flags=re.S|re.I)
                for uri in re.findall(r'(?:src|href)="([^"]+)"',doc):
                    uri=unquote(html.unescape(uri)).split('#')[0]
                    if not uri or uri.startswith('data:'):continue
                    q=posixpath.normpath(posixpath.join(posixpath.dirname(p),uri))
                    if q not in names:raise FileNotFoundError(f'{p} -> {q}')
        if len(names)!=len(checks)+1:raise ValueError('Invalid directory')
    temp.rename(dest)
    print(len(checks),'files validated,',round(dest.stat().st_size/1048576.,2),'MiB')
    with dest.open('rb') as f:print(hashlib.file_digest(f,'sha256').hexdigest())
if __name__=='__main__':
    pack(Path(sys.argv[1]),Path(sys.argv[2]))
