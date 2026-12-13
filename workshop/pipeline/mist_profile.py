"""Periodic cellular field for the curved surface of a small roll of steam.
Generated offline in metric coordinates with no photographic occupancy.
"""
import numpy as np
from scipy.spatial import cKDTree
from yard import PATH
def build(size=96):
    rng=np.random.default_rng(7327)
    z,y,x=np.indices((size,)*3,dtype='f')
    points=np.stack([x,y,z],axis=-1)/size
    field=np.zeros((size,)*3,'f')
    for groups,weight in [(7,.681),(14,.233),(28,.086)]:
        # Jitter one centre per lattice cell before identifying the nearest
        # bubble. A periodic tree gives a seamless tile under advection.
        lattice=np.indices((groups,)*3,dtype='f').reshape(3,-1).T
        centres=(lattice+rng.uniform(.0,1.,lattice.shape))/groups
        tree=cKDTree(centres,boxsize=1.)
        dist=tree.query(points,workers=3)[0]*groups
        field+=weight*np.sqrt(np.maximum(0.,1.-(dist/.881)**2))
    volume=np.rint((field-.32)*362).clip(0,255).astype('u1')
    out=PATH/'rolls.npz'
    PATH.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(out,rolls=volume)
    print('small eddies',volume.shape,'mean/rms',volume.mean().round(3),volume.std().round(3))
if __name__=='__main__':build()
