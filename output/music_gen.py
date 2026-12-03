import numpy as np, wave, sys
SR=48000; DUR=float(sys.argv[2]); BPM=124; BP=60/BPM; TB=float(sys.argv[3])
n=int(SR*DUR); t=np.arange(n)/SR; out=np.zeros((n,2))
def add(sig, start, gain=1.0, pan=0.0):
    i=int(start*SR); j=min(n,i+len(sig))
    if i>=n: return
    s=sig[:j-i]*gain; out[i:j,0]+=s*(1-pan); out[i:j,1]+=s*(1+pan)
# kick
kt=np.arange(int(0.35*SR))/SR; f=45+110*np.exp(-kt*30); kick=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-kt*9)
kick=np.tanh(kick*2.5)*0.9
# hat
rng=np.random.default_rng(1); ht=np.arange(int(0.06*SR))/SR; hat=rng.standard_normal(len(ht))*np.exp(-ht*70)
hat=np.diff(hat,prepend=0)*0.25
# clap/snare
st=np.arange(int(0.2*SR))/SR; snare=(rng.standard_normal(len(st))*0.5+np.sin(2*np.pi*190*st))*np.exp(-st*18)*0.45
# chords Am F C G, 2 beats... 1 bar each = 4 beats
roots=[55.0,43.65,65.41,49.0]; triads=[[220,261.63,329.63],[174.61,220,261.63],[196,261.63,329.63],[196,246.94,293.66]]
nb=int(DUR/BP)+1
for b in range(nb):
    tb=b*BP; bar=(b//4)%4
    if tb>DUR: break
    pre_drop = TB-2*4*BP <= tb < TB   # 2 bars build before switch
    if not pre_drop or b%2==0: add(kick,tb,1.0)
    add(hat,tb+BP/2,0.8,0.3); add(hat,tb+BP/4*3,0.35,-0.3)
    if b%2==1 and not pre_drop: add(snare,tb,0.8)
    # bass 8ths
    for k in (0,0.5):
        bt=np.arange(int(BP/2*SR*0.9))/SR; fr=roots[bar]
        bass=(np.sign(np.sin(2*np.pi*fr*bt))*0.3+np.sin(2*np.pi*fr*bt))*np.minimum(1,bt*200)*np.exp(-bt*4)*0.32
        add(bass,tb+k*BP,1.0)
    # stab chord on offbeat
    if b%4 in (0,):
        ct=np.arange(int(BP*4*SR))/SR; ch=sum(np.sin(2*np.pi*f_*ct)+0.3*np.sin(2*np.pi*2*f_*ct) for f_ in triads[bar])
        add(ch*np.exp(-ct*0.6)*0.06,tb,1.0)
# riser before TB
rl=4*BP*2; rt=np.arange(int(rl*SR))/SR
riser=rng.standard_normal(len(rt))*(rt/rl)**2*0.25
add(riser,TB-rl,1.0)
# fade in/out
env=np.minimum(1,t/0.05)*np.minimum(1,(DUR-t)/1.0); out*=env[:,None]
out/=np.abs(out).max()*1.1
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out*32767).astype('<i2').tobytes()); w.close()
