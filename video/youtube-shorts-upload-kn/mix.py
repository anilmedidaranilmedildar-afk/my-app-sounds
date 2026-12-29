"""Mix voice + ducked music + frame-synced SFX. usage: mix.py voice.wav build_dir output.mp4
Sounds are looked up in this repo's catalog, downloaded from its releases and checked against sha256."""
import json,sys,os,hashlib,subprocess as sp,re,numpy as np
from urllib.request import urlopen
voice,B,out=sys.argv[1:4];HERE=os.path.dirname(os.path.abspath(__file__));SR=48000;DUR=59
MUSIC='comedy_playful_tune_loop'
lib={x['id']:x for x in json.load(open(HERE+'/../../sfx-library/sounds.json'))['sounds']}
os.makedirs(B+'/snd',exist_ok=True)
def path(i):
    p=f'{B}/snd/{i}.ogg'
    if not os.path.exists(p):open(p,'wb').write(urlopen(lib[i]['url']).read())
    assert hashlib.sha256(open(p,'rb').read()).hexdigest()==lib[i]['sha256'],i
    return p
def load(p,af='anull'):return np.frombuffer(sp.run(['ffmpeg','-v','error','-i',p,'-af',af,'-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2)
def save(p,a):sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ac','2','-ar',str(SR),'-i','-','-c:a','pcm_f32le',p],input=a.astype(np.float32).tobytes(),check=True)
def db(x):return 10**(x/20)
N=SR*DUR;sfx=np.zeros((N+SR*4,2),np.float32);cache={}
for e in json.load(open(B+'/sfx.json')):
    i=e['id']
    if i not in cache:
        a=load(path(i));n=SR//100;r=np.array([np.sqrt((a[k:k+n]**2).mean()) for k in range(0,len(a),n)])
        cache[i]=(a/r.max(),int(np.argmax(r>r.max()*.25))*n)     # level-matched, audible onset
    a,on=cache[i];p=round(e['t']*SR)-on;c=max(0,-p);a=a[c:];p+=c
    sfx[p:p+len(a)]+=a*db(-21+e['g'])
save(B+'/sfx.wav',sfx[:N])
FC=f"""[0]aresample={SR},highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,loudnorm=I=-16:TP=-2:LRA=7,aresample={SR},aformat=channel_layouts=stereo,apad=whole_dur={DUR},atrim=0:{DUR},asplit=3[v][key][vo];
[1]aresample={SR},aformat=channel_layouts=stereo,atrim=0:{DUR},highpass=f=90,equalizer=f=2500:t=q:w=1:g=-4,volume=-3.5dB,afade=t=in:d=0.25,afade=t=out:st={DUR-.6}:d=0.6[m];
[m][key]sidechaincompress=threshold=0.03:ratio=2.5:attack=15:release=380:knee=4:detection=rms[md];
[md]asplit[mo][mm];[v][mm][2]amix=inputs=3:normalize=0,alimiter=limit=0.9:level=0[mix]"""
sp.run(['ffmpeg','-v','error','-y','-i',voice,'-stream_loop','-1','-i',path(MUSIC),'-i',B+'/sfx.wav','-filter_complex',FC]+sum([['-map',f'[{a}]','-c:a','pcm_f32le','-t',str(DUR),f'{B}/{b}.wav'] for a,b in(('vo','voice'),('mo','music'),('mix','mix'))],[]),check=True)
# loudness: measured linear gain to -14 LUFS, then an oversampled true-peak limiter
I=float(re.findall(r'I:\s+(-[\d.]+) LUFS',sp.run(['ffmpeg','-hide_banner','-nostats','-i',B+'/mix.wav','-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr)[-1])
sp.run(['ffmpeg','-v','error','-y','-i',B+'/frames.mp4','-i',B+'/mix.wav','-map','0:v','-map','1:a','-c:v','copy','-af',f'volume={-14-I+.2}dB,aresample=192000,alimiter=limit={db(-1.8)}:attack=3:release=60:level=0,aresample={SR}','-c:a','aac','-b:a','256k','-ar',str(SR),'-t',str(DUR),'-movflags','+faststart',out],check=True)
# report
v,m,s=(load(f'{B}/{k}.wav') for k in('voice','music','sfx'));n=SR//10
rms=lambda a:np.array([20*np.log10(np.sqrt((a[k:k+n]**2).mean())+1e-9) for k in range(0,N-n+1,n)])
V,M=rms(v),rms(m);sp_=V>-30;P=lambda x:10*np.log10((10**(x/10)).mean())
print(f'speech {P(V[sp_]):.1f} dB  music under speech {P(M[sp_]):.1f} (diff {P(M[sp_])-P(V[sp_]):.1f})  music in pauses {P(M[V<-45]):.1f}  outro {P(M[-14:-7]):.1f}')
print('mix I before gain',I,'| sfx events',len(json.load(open(B+'/sfx.json'))),'files',len(cache),'\n',' '.join(sorted(cache)))
