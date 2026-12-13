"""Declarative actor inputs. No detection framework or renderer at import time."""
from pathlib import Path
import os,json,re,math
from proof import BASE,CACHE
PROFILES=Path(__file__).resolve().parent/'profiles'
CAPTURE_HOME=Path(os.getenv('RUHUA_FACE',CACHE/'face'))
SHOTS=json.loads((BASE/'shots.json').read_text('utf-8-sig'))
def validate(d,actor):
    def require(cond,msg):
        if not cond:raise ValueError(actor+': '+msg)
    require(d['id']==actor and d['schema']==1,'profile name or version')
    cases={}
    for lo,hi,x,y,w in d['windows']:
        require(all(type(n)==int for n in (lo,hi,x,y,w)),'integral source clock and filmstrip windows required')
        require(0<=lo<hi and hi-lo<=7200 and w>8 and w<=173 and w/2<=x<=480.-w/2 and 0<=y<=173,'invalid window')
        for n in range(lo,hi):
            require(n not in cases,'overlapping windows')
            cases[n]=(x,y,w)
    train=set(d['train']);hold=set(d['test']);view=set(d['appearance']['views'])
    require(len(train)>=4 and len(hold)>=2,'insufficient observations')
    require(len(train)==len(d['train']) and len(hold)==len(d['test']),'duplicate sample')
    require(not train&hold,'training and evaluation overlap')
    for kind in ('neutral','ear'):
        if kind in d['appearance']:require(d['appearance'][kind] in view,kind+' observation not in approved views')
    require(view<=train and view,'appearance source outside the training split')
    require(train|hold<=cases.keys(),'missing sample window')
    require(d['appearance']['cut'] in ('short-part','crop','coils'),'unsupported hair groom')
    for key,value in d['tracks'].items():
        k=int(key)
        require(0<=k<len(SHOTS),'no such shot')
        lo,hi=SHOTS[k]['frame'],SHOTS[k]['end']
        require(lo<=value['anchor']<hi,'camera anchor outside take')
        require(all(cases.get(n)==cases.get(lo) for n in range(lo,hi)) and lo in cases,'moving or incomplete window in '+key)
        require(len(value['review'])==3 and value['review'][2]>0,'invalid display crop')
        require(sum(k in value for k in ('angles','seat','fixed'))==1,'select one camera strategy')
        if 'angles' in value:
            require(len(value['angles'])==3 and value['distance']>25,'invalid camera guess')
            require(value['anchor'] in train,'camera calibration must use a training sample')
    return cases
def read(actor):
    if not re.fullmatch(r'[a-z][a-z0-9_]{1,47}',actor):raise ValueError('malformed actor ID')
    d=json.loads((PROFILES/(actor+'.json')).read_text('utf-8-sig'))
    return d,validate(d,actor)
ACTOR=os.getenv('RUHUA_CAST','crew01')
PROFILE,CASES=read(ACTOR)
STUDIO=CAPTURE_HOME if ACTOR=='crew01' else CAPTURE_HOME/'people'/ACTOR
ART=STUDIO/'stage'
ASSETS=BASE/'asset'/ACTOR
TRACKS={int(k):value for k,value in PROFILE['tracks'].items()}
TRAIN=PROFILE['train']
TEST=PROFILE['test']
LOOK=PROFILE['appearance']
def evidence(topic):return BASE/'evidence'/(ACTOR+'_'+topic+'.json')
def clock(k):return (SHOTS[int(k)]['frame'],SHOTS[int(k)]['end'])
