"""Typeface, caution stripes and work-zone stencils, authored in local UV."""
from PIL import Image,ImageFont,ImageDraw
from yard import PATH,Builder,np
SIZE=2048
SLOTS={
 'C3':(16,16,378,498),'C2':(430,16,378,498),'panel':(849,16,1168,373),
 'lane':(16,539,1512,356),'arrow':(1551,439,457,541),
 '02':(22,981,795,431),'west':(851,995,1153,379),
 'unit':(22,1440,745,230),'truck':(811,1460,581,217),'warning':(1427,1400,580,194),
 'sector':(26,1722,873,256),'UEG':(932,1731,555,223),'bay':(1533,1631,472,347)}
def chart(name):
    x,y,w,h=SLOTS[name]
    return [((x+i*(w-1)+.5)/SIZE,(y+j*(h-1)+.5)/SIZE) for i,j in [(0,0),(1,0),(1,1),(0,1)]]
def plaque(a,name,p,u,v,role=31):
    p=np.array(p)
    x=.5*np.array(u);y=.5*np.array(v)
    a.polygon([p-x+y,p+x+y,p+x-y,p-x-y],'fog',role,chart(name))
def label(a,name,p,w,h,role=31):plaque(a,name,p,(w,0.,0.),(0.,0.,h),role)
def make():
    sheet=Image.new('RGB',(SIZE,SIZE),'#b9b9ac')
    for name,(x,y,w,h) in SLOTS.items():
        colors={
         'C2':('#D8BD69','#31332F'),'C3':('#EBD181','#363938'),
         'panel':('#264350','#EDF0E2'),'lane':('#35464B','#D1CEC1'),
         'arrow':('#536366','#E6E1D1'),'02':('#DFDDCC','#343939'),
         'west':('#293C46','#D1D5C8'),'bay':('#405457','#F2ECDA'),
         'unit':('#C4C5B8','#424340'),'truck':('#D7DACE','#262C2F'),
         'warning':('#E9B153','#484639'),'sector':('#363D41','#E1C385'),
         'UEG':('#D3D0BE','#3F4845')}
        bg,fg=colors[name]
        image=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(image)
        def write(msg,px,a,b,typ='arialbd.ttf',color=fg,anchor='mm'):
            d.text((a*w,b*h),msg,font=ImageFont.truetype(typ,px),fill=color,anchor=anchor)
        def line(px,y0,y1,start=.08,end=.92,c=fg):d.line((w*start,h*y0,w*end,h*y1),fill=c,width=px)
        def border(weight,inset):
            d.rectangle([inset,inset,w-1-inset,h-1-inset],outline=fg,width=weight)
        if name.startswith('C'):
            border(6,8)
            line(18,.111,.111)
            write(name,221,.5,.409)
            line(6,.689,.689)
            write('登舱通道',56,.50,.792,'msyhbd.ttc')
            write('BOARDING  LANE',26,.5,.89)
        elif name=='panel':
            border(6,16)
            write('中央转运区',122,.498,.348,'msyhbd.ttc')
            write('TRANSPORT       /       TERMINAL   02',44,.5,.721)
        elif name=='lane':
            border(6,14)
            line(3,.669,.669)
            write('升 降 舱   0 2        /        主 车 道',136,.5,.369,'msyhbd.ttc')
            write('SPACE  ELEVATOR       /       SERVICE  ACCESS       /       BAY  02',39,.5,.807)
        elif name=='02':
            write('02',397,.5,.465)
        elif name=='arrow':
            border(7,13)
            d.polygon([(209,68),(62,251),(167,251),(167,455),(289,455),(289,251),(402,251),(252,68)],fill=fg)
        elif name=='west':
            border(6,13)
            write('货 运    /    西 区',134,.5,.376,'msyhbd.ttc')
            write('FREIGHT  TRANSFER     WEST',49,.512,.759)
        elif name=='unit':
            write('UEG    -    SEV    02',74,.5,.323)
            line(6,.542,.542)
            write('PORTABLE  POWER   /    2 7 1 5',29,.5,.769)
        elif name=='truck':
            write('UEG    0265',88,.5,.369);write('GROUND    SERVICES',32,.5,.737)
        elif name=='warning':
            for j in range(-2,9):
                a=j*98;d.polygon([(a+86,-2),(a+136,-2),(a+46,h+1),(a-4,h+1)],fill=fg)
        elif name=='sector':
            border(7,11)
            write('C3    /   地 面 勤 务',79,.5,.36,'msyhbd.ttc')
            write('GROUND      SERVICES',38,.5,.717)
        elif name=='UEG':
            write('UEG',171,.5,.439)
        elif name=='bay':
            border(8,12);write('02',257,.5,.43);write('CONTROL',35,.5,.829)
        block=np.pad(np.array(image),((6,6),(6,6),(0,0)),mode='edge')
        sheet.paste(Image.fromarray(block),(x-6,y-6))
    PATH.mkdir(exist_ok=True,parents=True)
    sheet.save(PATH/'labels.png',compress_level=6)
if __name__=='__main__':make()
