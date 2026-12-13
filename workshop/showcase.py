"""Render the same path as Y in the viewer. No movie file or playback is used."""
import time, sys, subprocess as sp
from pathlib import Path
import imageio_ffmpeg as ff
from PIL import Image,ImageDraw,ImageFont
from scene import Stage
import cut
labels=['赤道港','控制塔与发射区','上升段','机库疏散','云中编队','冲出云海','九号舱','失联前夕','时间冻结   /   环绕九号舱','观察舱   /   失联警报','追踪   /   脱落的舱段','舱内失重','残舱坠落','环架解体','地面回望']
def render(dst,ss):
    w,h=1920,1080
    cmd=[ff.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-s',f'{w}x{h}','-r','24','-pix_fmt','rgb24','-i','-','-vf','scale=out_color_matrix=bt709,format=yuv420p,fade=t=in:d=0.46,fade=t=out:st=55.55:d=0.65','-c:v','libx264','-crf','18','-preset','veryfast','-threads','6','-maxrate','15M','-bufsize','24M','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-an','-movflags','+faststart',str(dst)]
    stage=Stage(w,h);stage.quality=1.27
    fnt=ImageFont.truetype('msyhbd.ttc',24);mono=ImageFont.truetype('consolab.ttf',27)
    lay=Image.new('RGBA',(w,140))
    d=ImageDraw.Draw(lay)
    for y in range(140):d.line((0,y,w,y),(1,8,12,int(162*(y/139)**1.75)))
    begin=time.monotonic();count=round(24*cut.DURATION)
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for frame in range(count):
            u=frame/24.;t,stage.free,i,speed=cut.sample(u)
            stage.shutter=0. if speed==0 else speed*.73
            stage.trajectory=lambda sec:cut.sample(u+(sec-t)/speed)[1] if speed else stage.free
            im=Image.fromarray(stage.render(t,ss))
            im.paste(lay,(0,h-140),lay)
            draw=ImageDraw.Draw(im,'RGBA')
            stamp=round(t*24)
            text='%02d:%02d:%02d'%(stamp//1440,stamp//24%60,stamp%24)
            accent=(255,170,96) if speed==0 else (156,244,225)
            draw.rectangle((66,993,70,1017),fill=accent)
            draw.text((91,1006),text,anchor='lm',font=mono,fill='white')
            draw.text((243,1004),labels[i],anchor='lm',font=fnt,fill='white',stroke_fill=(0,5,10,85),stroke_width=1)
            draw.text((1855,1004),'三维实机    /    %02d'%(i+1),anchor='rm',font=fnt,fill=(222,228,232))
            if frame%120==0:print(frame,'/',count,round(time.monotonic()-begin,1),flush=True)
            proc.stdin.write(im.tobytes())
        proc.stdin.close();assert proc.wait()==0
    print('frames rendered',count,round(time.monotonic()-begin,1))
def mux(p,dst):
    import score
    audio=p.with_suffix('.wav');score.write(str(audio))
    sp.run([ff.get_ffmpeg_exe(),'-v','error','-y','-i',str(p),'-i',str(audio),'-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(dst)],check=True)
if __name__=='__main__':
    dst=Path(sys.argv[1]) if len(sys.argv)>1 else Path('Witness-Detail.mp4')
    tmp=dst.with_suffix('.video.mp4')
    if '--mux' not in sys.argv:render(tmp,4)
    if '--silent' not in sys.argv:mux(tmp,dst)
