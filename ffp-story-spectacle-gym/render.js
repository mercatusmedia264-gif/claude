// node render.js [--stills]  ->  out/ffp-story-spectacle-gymnastique.mp4 (1080x1920, 30 i/s, 8 s)
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),os=require('os'),{execFileSync}=require('child_process');
const FPS=30,N=240,W=4,stills=process.argv.includes('--stills'),data=JSON.parse(fs.readFileSync(path.join(__dirname,'story.json')));
(async()=>{const dir=fs.mkdtempSync(path.join(process.env.TMPDIR||os.tmpdir(),'ffp-')),b=await chromium.launch({args:['--allow-file-access-from-files']});
const list=stills?[6,14,19,27,29,32,36,54,60,239]:[...Array(N).keys()];
await Promise.all([...Array(W).keys()].map(async w=>{const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>{console.error(e);process.exit(1)});
await p.goto('file://'+path.join(__dirname,'index.html'));await p.evaluate(d=>init(d),data);
for(let i=w;i<list.length;i+=W){await p.evaluate(t=>seek(t),list[i]/FPS);await p.screenshot({path:`${dir}/${String(i).padStart(3,'0')}.jpg`,type:'jpeg',quality:97})}}));
await b.close();
if(stills)console.log(dir);else{execFileSync('ffmpeg',['-v','error','-y','-framerate',FPS,'-i',`${dir}/%03d.jpg`,'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','16','-preset','medium','-movflags','+faststart',path.join(__dirname,'out/ffp-story-spectacle-gymnastique.mp4')],{stdio:'inherit'});fs.rmSync(dir,{recursive:true})}})();
