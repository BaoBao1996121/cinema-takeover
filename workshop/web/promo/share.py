"""Build the small review package with the portable player and the vertical hook."""
import argparse,hashlib,subprocess as sp,zipfile,tempfile
from pathlib import Path
import imageio_ffmpeg as ff

def main(root,work):
    html=root/'入画-太空电梯.html'
    full=root/'入画-接管镜头-15秒竖屏.mp4'
    packet=root/'入画-离线体验包.zip'
    small=root/'轻量分享'/'入画-接管镜头-15秒竖屏.mp4'
    small.parent.mkdir(exist_ok=True)
    assert (work/'flash.wav').is_file() and html.exists() and full.exists()
    with tempfile.TemporaryDirectory(dir=work) as src:
        src=Path(src)
        mini=src/'clip.mp4'
        opts=[ff.get_ffmpeg_exe(),'-y','-nostdin','-v','error','-i',str(full),'-map','0:v:0',
              '-map','0:a:0','-vf','scale=720:1280:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p',
              '-c:v','libx264','-threads','6','-preset','fast','-b:v','3270k','-maxrate','5800k','-bufsize','9500k',
              '-profile:v','high','-pix_fmt','yuv420p','-g','96','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
              '-passlogfile',str(src/'pass'),'-force_key_frames','0,1.5,2.5,5.5,7.5,8.75,11.5,13.5']
        sp.run(opts+['-pass','1','-an','-f','null','-'],check=True)
        sp.run(opts+['-pass','2','-c:a','copy','-movflags','+faststart+write_colr',str(mini)],check=True)
        small.write_bytes(mini.read_bytes())
    review(html,small,packet)

def review(html,small,packet):
    note="""入画 · 太空电梯

请把压缩包完整解压到电脑。戴上耳机看第一份 15 秒预告，再用 Chrome 或 Edge 双击第二个 HTML。无需安装和联网。建议开启浏览器硬件加速。

按 T 体验跟随配乐的预告运镜。第 7 秒按 Tab，把镜头留在手里。
按住右键拖动，绕到电梯背面。按空格，让时间继续。
WASD 移动，E 上升，Q 下降，按住 Shift 加速。G 切换跟随和定点。
V 或顶部「原片对比」可开关电影原片小窗。主画面仍是实时三维场景，原片和它逐帧对齐。拖动小窗移动，用滚轮、拖动下方任一角或双指等比缩放。点复位图标恢复位置和大小。
漫游时轻点小窗画面或按 Tab，回到剧情当下。
M 开关声音。F 全屏。按问号查看全部操作。

这是基于所提供片段和三维重建的内部体验样片，镜头外包含推断。请在具备授权的范围内使用。
"""
    parts={'01 先看 · 15秒.mp4':small.read_bytes(),'02 接管镜头 · 入画.html':html.read_bytes(),'操作说明.txt':note.replace('\n','\r\n').encode('utf-8-sig')}
    tmp=packet.with_suffix('.tmp')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for k,v in parts.items():
            z.writestr(k,v,compress_type=zipfile.ZIP_STORED if k.endswith('.mp4') else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None and set(z.namelist())==set(parts)
        for k,v in parts.items():
            assert z.read(k)==v
    tmp.replace(packet)
    print(small,small.stat().st_size,packet,packet.stat().st_size,hashlib.sha256(packet.read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--work',type=Path,required=True)
    main(**vars(p.parse_args()))
