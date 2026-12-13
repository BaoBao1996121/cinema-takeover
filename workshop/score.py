"""Original stereo score for cut.REEL.

The arrangement follows edit times. Diegetic events use their projected source
time instead, so a half-speed replay can land on a separate beat. No samples,
film sound, software synthesisers or assets are required.
"""
import math
from functools import lru_cache
from pathlib import Path
import wave
import numpy as np

SR = 48000
TAU = 2 * math.pi
SIZE = 8192


def _ramp(x):
    u = np.clip(x, 0., 1.)
    return u*u*(3.-2.*u)


def _clock(duration):
    return np.arange(round(SR*duration), dtype=np.float32) / SR


def _env(t, length, attack, release):
    return _ramp(t/attack) * _ramp((length-t)/release)


def _hz(note):
    return 440.*2.**((note-69)/12.)


@lru_cache(None)
def _table(section, note, strong):
    """A periodic single-voice waveform with pitch-dependent resonances."""
    f = _hz(note)
    n = np.arange(1, min(80, int(9600./f)+1))
    hz = f*n
    if section == 'bow':
        peaks = ((470, 143, 1.5), (745, 179, 1.), (1350, 365, 1.8), (2770, 510, 2.1))
        slope, cutoff = 1.24, 4550 if strong else 1150
    elif section == 'horn':
        peaks = ((405, 152, 1.8), (820, 257, 1.2), (1270, 430, 1.3))
        slope, cutoff = (1.05, 2470) if strong else (1.42, 730)
    else:
        peaks = ((384, 71, 3.), (917, 103, 4.9), (2120, 137, 2.), (3180, 161, 1.))
        slope, cutoff = 1.43, 3320 if strong else 1450
    profile = .89 + sum(a*np.exp(-.5*((hz-c)/w)**2) for c,w,a in peaks)
    gain = profile * n**-slope * np.exp(-(hz/cutoff)**2)
    spectrum = np.zeros(SIZE//2+1, dtype=complex)
    spectrum[n] = gain*np.exp(1j*(n*.89 + 1.23*np.sin(n*n*.971)))
    y = np.fft.irfft(spectrum)
    return (y / np.sqrt(np.mean(y*y))).astype('f')


class Score:
    def __init__(self, duration):
        self.duration = duration
        self.rng = np.random.default_rng(82641)
        self.mix = np.zeros((round(SR*duration), 2), dtype='f')
        self.room = np.zeros_like(self.mix)

    def put(self, start, y, level, pan=0., send=.25):
        i = round(start*SR)
        a, b = max(i, 0), min(i+len(y), len(self.mix))
        if a >= b:
            return
        audio = y[a-i:b-i] * level
        for channel, sign in ((0,-1.), (1,1.)):
            z = audio*np.sqrt(1.+sign*pan, dtype='f')
            self.mix[a:b,channel] += z
            if send:
                self.room[a:b,channel] += z*send

    def air(self, n, lo, hi):
        # Phase-randomised, gently band-limited noise. Round to a smooth FFT size.
        size = 1 << max(8, n-1).bit_length()
        f = np.fft.rfftfreq(size, 1./SR)
        transfer = _ramp((f-.62*lo)/(.63*lo)) * np.exp(-(f/hi)**2)
        z = np.fft.irfft(transfer*np.exp(1j*self.rng.uniform(-math.pi, math.pi, len(f))))[:n]
        return (z/(z.std()+1e-10)).astype('f')

    def section(self, name, start, dur, notes, level, attack, release, pan=0., swell=.48, players=4):
        t = _clock(dur)
        body = _env(t,dur,attack,release)
        expression = (1.-swell) + swell*_ramp(t/(dur*.79))
        amp = body*expression
        rand = self.rng.uniform
        for j, note in enumerate(notes):
            f = _hz(note)
            soft = _table(name,note,False)
            bright = _table(name,note,True)-soft
            centre = pan + (.21*(-1)**j if len(notes)>1 else 0.)
            lift = amp**1.4
            for k in range(players):
                place = (k+.5)*2./players - 1.
                vib = np.sin(t*TAU*rand(4.27,5.36) + rand(0,TAU))
                wander = np.sin(t*TAU*rand(.18,.34) + rand(0,TAU))
                # Phase modulation remains subtle even in the upper divisi.
                rate = f*(1.+.0031*place+rand(-.00062,.00062))
                cursor = t*rate + rand(0.,1.) + .08*wander
                cursor += (.00053 if name=='bow' else .00021)*f*vib*body
                idx = (cursor*SIZE).astype(np.int32) & (SIZE-1)
                y = (soft[idx] + bright[idx]*lift)*amp*(.98+.1*wander)
                self.put(start+rand(-.012,.012), y,
                         level/math.sqrt(players*len(notes)),
                         np.clip(centre+.45*place, -.91,.91), .53 if name=='vowel' else .42)

    def foundation(self, at, dur, pitch, level):
        t = _clock(dur)
        p = t*(TAU*_hz(pitch))
        y = np.sin(p) + .28*np.sin(2.*p+.1) + .09*np.sin(3.*p)
        self.put(at, y*_env(t,dur,.22,min(1.,dur*.31)), level, send=.045)

    def drum(self, at, level, note, length, pan=0., crash=False):
        t = _clock(length)
        f = _hz(note)
        phase = TAU*(f*t + 1.61*(1.-np.exp(-t*35.)) + .23*(1.-np.exp(-t*148.)))
        y = np.sin(phase) + .46*np.sin(phase*1.991+.09) + .22*np.sin(phase*2.79)
        y *= np.exp(-t*4.2/length)
        y += self.air(len(t),64,283)*np.exp(-t*11./length)*.35
        y += self.air(len(t),380,2420)*np.exp(-t*37.)*(.42 if crash else .13)
        self.put(at, y*_env(t,length,.0025,.13), level*1.29, pan, .34)
        if not crash:
            return
        for side in (-1.,1.):
            tails = .48*self.air(len(t),34,135)*np.exp(-t*3.25/length)
            tails += .27*self.air(len(t),182,788)*np.exp(-t*4.9/length)
            tails += .17*self.air(len(t),990,6010)*np.exp(-6.*t)
            self.put(at+.017+side*.012, tails*_env(t,length,.008,.32), level*1.22, side*.74,.38)
        for offset, freq, gain in [(.028,306.,.107),(.079,137.,.21),(.117,513.,.068),(.202,217.,.09)]:
            z = np.sin(t*(TAU*freq))*np.exp(-t*6.3)
            z += self.air(len(t),235,3450)*np.exp(-t*38.)*.91
            self.put(at+offset,z*_env(t,length,.003,.14),gain*level,self.rng.uniform(-.75,.75),.36)

    def wind(self, at, dur, level, side=1., reverse=False):
        t = _clock(dur)
        u = t/dur
        env = _env(t,dur,dur*.13,dur*.16)
        env *= (_ramp(u)*u if reverse else np.exp(-((u-.51)*4.91)**2))
        y = self.air(len(t),41,191)*.8 + .49*self.air(len(t),176,764)
        y += .22*self.air(len(t),680,4100)
        self.put(at,y*env,level, side*(2.*_ramp(u)-1.)*.84,.19)

    def settle(self, at, dur):
        # Leave barely audible air and the fifth of the last chord under stillness.
        t = _clock(dur)
        env = _env(t,dur,.59,.74)
        for side in (-1.,1.):
            air = self.air(len(t),91,286)
            chord = np.sin(t*TAU*(146.83+side*.132))
            chord += .47*np.sin(t*TAU*(220.+side*.054))
            self.put(at, (.55*air+chord)*env,.0024,side*.78,0.)

    def hall(self):
        # Staggered early reflections and a damped, diffuse stereo late field.
        for dur, level in [(.042,.167),(.081,.121),(.143,.075)]:
            gap = round(SR*dur)
            self.mix[gap:] += level*self.room[:-gap,::-1]
        t = _clock(2.52)
        block = 131072
        for ch in (0,1):
            response = (self.air(len(t),127,1360)*np.exp(-t*2.63) +
                        .52*self.air(len(t),800,5850)*np.exp(-t*4.42))
            response *= _ramp((t-.039)/.114)*_ramp((2.52-t)/.37)
            impulse = np.fft.rfft(response/np.linalg.norm(response),block*2)
            for k in range(0,len(self.mix),block):
                dry = self.room[k:k+block,ch] + .13*self.room[k:k+block,1-ch]
                wet = np.fft.irfft(np.fft.rfft(dry,block*2)*impulse)
                n = min(len(wet),len(self.mix)-k)
                self.mix[k:k+n,ch] += .315*wet[:n]

    def finish(self, pause, resume):
        self.hall()
        t = _clock(self.duration)
        gate = 1.-_ramp((t-pause+.051)/.051)*_ramp((resume+.094-t)/.094)
        self.mix *= gate[:,None]
        self.settle(pause,resume-pause)
        self.mix *= _env(t,self.duration,.19,1.49)[:,None]
        # Gentle linked soft ceiling leaves room for the AAC encode.
        x = np.tanh(self.mix*.493)*.87
        if not np.isfinite(x).all():
            raise ValueError('Invalid sample in score')
        return np.rint(x*32767.).astype('<i2')


def _compose(reel):
    # Cue boundaries measured in real playback seconds, not movie seconds.
    marks = np.cumsum([0.]+[p[0] for p in reel]).tolist()
    (harbor, quay, lift, shore, fleet, rise, danger, nine, pause, resume,
     replay, bay, chase, ring, coast, end) = marks

    def event(shot, movie_second):
        _, first, speed, _ = reel[shot]
        return marks[shot] + (movie_second-first)/speed

    s = Score(end)
    chord = s.section
    drum = s.drum
    wind = s.wind
    # D minor, suspended ninth. The same four-note call returns in the coda.
    harmonies = [
        (harbor,quay,26,(38,45,52,53,57),.097),
        (quay,lift,22,(41,46,50,53,57),.118),
        (lift,shore,31,(38,43,46,50,57),.140),
        (shore,fleet,24,(36,43,48,52,55),.109),
        (fleet,rise,26,(38,45,50,53,64),.151),
        (rise,danger,22,(41,46,50,53,60),.149),
        (danger,nine,31,(38,43,50,55,58),.157),
        (nine,pause,33,(40,45,50,55,57),.177),
        (resume,replay,26,(38,45,50,52,57),.089),
        (replay,bay,22,(41,46,50,53,60),.137),
        (bay,chase,31,(38,43,46,50,53),.088),
        (chase,ring,24,(36,43,48,52,55),.148),
        (ring,ring+3.4,22,(41,46,50,53,57),.176),
        (ring+3.4,coast,24,(36,43,48,52,62),.181),
        (coast,end,26,(38,45,50,52,57),.114)]
    for at, finish, root, notes, level in harmonies:
        d = finish-at
        shift = .51 if at!=resume else 0.
        s.foundation(at-.06,d+.53,root,level*.92)
        chord('bow', at-shift, d+shift+.77,notes,level,.84,1.11, -.09, .39)
        chord('horn',at+.21,d+.45,notes[:3],level*.83,1.32,.79,.079,.72,3)
    # Sustained upper divisi, with the first call passed between desks.
    calls = [(harbor+.33,3.43,57,.044),(quay-.68,2.09,62,.057),
             (quay+1.01,1.42,64,.057),(quay+2.05,2.17,65,.069),
             (lift+.68,3.64,62,.055),(shore-.56,2.98,60,.062),
             (fleet-.31,2.08,57,.058),(fleet+1.3,2.37,62,.067),
             (rise-.87,1.39,64,.056),(rise+.22,2.74,65,.079),
             (danger-.88,2.62,62,.075),(nine-.97,3.88,64,.085),
             (resume+.2,2.84,57,.043),(replay-.57,3.13,62,.068),
             (bay-.7,2.99,58,.041),(chase-1.69,2.2,57,.048),
             (chase-.05,3.03,60,.067),(ring-.66,2.15,62,.069),
             (ring+1.,1.45,64,.057),(ring+2.09,1.67,65,.084),
             (ring+3.33,2.31,67,.083),(coast-1.,1.47,64,.056),
             (coast-.12,3.11,62,.069)]
    for i,(at,d,note,v) in enumerate(calls):
        chord('bow',at,d,[note],v,.49,.57,.19,.19,5)
        if i%3!=1:
            chord('horn',at+.048,d,[note-12],v*.77,.41,.57,-.22,.32,3)
    for a,b,notes,v in [(harbor,lift,(50,57,62),.041),(lift,shore,(50,57,62),.047),
                        (fleet,rise,(53,57,64),.049),(rise,danger,(53,60,65),.055),
                        (danger,pause,(52,57,62),.061),(resume,replay,(50,52,57),.042),
                        (bay,chase,(50,55,58),.044),(ring,coast,(50,53,60),.064),
                        (coast,end,(50,57,64),.045)]:
        chord('vowel',a-.14,b-a+1.05,notes,v,1.31,1.,.12,.38,5)
    # Spiccato cellos and low toms. Compress the pattern towards both peaks.
    for a,b,root,amp in [(lift,shore,43,.045),(fleet,rise,38,.063),
                         (rise,danger,46,.065),(danger,nine,43,.068),
                         (nine,pause,45,.074),(chase,ring,36,.049),
                         (ring,ring+3.4,46,.073),(ring+3.4,coast,36,.084)]:
        step = (b-a)/12.
        for k,interval in enumerate([0,7,12,7,0,7,12,7,0,12,7,12]):
            delay = a+k*step + s.rng.uniform(-.008,.008)
            strength = (1.,.61,.78,.43)[k%4]
            chord('bow',delay,.31+step*.16,[root+interval],amp*strength,
                  .042,.24,-.26,.07,2)
            if k in (0,4,8,11):
                drum(delay,amp*(1.8 if k!=11 else .95),root-5,.71,.17*(-1)**k)

    for at,gain,pitch,length in [
        (.32,.172,26,3.21),(quay,.14,34,1.7),(event(1,1165.51),.29,34,2.6),
        (lift,.27,31,2.4),(event(3,1350.12),.43,24,2.86),
        (fleet,.23,26,1.91),(rise,.29,34,2.5),(danger,.26,31,2.11),
        (nine,.24,33,1.93),(event(7,1677.68),.64,26,3.83),
        (resume,.31,26,2.32),(event(10,1677.68),.45,34,2.92),
        (bay,.15,31,2.1),(chase,.21,36,1.79),(event(12,2010.04),.46,24,2.75),
        (event(13,2032.8),.36,34,2.76),(event(13,2033.48),.31,29,2.28),
        (event(13,2033.91),.48,22,3.42),(event(13,2035.66),.57,24,3.72),
        (coast,.32,26,2.91)]:
        drum(at,gain,pitch,length,0.,gain>=.30)
    # Background weather and cabin air occupy opposite sides of the stereo image.
    for a,b,v in [(harbor,lift,.028),(lift,shore,.056),(shore,fleet,.035),
                  (fleet,pause,.033),(resume,replay,.024),(bay,chase,.027),
                  (chase,coast,.042),(coast,end,.029)]:
        t = _clock(b-a+.8)
        for side in (-1.,1.):
            bed = s.air(len(t),44,214)+.27*s.air(len(t),331,2240)
            s.put(a-.35,bed*_env(t,b-a+.8,.72,1.05),v,side*.71,.09)
    for a,d,v,side in [(lift-1.17,3.1,.115,1.),(shore-1.28,2.61,.09,-1.),
                       (fleet-.53,2.16,.139,1.),(fleet+1.43,1.77,.118,-1.),
                       (rise-1.,2.13,.163,-1.),(rise+1.4,1.87,.102,1.),
                       (danger-.81,1.72,.116,1.),(resume-.32,1.32,.106,-1.),
                       (replay-1.1,2.44,.121,1.),(bay-.82,1.83,.072,1.),
                       (chase-.67,2.15,.185,-1.),(ring-.48,1.84,.131,1.),
                       (ring+1.02,2.65,.153,-1.),(ring+4.08,3.26,.17,1.)]:
        wind(a,d,v,side)
    for a,d,v in [(lift,3.22,.166),(fleet,2.56,.145),(nine,3.32,.161),
                  (event(7,1677.68),2.61,.208),(chase,2.44,.131),
                  (event(13,2035.66),4.24,.196)]:
        wind(a-d+.1,d,v,-1.,True)
    return s.finish(pause,resume)


def write(path):
    """Write the reel's original music and effects as 48 kHz stereo PCM16."""
    from cut import REEL
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    pcm = _compose(REEL)
    with wave.open(str(path), 'wb') as out:
        out.setparams((2,2,SR,len(pcm),'NONE','not compressed'))
        out.writeframes(pcm.tobytes())
    return path


if __name__ == '__main__':
    import sys
    write(sys.argv[1] if len(sys.argv)>1 else 'reel.wav')
