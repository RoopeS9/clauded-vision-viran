// Render teaser.html frame by frame (1920x1080, 30 fps) and pipe PNGs into ffmpeg.
// Usage: node render.js [out.mp4] [W H]   (needs playwright + ffmpeg)
const {chromium}=require('playwright');const {spawn}=require('child_process');const path=require('path');
const out=process.argv[2]||path.join(__dirname,'teaser.mp4');
(async()=>{
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
 await p.goto('file://'+path.join(__dirname,'teaser.html')+'?frame=1');
 await p.waitForFunction('window.ready===true',null,{timeout:30000});
 const dur=await p.evaluate('window.DUR'),fps=30,n=Math.floor(dur*fps);
 const ff=spawn('ffmpeg',['-y','-f','image2pipe','-framerate',String(fps),'-c:v','png','-i','-','-c:v','libx264','-preset','slow','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']});
 for(let f=0;f<n;f++){
  await p.evaluate(t=>window.render(t),f/fps);
  const buf=await p.screenshot({type:'png'});
  if(f===Math.round(33*fps)) require('fs').writeFileSync(path.join(__dirname,'poster.png'),buf);
  if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r));
  if(f%150===0)console.log('frame',f,'/',n);
 }
 ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log('done',n);
})();
