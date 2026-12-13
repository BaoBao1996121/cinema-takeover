"""Machine and local HTML review queue. No service calls or inference.
Per-role capture coverage is reported separately from the shared 3D set.
"""
from pathlib import Path
from collections import Counter
import sys,json,shutil,argparse,html
import numpy as np
from recipe import ROOT,PIPE,EVIDENCE,CAPTURE_HOME,write_info
from cutlist import Edit
from blocking import StageMarks
from PIL import Image
ROLES=['crew01','crew02','crew03','crew04']
METHODS=['direct','guide','flow','prop','joined','staged']
LABELS=['直接定位','引导点','光流','耳机辅助','镜间衔接','补演']
def read(path):return json.loads(path.read_text(encoding='utf8'))
def esc(s):return html.escape(str(s))
def summary(actor):
    name=read(PIPE/'profiles'/(actor+'.json'))['title']
    def get(s):return read(EVIDENCE/(actor+'_'+s+'.json'))
    ck=get('checks');groom=get('groom');neck=get('neck');shape=get('landmarks')
    worst=[]
    for r in ck['review']:
        worst.append(dict(n=r['n'],shot=r['k'],method=r['method'],reason=r['reason'],
                          detail=r['reason_detail'],patch=r['patch'],change=r['change']))
    edit=Edit("extended")
    ready=[r for r in worst if edit.locate(r["n"]) is not None]
    return dict(id=actor,role=name,library_frames=ck['total'],views=ck['views_checked'],library=ck['graded'],
        tiers=ck['tier'],eyes=ck['iris_review_count'],neck_alerts=neck['warnings'],
        neck_frames=neck['frames'],peak_crease=neck['worst']['sharpest_angle_deg'],
        groom=groom['groom'],tint=groom['tint'],hair_views=groom['views'],
        traces=groom.get('trace',{}).get('summary',{}),
        shape_samples=len(shape['test_frames']),reprojection=shape['subject'],review=(ready or worst)[:2],
        exception_count=len(worst),checklist=worst)
def gate():
    edit=Edit('inside')
    table={i:Counter() for i in range(1,5)}
    f=StageMarks()
    clips={}
    # Partially observed motions remain assigned to the correct category.
    # A pose with a tracked receiver never counts as a face observation.
    for i,actor in enumerate(ROLES,1):
        path=CAPTURE_HOME if i==1 else CAPTURE_HOME/'people'/actor
        for cue in edit.rails:
            k=cue.shot
            if k not in f.takes[i].clips:continue
            with np.load(path/'acting'/('performance%03d.npz'%k)) as a:
                assert int(a['start'])==cue.start and int(a['end'])==cue.end
                modes=np.where(a['observations']>0,'direct',np.where(a['guide']>0,'guide','flow'))
                assert len(modes)==cue.length
                clips[i,k]=modes
    receiver=read(EVIDENCE/'receiver.json')
    shots={};angles={i:(0.,0) for i in table}
    for cue in edit.rails:
        k=cue.shot
        rows={i:Counter() for i in table}
        prev={}
        for n in range(cue.start,cue.end):
            f.frame(k,n)
            for i,q in f.marks.items():
                method=q['kind']
                if method=='captured':method=str(clips[i,k][n-cue.start])
                elif method=='joined' and i==receiver['actor'] and k in f.reverse:
                    if receiver['shots'][str(k)]['frames'][n-cue.start]['observed']:method='prop'
                assert method in METHODS
                rows[i][method]+=1
                R=q['head'][:3,:3]
                if not np.isfinite(R).all() or abs(np.linalg.det(R)-1.)>.0002:raise ValueError('Head transform corrupt')
                if i in prev:
                    step=np.degrees(np.arccos(np.clip((np.trace(R@prev[i].T)-1.)*.5,-1.,1.)))
                    angles[i]=max(angles[i],(round(float(step),3),int(n)))
                prev[i]=R
        for i,r in rows.items():
            if sum(r.values())!=cue.length:raise ValueError('Track incomplete')
            table[i].update(r)
        shots[k]=dict(start=cue.start,end=cue.end,rows=rows)
    return table,shots,angles
