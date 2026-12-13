"""Bounded CPU lookahead for the in-engine 24 Hz performance.

Only decoded *local* face maps and vertex deformations are scheduled.
All cameras, depth, shadows, shading, resolve and GL calls stay live.
A seek can drop queued work but never changes what is drawn.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import OrderedDict
import numpy as np
from cutlist import Edit

class Preparation:
    def __init__(self,scene,ahead=6):
        self.ahead=ahead
        self.cap=(ahead+9)*12
        self.requests=OrderedDict()
        self.pool=ThreadPoolExecutor(max_workers=3,thread_name_prefix='vertex')
        self.flow=flow=scene.flow
        self.actors=scene.cast
        self.edit=Edit('inside')
        self.chart={}
        self.last=None
        for a in self.actors.values():
            a.rig.reader=self.blend
            a.skin.reader=self.tile
            if a.skin.lids:a.skin.lids.reader=self.tile
        for cue in self.edit.rails:
            for n in range(cue.start,cue.end):
                flow.frame(cue.shot,n)
                self.chart[n]=dict(marks=flow.marks,camera=flow.camera,pivot=flow.pivot,
                                primary=flow.primary,axes=flow.axes,n=n,k=cue.shot)
        scene.blocking=self
        self.sample(39,self.edit.rails[0].start)
    def close(self):
        self.pool.shutdown(cancel_futures=True)
        self.requests.clear()
    def request(self,key,fn,arg):
        q=self.requests
        if key in q:q.move_to_end(key)
        else:
            q[key]=self.pool.submit(fn,arg)
            while len(q)>self.cap:q.popitem(last=False)[1].cancel()
    def plan(self,idx):
        if idx>=self.edit.length:return
        n=int(self.edit.sample(idx)[1])
        pose=self.chart[n]
        for i,q in pose['marks'].items():
            a=self.actors[i]
            v=np.asarray(q['morph'],'f')
            self.request((a.rig,v.tobytes()),a.rig.deform,v)
            samples=(int(q['source']),) if 'surface' not in q else q['surface'][:2]
            for t in samples:
                for tex in (a.skin,a.skin.lids):
                    if tex and t in tex.rows:self.request((tex,t),tex.decode,t)
    def tile(self,tex,n):
        d=self.requests.get((tex,n))
        return d.result() if d is not None else tex.decode(n)
    def blend(self,rig,v):
        d=self.requests.get((rig,v.tobytes()))
        return d.result() if d is not None else rig.deform(v)
    def sample(self,k,n):
        idx=self.edit.locate(int(n))
        if idx is None:raise IndexError(n)
        row=self.chart[int(n)]
        if row['k']!=k:raise ValueError((k,n))
        if n!=int(n):self.flow.frame(k,n)
        else:self.flow.__dict__.update(row)
        if idx!=self.last:
            if self.last is not None and self.last<idx<=self.last+self.ahead:
                start=self.last+self.ahead+1
            else:
                # Preserve completed items for short backward jogs.
                for item,f in list(self.requests.items()):
                    if f.cancel():del self.requests[item]
                start=idx
            for p in range(start,idx+self.ahead+1):self.plan(p)
            self.last=idx
