"""The local screening cut, in integer source-frame coordinates.

All previews, motion, camera rails and the PCM mixer consult this list.
A shot excludes its upper end. The cut does not interpolate between shots.
"""
from pathlib import Path
from bisect import bisect_right
from dataclasses import dataclass
import math,json
ROOT=Path(__file__).resolve().parent
FPS=24
RATE=48000
GATE=(1920,692)
SHOTS=json.loads((ROOT/'shots.json').read_text('utf-8-sig'))
EXTERIORS={8:'缆下仰望',10:'07 号舱升空',12:'近看尾流',14:'冲向云层',15:'02 号舱待发',28:'离开地面'}
CABIN={39:'三人同框',42:'回头',43:'应答',44:'低头',45:'指向窗外',46:'听见回应'}
TITLES=EXTERIORS|CABIN
EDITIONS={'core':(10,39,42,43,44,45,46),
          'extended':(*EXTERIORS,*CABIN),
          'outside':tuple(EXTERIORS),'inside':tuple(CABIN)}
@dataclass(frozen=True)
class Cue:
    shot:int
    start:int
    end:int
    at:int
    title:str
    @property
    def stage(self):return 'exterior' if self.shot in EXTERIORS else 'cabin'
    @property
    def length(self):return self.end-self.start
    @property
    def until(self):return self.at+self.length
    def inside(self,n):return self.at<=n<self.until
    def source(self,n):return self.start+max(0.,min(n-self.at,self.length-1.))
class Edit:
    def __init__(self,edition='core'):
        self.name=edition
        self.shots=EDITIONS[edition]
        self.length=0
        self.rails=[]
        self.by_shot={}
        for k in self.shots:
            s=SHOTS[k]
            cue=Cue(k,s['frame'],s['end'],self.length,TITLES[k])
            if cue.length<=0 or (self.rails and cue.start<self.rails[-1].end):raise ValueError('bad edit')
            self.rails.append(cue)
            self.by_shot[k]=cue
            self.length+=cue.length
        self.entries=[x.at for x in self.rails]
    def cue(self,n):
        if not math.isfinite(n) or n<0 or n>=self.length:raise IndexError(n)
        return self.rails[bisect_right(self.entries,n)-1]
    def sample(self,n):
        c=self.cue(n)
        return c,c.source(n)
    def locate(self,n):
        for c in self.rails:
            if c.start<=n<c.end:return n-c.start+c.at
        return None
    def cuts(self):
        # Adjacent source intervals are treated as one audio region.
        seq=[]
        for c in self.rails:
            if seq and seq[-1][1]==c.start:seq[-1][1]=c.end
            else:seq.append([c.start,c.end])
        return seq
    def audit(self):
        samples=[self.sample(x) for x in range(self.length)]
        assert len({p for _,p in samples})==self.length
        for j,(c,v) in enumerate(samples):
            assert self.locate(v)==j
            assert c.start<=v<c.end
            assert self.cue(j+.99)==c and self.sample(j+.99)[1]<c.end
        assert sum(b-a for a,b in self.cuts())==self.length
        return {'edition':self.name,'shots':list(self.shots),'frames':self.length,'seconds':self.length/FPS,'clock_hz':FPS,
                'audio_samples':self.length*RATE//FPS,'regions':self.cuts()}
if __name__=='__main__':
    for version in EDITIONS:
        proof=Edit(version).audit()
        if version=='core':assert proof['frames']==426
        if version=='extended':assert proof['frames']==846
        print(proof)
