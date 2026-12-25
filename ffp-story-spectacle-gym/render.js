// node render.js [--stills] -> out/ffp-story-spectacle-gymnastique-v2.mp4 (1080x1920, 30 i/s, 10 s)
// Flou de mouvement : 4 sous-images moyennées dans les passages rapides.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),os=require('os'),{execFileSync}=require('child_process');
const FPS=30,N=300,W=4,stills=process.argv.includes('--stills'),data=JSON.parse(fs.readFileSync(path.join(__dirname,'story.json')));
const fast=t=>t<1.5||(t>2&&t<4.6);
(async()=>{const dir=fs.mkdtempSync(path.join(process.env.TMPDIR||os.tmpdir(),'ffp-')),b=await chromium.launch({args:['--allow-file-access-from-files']});
const list=stills?[0,9,20,40,63,82,96,104,112,200]:[...Array(N).keys()];
const job=[];list.forEach((f,i)=>{const n=!stills&&fast(f/FPS)?4:1;for(let k=0;k<n;k++)job.push([f/FPS+k*.5/FPS/n,`${String(i).padStart(3,'0')}_${k}`])});
const pages=await Promise.all([...Array(W)].map(async()=>{const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>{console.error(e);process.exit(1)});
await p.goto('file://'+path.join(__dirname,'index.html'));await p.evaluate(d=>init(d),data);return p}));let j=0;
await Promise.all(pages.map(async p=>{while(j<job.length){const[t,n]=job[j++];await p.evaluate(t=>seek(t),t);await p.screenshot({path:`${dir}/${n}.jpg`,type:'jpeg',quality:96})}}));
await b.close();if(stills)return console.log(dir);
execFileSync('python3',['-c',`
import sys,glob,numpy as np;from PIL import Image;from concurrent.futures import ThreadPoolExecutor as T
d=sys.argv[1]
def f(i):
    g=sorted(glob.glob(f'{d}/{i:03d}_*.jpg'));a=sum(np.asarray(Image.open(x)).astype(np.uint16) for x in g);Image.fromarray(((a+len(g)//2)//len(g)).astype('uint8')).save(f'{d}/m{i:03d}.jpg',quality=96)
list(T(4).map(f,range(${N})))`,dir]);
fs.mkdirSync(path.join(__dirname,'out'),{recursive:true});
execFileSync('ffmpeg',['-v','error','-y','-framerate',FPS,'-i',`${dir}/m%03d.jpg`,'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','17','-preset','fast','-movflags','+faststart',path.join(__dirname,'out/ffp-story-spectacle-gymnastique-v2.mp4')],{stdio:'inherit'});fs.rmSync(dir,{recursive:true})})();