def report(dest,qa=None,walk=None,occ=None,passage=None):
    out=Path(dest)
    out.mkdir(exist_ok=True,parents=True)
    media=out/'参考';media.mkdir(exist_ok=True)
    edit=Edit('extended')
    table,shots,angles=gate()
    people=[];issues=[]
    for i,actor in enumerate(ROLES,1):
        r=summary(actor)
        r['clock']={k:table[i][k] for k in METHODS}
        r['fastest_turn_deg_frame'],r['turn_frame']=angles[i]
        people.append(r)
        if r['neck_alerts']:issues.append(actor+' 颈部网格超限')
        if r['tiers']!='hero':issues.append(actor+' 需要切换到主角档')
        for tag in ('checks','groom'):
            p=EVIDENCE/(actor+'_'+tag+'.jpg')
            with Image.open(p) as im:im.verify()
            shutil.copy2(p,media/p.name)
    lap=read(EVIDENCE/'lap_audit.json')
    prop=read(EVIDENCE/'prop_motion.json')['stats']
    if prop['frames']!=Edit('inside').length or prop['after_px']>prop['before_px']:
        issues.append('手持道具轨迹需要复核')
    for i,poses in lap['performers'].items():
        for label,item in poses.items():
            if not item['passed']:issues.append(i+' '+label+' 手和腿有穿插')
    room=read(EVIDENCE/'bounce.json')
    for k,v in room['tests'].items():
        if v['before']<v['after']:issues.append('舱内固定布景第 '+k+' 镜光照偏差有回升')
    printer=read(EVIDENCE/'printer.json')
    if printer['frames']!=Edit('outside').length or printer['after']['tone_curve']>printer['before']['tone_curve']:
        issues.append('外景调色留出验证需复查')
    scene=read(EVIDENCE/'camera_survey.json')['shots']
    cameras=read(EVIDENCE/'cabin.json')['cameras']
    errors={int(k):dict(p90_px=round(r['p90_px'],2),type='exterior') for k,r in scene.items()}
    for k,r in cameras.items():
        errors[int(k)]=dict(type='cabin',p90_px=round(r['p90_px'],2) if 'p90_px' in r else None,
                            reused=r.get('copied_from'))
    timing=edit.audit()
    sound=read(EVIDENCE/'mix.json')
    if sound['samples']!=timing['audio_samples']:issues.append('声画时长不一致')
    qa=read(Path(qa)) if qa else None
    walk=read(Path(walk)) if walk else None
    if qa:
        if qa['controls']!='passed' or max(qa['switch']['max_delta'])!=0 or qa['switch']['presets']!=72:
            issues.append('机位回归')
        if not qa['audio']['verified']:issues.append('音轨校验')
        if not qa.get('captions',{}).get('pixel_equal_on_detach',False):issues.append('字幕与接管')
        if 'muted' not in qa.get('playback',{}):issues.append('缺少整段计时')
        if qa['audio']['available'] and 'silent_pcm' not in qa.get('playback',{}):issues.append('缺少设备计时')
        if qa['edit']!=timing:issues.append('剪辑版本不一致')
        for key,a in qa.get('playback',{}).items():
            if a['missed'] or a['gl_errors'] or a['unique']!=edit.length:issues.append(key+' 掉帧或图形错误')
    if walk:
        if any(r['blocked'] for r in walk['routes']):issues.append('舱内过道受阻')
        if walk['max_void']>.001 or len(walk['returns'])!=4 or not all(
            x['returned'] and x['crossed'] for x in walk['returns']):issues.append('舱内往返')
    masks=None
    if occ:
        doc=read(Path(occ))
        if doc['count']!=Edit('inside').length:issues.append('衣领复查帧数不符')
        masks=dict(width=doc['width'],frames=doc['count'],summary=doc['summary'])
    joined=None
    if passage:
        joined=read(Path(passage))
        steps=joined['junctions']
        if joined['joints']!=16 or len(joined.get('fixed_camera',[]))!=20:issues.append('跨镜头检查不完整')
        if steps['eye_cm'][0]>1. or steps['turn_deg'][0]>5. or steps['shoulder_cm'][0]>1.:
            issues.append('接续位置或转角变化过大')
        if max(x['mean'] for x in joined['fixed_camera'])>12.:issues.append('接续画面变化偏大')
    receivers={k:x['metrics'] for k,x in read(EVIDENCE/'receiver.json')['shots'].items()}
    data=dict(edit=timing,people=people,lap=lap,prop=prop,room=room,printer=printer,observations=shots,pose_guides=receivers,cameras=errors,issues=issues,
              runtime=qa,roam=walk,occlusion=masks,passage=joined)
    write_info(out/'review.json',data)
    brief=['入画 · 批处理复查','自动项异常  '+(' / '.join(issues) if issues else '未触发'), '计数顺序  '+' / '.join(LABELS)]
    for r in people:
        brief.append(r['id']+'  '+r['role']+'  '+' / '.join(map(str,r['clock'].values())))
        brief.extend(f"   #{v['n']}  {v['reason']}  {'、'.join(v['detail'])}" for v in r['review'])
    brief+=['优先检查自由视角的眼口、发际线、肩颈和手部。完整数据见 review.json。']
    (out/'先读我.txt').write_text('\n'.join(brief)+'\n','utf-8-sig')
    (out/'复查.html').write_text(page(data,edit),'utf-8')
    print(*brief,sep='\n')
    return issues
