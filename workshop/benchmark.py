"""Replay a fixed camera route through an invisible Win32 client.

Identical 24 Hz source times, one spatial sample, overlay on, no sound or
video decoding. Includes a real swap and glFinish for each measured frame.
This measures completed-frame throughput, not monitor refresh or playback.
"""
from argparse import ArgumentParser
import ctypes
from ctypes import wintypes as wt
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np
import premiere
import sweep
import viewer as v

CASES=(
    ("ascent",1168.5,7,48),
    ("outside",1677.25,3,48),
    ("inside",1677.25,4,48),
    ("evac",1292.,10,48),
    ("orbit",1678.25,3,70),
)

def resize(w,h):
    get_outer=v.api("GetWindowRect",v.I,v.P,v.P)
    is_visible=v.api("IsWindowVisible",v.I,v.P)
    client=wt.RECT()
    whole=wt.RECT()
    assert not is_visible(v.HW)
    for _ in range(3):
        assert v.API.GetClientRect(v.HW,ctypes.byref(client))
        if (client.right,client.bottom)==(w,h):break
        assert get_outer(v.HW,ctypes.byref(whole))
        x=w+whole.right-whole.left-client.right
        y=h+whole.bottom-whole.top-client.bottom
        assert v.API.SetWindowPos(v.HW,0,0,0,x,y,0x16)
    assert not is_visible(v.HW)
    assert (client.right,client.bottom)==(w,h),(client.right,client.bottom)

def measure(stage,screen,case):
    name,start,mode,n=case
    state=v.Controls()
    state.seek(start);state.setmode(mode)
    state.paused=name=="orbit";state.visible=True;state.toast=""
    stage.quality=1.
    stage.lens_distance=None;stage.trajectory=None
    stage.shutter=0. if state.paused else 1.

    def render(i):
        if name=="orbit":
            state.mode=0
            state.t,state.cam=premiere.sample(i/24.,start,n,-1)
        else:
            state.seek(start+i/24.)
        stage.free=state.view()
        screen.show(stage.render(state.t,1),state,stage.w,stage.h)
        v.g.Finish()

    for i in (0,10,20,25,28,34,39,41):render(i)
    elapsed=[]
    for i in range(n):
        begin=perf_counter()
        render(i)
        elapsed.append((perf_counter()-begin)*1000.)
    assert not v.g.GetError()
    print(name,n,"frames",round(1000/mean(elapsed),2),"fps",flush=True)
    return dict(case=name,start=start,mode=mode,ms=elapsed)

def run(width,rounds):
    h=width*9//16
    stage=v.Stage(width,h);stage.display=True
    if Path("meshbank.py").is_file():
        import meshbank
        meshbank.prepare(stage)
    screen=v.Screen(width,h)
    resize(width,h)
    records=[]
    for i in range(rounds):
        sequence=CASES if i%2==0 else CASES[::-1]
        records.append([measure(stage,screen,case) for case in sequence])
    result=dict(width=width,height=h,scene=sweep.fingerprint(),
                gpu=v.g.GetString(0x1F01).decode(),driver=v.g.GetString(0x1F02).decode(),
                rounds=records,summary={})
    for name,_,_,_ in CASES:
        timings=[t for order in records for item in order if item["case"]==name for t in item["ms"]]
        result["summary"][name]=dict(frames=len(timings),fps=round(1000/mean(timings),2),
                                     ms=round(mean(timings),3),p95ms=round(float(np.percentile(timings,95)),3))
    print(json.dumps(result["summary"],indent=2),flush=True)
    return result

if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--width",type=int,choices=(1280,1600,1920,2560),default=1920)
    parser.add_argument("--rounds",type=int,choices=range(1,11),default=3)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    data=run(args.width,args.rounds)
    if args.output:
        args.output.write_text(json.dumps(data,indent=2),encoding="utf-8")
