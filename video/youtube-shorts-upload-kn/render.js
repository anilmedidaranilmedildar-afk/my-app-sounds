// node render.js stills t1 t2 ... | node render.js video   -> frames.mp4 + sfx.json
const {chromium}=require('playwright'),{spawn,execFileSync}=require('child_process'),fs=require('fs'),path=require('path');
const FPS=30,DUR=59,N=DUR*FPS,W=4,out=process.env.OUT||path.join(__dirname,'build');fs.mkdirSync(out,{recursive:true});
(async()=>{const b=await chromium.launch();const open=async()=>{const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>{console.error(e);process.exit(1)});await p.goto('file://'+path.join(__dirname,'index.html'));await p.evaluate(()=>document.fonts.ready);return p};
 const [m,...a]=process.argv.slice(2);const p0=await open();fs.writeFileSync(out+'/sfx.json',JSON.stringify(await p0.evaluate(()=>SFX.sort((x,y)=>x.t-y.t)),null,1));
 if(m==='stills'){await Promise.all([0,1,2,3].map(async k=>{const p=k?await open():p0;for(let i=k;i<a.length;i+=4){const t=+a[i];await p.evaluate(t=>seek(t),t);await p.screenshot({path:`${out}/s_${t.toFixed(2).padStart(5,'0')}.jpg`,type:'jpeg',quality:80})}}))}
 else{await Promise.all([...Array(W)].map(async(_,k)=>{const p=k?await open():p0,s=Math.floor(N*k/W),e=Math.floor(N*(k+1)/W);
   const f=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r',FPS,'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',`${out}/p${k}.mp4`],{stdio:['pipe','inherit','inherit']});
   for(let i=s;i<e;i++){await p.evaluate(t=>seek(t),i/FPS);const j=await p.screenshot({type:'jpeg',quality:95});if(!f.stdin.write(j))await new Promise(r=>f.stdin.once('drain',r))}
   f.stdin.end();await new Promise(r=>f.on('close',r));console.log('part',k,'done')}));
  fs.writeFileSync(out+'/l.txt',[...Array(W)].map((_,k)=>`file p${k}.mp4`).join('\n'));execFileSync('ffmpeg',['-v','error','-y','-f','concat','-i',out+'/l.txt','-c','copy',out+'/frames.mp4'])}
 await b.close()})();