def page(d,edit):
    def tr(values,head=False):
        tag='th' if head else 'td'
        return '<tr>'+''.join(f'<{tag}>{esc(x)}</{tag}>' for x in values)+'</tr>'
    status=' / '.join(d['issues']) or '所查项目均在设定范围内'
    if not d['runtime']:status+='。本次未纳入播放器测试'
    lines=[f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>入画 · 复查台</title>
<style>
*{{box-sizing:border-box}}body{{max-width:1180px;margin:0 auto;background:#0a141a;color:#e9f2f0;font:16px/1.7 "Microsoft YaHei",sans-serif;padding:4vw}}
h1,h2,h3,p{{margin:0 0 .8em}}h1{{font-size:clamp(28px,4vw,47px);letter-spacing:.03em;line-height:1.3}}
h2{{font-size:23px;margin-top:2.4em;border-top:1px solid #2a3940;padding-top:1.6em}}a,summary,small,th{{color:#89dfcf}}
small{{font:14px/2.2 Consolas,monospace;letter-spacing:.1em}}p{{color:#b6c8cd;max-width:62em}}strong{{color:#ffc791}}
article{{display:block;background:#101f28;padding:1.45em;margin-top:18px;border-radius:9px}}
aside{{overflow-x:auto;margin-bottom:16px}}table{{border-collapse:collapse;width:100%;text-align:left;font-variant-numeric:tabular-nums}}
td,th{{padding:.58em .9em .58em 0;border-bottom:1px solid #21333b;white-space:nowrap}}img{{display:block;width:100%;margin-top:14px}}
summary{{cursor:pointer;padding:.3em 0}}summary:hover{{color:#fff}}i{{font-style:normal;color:#819ca7}}a{{text-underline-offset:.25em}}
</style><body><small>入画　 /　 35.25 s　 /　 24 fps</small>
<h1>人物与场景复查台</h1><p>{esc(status)}。这里的检测能发现部分几何和播放问题，视觉效果仍需对照原片判断。</p>''']
    qa=d['runtime']
    if qa:
        lines+=['<h2>实机放映</h2><p>'+esc(qa['gpu'])+'　'+str(qa['picture'][0])+' × '+str(qa['picture'][1])+
                '　切换前后最大像素差 '+str(max(qa['switch']['max_delta']))+'　测试机位 '+str(qa['switch']['presets'])+'</p>']
        if qa.get('playback'):
            rows=[tr(['时钟','实际帧','丢帧','舱内降采样帧','中位耗时','P95','峰值'],True)]
            for k,a in qa['playback'].items():
                q=a['render']
                rows.append(tr(['静音 PCM 设备' if k=='silent_pcm' else '静音计时器',a['unique'],len(a['missed']),a.get('reduced_1280','—')]+
                               [f'{q[j]:.2f} ms' for j in ('p50','p95','maximum')]))
            lines+=['<aside><table>'+''.join(rows)+'</table></aside><p>使用本机隐藏窗口实测。统计含交换缓冲和等待显卡返回，音频设备测试只送静音样本。显卡繁忙时只调整运动中舱内的内部渲染宽度，暂停后恢复。</p>']
    if d['roam']:
        w=d['roam']
        lines.append(f'<p>舱内 {w["frames"]} 个视角抽查，单帧最大空白占比 {w["max_void"]*100:.4f}%。完成 {sum(x["returned"] and x["crossed"] for x in w["returns"])} 次门间往返。未穷举全部路线。</p>')
    lines+=['<h2>四条人物轨道</h2><p>每位乘员在舱内持续 344 帧，包括画面外的活动。按帧统计面部姿态的依据。耳机辅助只约束头部，表情仍需补演。选取的紧要帧来自较长的角色素材库，可能落在剪辑之外。</p>']
    rows=[tr(['人物']+LABELS+['颈部报警'],True)]
    for r in d['people']:rows.append(tr([r['role']]+list(r['clock'].values())+[r['neck_alerts']]))
    lines+=['<aside><table>'+''.join(rows)+'</table></aside>',
        '<p>直接定位和引导点都可能有误差。光流从相邻帧估计移动，镜间衔接连接已知姿态，补演使用预先制作的动作。颈部报警检查独立人物库的连续网格，不能排除换场后的碰撞。</p>']
    for r in d['people']:
        fid=r['id'];hdr=f'<article><small>{fid.upper()}　·　{r["groom"]}　/　{r["tint"]}</small><h3>{esc(r["role"])}</h3>'
        lines+=[hdr,
           f'<p>独立素材共 {r["library_frames"]} 帧，扫描 {r["views"]} 个视角，另查 {r["hair_views"]} 个发型角度。{r["shape_samples"]} 个留出样本中，定位点平均重投影偏差 {r["reprojection"]["mean_px"]:.2f} 个裁剪图像素。</p>']
        if 'test' in r['traces']:
            q=r['traces']['test']
            value=f"{q['mean_px']:.1f}" if q['mean_px'] is not None else '未知'
            lines.append(f'<p>发型轮廓复查取自宽 332 像素的独立头部图。留出帧共标 {q["count"]} 处，缺失 {q["missing"]} 处，测得的上下边缘平均绝对偏差 {value} 像素。优先回看 <i>#{q["worst_frame"]}</i>。这些点只衡量局部轮廓，卷发和碎发边缘有读数误差。</p>')
        for row in r['review']:
            p=edit.locate(row['n'])
            stamp='片外' if p is None else f'{p/24:.2f} s'
            lines+=[f'<div><strong>{stamp}</strong>　<i>#{row["n"]}</i>　{esc(row["reason"])}　{esc("、".join(row["detail"]))}</div>']
        for tag,title in [('checks','定位、眼口与局部色差'),('groom','发型轮廓与两侧鬓角')]:
            url=f'参考/{fid}_{tag}.jpg'
            lines.append(f'<details><summary>{title}</summary><a href="{url}"><img loading="lazy" alt="{title}" src="{url}"></a></details>')
        lines.append('</article>')
    if d.get('occlusion'):
        m=d['occlusion']
        lines+=[f'<h2>脸部与衣领</h2><p>按原机位渲染全部 {m["frames"]} 帧，宽 {m["width"]} 像素。对比外套出现前后的可见区域。下表显示每位乘员自身服装遮住该部位的最高比例和对应帧号。少于 9 个可见像素时跳过。自然低头也会被衣领挡住，此项只提示复查，不能证明发生穿模。</p>']
        rows=[tr(['人物','面部','眼睛','口腔','耳机'],True)]
        for i,r in enumerate(d['people'],1):
            items=m['summary'].get(str(i),{})
            def stat(key):
                if key not in items:return '未采到'
                q=items[key]
                return f'{q["maximum"]:.1f}% · #{q["frame"]}' if q['maximum']>0 else '0%'
            rows.append(tr([r['role']]+[stat(key) for key in ('face','eyes','mouth','headset')]))
        lines+=['<aside><table>'+''.join(rows)+'</table></aside>']
    if d.get('prop'):
        p=d['prop']
        rows=[tr(['座位','取样帧数','最近时刻','手部最深穿入','超过 2.5 毫米的最大顶点比例'],True)]
        for seat,gestures in d['lap']['performers'].items():
            r=min(gestures.values(),key=lambda a:a['min_cm'])
            peak=max(g['below_quarter_cm_percent'] for g in gestures.values())
            rows.append(tr([seat,sum(g['frames'] for g in gestures.values()),r['source'],f"{max(0.,-r['min_cm'])*10.:.2f} mm",str(peak)+'%']))
        lines+=['<h2>手和道具</h2><p>手指与裤腿按上表面的竖直距离抽查。手套、约束杆、花束和手指之间的接触仍需转到侧面观察。</p>',
                '<aside><table>'+''.join(rows)+'</table></aside>',
                f'<p>花束沿握持方向校准。在未参与轨迹拟合的 {p["held"]} 帧，花束红色上沿的估计位置平均偏差由 {p["before_px"]:.1f} 降为 {p["after_px"]:.1f} 像素。取自 1920 × 692 的有效画幅。遮挡、字幕和景深会影响这一结果。</p>']
    if d.get('passage'):
        r=d['passage']
        lines+=['<h2>留在原地看切镜</h2><p>第 42 到 46 镜是连续的 215 帧。把机位固定，分别检查四位乘员和整排座位在四次切镜前后的变化。第 39 镜与第 42 镜之间存在剪辑跳时，未纳入接续。每组左右各一帧。位置是模型坐标，无法据此判断它与真人有多像。</p>']
        rows=[tr(['两帧间的变化','最大值','切入帧','座位'],True)]
        for key,label,unit in [('eye_cm','双眼之间的参考点',' cm'),('shoulder_cm','上身参考点',' cm'),('turn_deg','头部转角','°')]:
            v,n,i=r['junctions'][key]
            rows.append(tr([label,f'{v:.2f}'+unit,n,i]))
        lines+=['<aside><table>'+''.join(rows)+'</table></aside>',
            '<p>试验预警线为一步 1 厘米、5 度。图中下方两项是 RGB 通道的平均绝对差和第 95 百分位，取值范围 0 到 255。提取画面时每一对都锁定相机的位置、朝向和对焦距离。</p>',
            '<details><summary>打开四组接续图</summary><a href="passage.jpg"><img src="passage.jpg" loading="lazy" alt="固定机位的跨镜头检查"></a></details>']
    if d.get('room'):
        wall=d['room']
        rows=[tr(['镜头','未参与灯光拟合的帧','校准前','校准后'],True)]
        for k,r in wall['tests'].items():
            rows.append(tr([k,' · '.join(str(q[0]) for q in r['checks']),f"{r['before']:.1f}",f"{r['after']:.1f}"]))
        lines+=['<h2>固定布景的光照</h2><p>对相同机位、同一套几何关闭和开启舱内间接光校准。这里单独比较舱壁、设备、储物柜等静态表面，避开人物、字幕、动态舷窗与发光面板。RGB 通道平均绝对差越低越好。取值为 0 到 255。</p>',
                '<aside><table>'+''.join(rows)+'</table></aside>',
                f'<p>独立检查按宽 {wall["width"]} 像素取样。这只测量局部色差。避免出现重影和把光斑误作结构，还需要移到新机位查看。</p>']
    if 'printer' in d:
        book=d['printer']
        rows=[tr(['镜头','验证帧','平均色差 · 前','平均色差 · 后','亮度分布差 · 前','亮度分布差 · 后'],True)]
        for k,x in book['shots'].items():
            b=x['before'];a=x['after']
            rows.append(tr([k,x['withheld'],b['rgb_mean'],a['rgb_mean'],b['tone_curve'],a['tone_curve']]))
        lines+=[f'<h2>外景曝光</h2><p>每镜从第 0 帧起，偶数帧用于拟合，另取 {book["withheld"]} 帧重新渲染对比。平均色差用整幅取样区域的 RGB 三通道均值与片源之差的绝对值求平均。亮度分布对比 33 个分位点，范围 0 到 255，偏差越小越好。这里不衡量轮廓或纹理的准确度。</p>',
                '<aside><table>'+''.join(rows)+'</table></aside>']
    lines+=['<h2>剪辑与机位</h2><p>误差来自参与相机标定的人工参照点。P90 表示九成参照点的偏差不超过表内数值。不同镜头取点和难度不同，不能换算成还原百分比。</p>']
    rows=[tr(['镜头','内容','成片起点','源帧（含）','帧数','P90'],True)]
    for cue in edit.rails:
        s=d['cameras'][cue.shot]
        score=f"{s['p90_px']:.1f} px" if s['p90_px'] is not None else f"沿用第 {s['reused']} 镜"
        rows.append(tr([f'{cue.shot:02}',cue.title,f'{cue.at/24:.2f} s',f'{cue.start} – {cue.end-1}',cue.length,score]))
    lines+=['<aside><table>'+''.join(rows)+'</table></aside>',
        '<p>另有两组近侧背影使用耳机面板拟合。下列数值只统计参与拟合的面板中心，在处理相邻镜头的动作接续前测量。</p>']
    for k,r in d['pose_guides'].items():
        lines.append(f'<div>第 {k} 镜　跟踪 {r["detected"]}/{r["frames"]} 帧　中位偏差由 {r["median_px_before"]} 降至 {r["median_px"]} px</div>')
    return ''.join(lines)+'<p><a href="review.json">查看完整数据</a></p></body></html>'
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--test',type=Path)
    parser.add_argument('--walk',type=Path)
    parser.add_argument('--occlusion',type=Path)
    parser.add_argument('--passage',type=Path)
    args=parser.parse_args()
    if report(args.output,args.test,args.walk,args.occlusion,args.passage):sys.exit(2)
