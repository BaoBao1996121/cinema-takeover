"""Assemble release files, excluding local film, extracted reference comparisons, and test scratch."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json,hashlib,shutil,os
src=Path(__file__).resolve().parent;parent=src.parent
dest=src/'outputs'/'Ruhua'
if dest.resolve()==src.resolve():raise SystemExit('Use a separate working directory to build the release.')
dest.mkdir(exist_ok=True)
files=sorted(p for p in src.iterdir() if p.is_file() and p.name!='SHA256SUMS.txt' and (p.suffix in ('.glsl','.frag','.vert','.py','.cmd','.txt','.md','.json','.csv') or p.name in ('panels.png','chapters.jpg','models.npz')))
picked=set(x.name for x in files)
assert {'meshbank.py','Ascent.cmd','navigationcheck.py','pilotcheck.py','benchmark.py','rig.py','visibility.py','cockpit.py','streaks.py','streaks.glsl','project_streaks.glsl','Cinema.cmd','premiere.py','premierecheck.py','exposurecheck.py','groundmotion.py','radiance.glsl','radiance.py','sweep.py','screening.py','flightdeck.py','canopy.glsl','hull_break.py','baycraft.py','deckcheck.py','viewer.py','Ultra.cmd','lenscheck.py','tracking.py','car_hardware.py','craft_skin.py','crew_control.py','fallout.py','port_detail.py','spine.py','storm.glsl','suits.py','tracktest.py','local_goal.py','spatial_audio.py','airfall.py','status_screen.py','wall_detail.py','rupture.py','GOAL.md','README.md','Start.cmd','Tour.cmd','Eco.cmd','scan.json','coverage.csv','shots.json','panels.png','chapters.jpg','photo.py','focus.py','surface.frag','live.vert','video.json','score.py'}<=picked
hashes={}
for p in files:
    target=dest/p.name
    shutil.copyfile(p,target)
    hashes[p.name]=hashlib.sha256(target.read_bytes()).hexdigest()
checks=dest/'SHA256SUMS.txt'
checks.write_text(''.join(f'{s}  {f}\n' for f,s in hashes.items()),encoding='utf-8')
z=dest.with_suffix('.zip')
with ZipFile(z,'w',compression=ZIP_DEFLATED,compresslevel=8) as out:
    for name in [*hashes,checks.name]:out.write(dest/name,dest.name+'/'+name)
with ZipFile(z) as inp:
    assert inp.testzip() is None
    for name,v in hashes.items():
        assert hashlib.sha256(inp.read(dest.name+'/'+name)).hexdigest()==v
print(len(files)+1,'files',z.stat().st_size,'bytes, verified',hashlib.sha256(z.read_bytes()).hexdigest())
