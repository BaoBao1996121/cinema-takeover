"""Contact proof: real footage, one 3D camera at the gate, and a second real GL render."""
import json,os,shutil,sys,math,time,wave
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw
from portrait import Portrait,orbit,ROOT,ASSETS
from acting import Take
from lookdev import text,WHITE,MINT,NUM,MUTED,PAPER,BRONZE
from vault import Vault
from dialogue_sound import save,ff,sp
CROP={37:(1184,344,342),39:(872,196,215),42:(820,287,542),44:(811,229,373),46:(807,278,392),50:(869,191,222)}
SIDE={37:32,39:8,42:34,44:-38,46:-26,50:14}
plan=[(37,1,'回头问话'),(37,3,'慢放看口型'),(44,1,'听到消息'),(46,1,'转头'),(39,1,'观察视线'),(37,0,'定格绕看'),(37,1,'回到原速')]
native='--detail' in sys.argv
if native:
    from capture_detail import boxes
    from facial import STUDIO
    CROP.update({37:(1193,350,299),44:(819,231,322),46:(813,269,342)})
outdir=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'表演验证'
outdir.mkdir(parents=True,exist_ok=True)
lab=Path(os.getenv('RUHUA_LAB',outdir))
def audio(k):
    with wave.open(str(ASSETS/f'voice{k}.wav'),'rb') as h:return np.frombuffer(h.readframes(h.getnframes()),np.int16).reshape(-1,2)
w,h=632,710
def header(title,n,k,num,total,label,speed,aux):
    im=Image.new('RGB',(1920,1080),PAPER)
    d=ImageDraw.Draw(im)
    d.rectangle([32,31,38,75],fill=MINT)
    text(d,57,52,'入画',32)
    text(d,177,54,('动态细节    /    ' if native else '表演测试    /    ')+title,27)
    text(d,1884,54,'#'+str(n)+'   ·   '+label,24,NUM,'c','rm')
    for j,name in enumerate(['电影画面','三维模型  ·  还原机位','三维模型  ·  '+aux]):
        x=8+636*j
        text(d,x+25,127,name,23,BRONZE if j==0 else MINT)
    d.rectangle((30,918,1888,921),fill='#263B43')
    frac=(num+1.)/total
    d.rectangle((30,918,30+round(1858*frac),921),fill=MINT)
    footer={37:'留意说话时的收唇、闭口和再次张嘴。',39:'眼睛先看向一侧，随后转头。',44:'她正听对方说话。留意垂眼和重新抬头的时刻。',46:'同一次转头，从另一个角度看。'}[k]
    if not speed:footer='时间停在同一帧，右侧镜头独立移动。'
    if speed==3:footer='原片每帧停留三倍时间，三维模型按同一时间插值。'
    text(d,34,970,footer,26)
    text(d,34,1027,'两台相机拍摄同一个三维人物。皮肤、眼部和口腔光色来自片源局部，未拍到的部分为推断。',21,MUTED,'m')
    text(d,1887,974,'24 FPS     /     '+f'{num+1:03d}  —  {total:03d}',22,NUM,'mono','rm')
    text(d,1887,1027,'未使用整帧投影',20,MINT,'m','rm')
    return im
def extract(raw,n,c):
    if native:
        x,y,_=boxes(n)
        pic=cv2.imread(str(STUDIO/'detail'/f'{n}.png'))
        grid=np.indices((h,w),np.float32).transpose(1,2,0)[:,:,::-1]
        coords=(grid-[.5*w-.5,.5*h-.5])*c[2]/w
        return cv2.remap(pic,np.float32((coords+c[:2])*2.-[x,y]-.5),None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)[:,:,::-1]
    src=raw.get(n)[0]
    x,y,width=c
    return cv2.resize(cv2.getRectSubPix(src,(width,round(width*h/w)),(x-.5,y-.5)),(w,h),interpolation=cv2.INTER_CUBIC)[:,:,::-1]
def run():
    player=Take()
    raw=None if native else Vault()
    p=Portrait(w,h,True,True)
    sound=[]
    for k,speed,title in plan:
        if speed==1:sound.append(audio(k))
        elif speed==0:sound.append(np.zeros((104*2000,2),np.int16))
        else:sound.append(np.zeros((len(audio(k))*speed,2),np.int16))
    audiofile=lab/'dialogue_mix.wav'
    save(audiofile,np.concatenate(sound))
    temp=lab/'v02-dialogue.mp4'
    cmd=[ff.get_ffmpeg_exe(),'-v','error','-nostdin','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-r','24','-i','-','-i',str(audiofile),
      '-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','5','-preset','veryfast','-crf','14',
      '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',str(temp)]
    proc=sp.Popen(cmd,stdin=sp.PIPE,creationflags=0x08000000)
    t0=time.monotonic();counts=0
    try:
        for k,speed,title in plan:
            start,end=player.info[k]
            total=(end-start)*speed if speed else 104
            c=CROP[k]
            for i in range(total):
                frame=(start+i/speed) if speed else 29735
                n=int(frame)
                player.apply(p,frame)
                u=i/max(1.,total-1.)
                angle=SIDE[k] if speed else -18.+(98.*(u*u*(3.-2.*u)))
                if speed==3:angle=10.+40.*u
                label={1:'原速原声',3:'1/3 速   静音',0:'时间暂停'}[speed]
                aux='绕到侧面' if speed==0 else '换个角度'
                im=header(title,n,k,i,total,label,speed,aux)
                im.paste(Image.fromarray(extract(raw,n,c)),(8,163))
                im.paste(Image.fromarray(p.render(player.matched(p,c),4)),(644,163))
                if k==39:
                    p.offset=np.zeros(2)
                    view=orbit(-29.+u*21.,4.,118.,(0.,.6,-2.3),3197.)
                else:view=player.face_cam(p,angle,3.9,27.6 if native else 31.5)
                im.paste(Image.fromarray(p.render(view,4)),(1280,163))
                if speed==1 and n in (29731,29735,30100,30128):
                    im.save(lab/f'proof-{n}.jpg',quality=97,subsampling=0)
                proc.stdin.write(im.tobytes());counts+=1
            print('Rendered',title,counts,round(time.monotonic()-t0,2),flush=True)
    finally:
        proc.stdin.close();r=proc.wait()
        if raw:raw.close()
    if r:raise OSError(r)
    dst=outdir/('入画-动态肤色与表情.mp4' if native else '入画-同一句话三个视角.mp4')
    shutil.copyfile(temp,dst)
    print(dst,dst.stat().st_size,counts,counts/24,flush=True)
if __name__=='__main__':run()
