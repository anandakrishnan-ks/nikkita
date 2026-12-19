// Path-trace one Santa layer (0 body, 1 waving forearm) in local Chrome's GPU.
// node render.mjs <layer> <width> <height> <samples> <out.raw> [zoom x,y,scale]
import fs from 'node:fs';import {createRequire} from 'node:module';
const req=createRequire(new URL('../performance/package.json',import.meta.url));const puppeteer=req('puppeteer-core');
const [,,layer='0',w='440',h='480',spp='32',out='out.raw',zoom='0,0,1']=process.argv;const W=+w,H=+h,N=+spp;
const src=fs.readFileSync(new URL('./scene.glsl',import.meta.url),'utf8');const t0=Date.now();
const launch=()=>puppeteer.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,protocolTimeout:1800000,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});
const chunk=async(src,layer,W,H,from,count,Z,T)=>{
 const c=document.createElement('canvas');c.width=W;c.height=H;const gl=c.getContext('webgl2');gl.getExtension('EXT_color_buffer_float');gl.getExtension('EXT_float_blend');
 const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw new Error('GLSL '+gl.getShaderInfoLog(o));return o;};
 const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0,1);}'));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,src));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error('GLSL '+gl.getProgramInfoLog(p));
 const tx=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tx);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,W,H);const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tx,0);
 gl.viewport(0,0,W,H);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);gl.useProgram(p);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);gl.enable(gl.SCISSOR_TEST);
 const L=n=>gl.getUniformLocation(p,n);gl.uniform2f(L('uRes'),W,H);gl.uniform1i(L('uLayer'),layer);gl.uniform3f(L('uZoom'),...Z);const us=L('uSample'),px=new Float32Array(4);let n=0;
 for(let s=0;s<count;s++){gl.uniform1i(us,from+s);for(let y=0;y<H;y+=T)for(let x=0;x<W;x+=T){gl.scissor(x,y,T,T);gl.drawArrays(gl.TRIANGLES,0,3);gl.readPixels(x,y,1,1,gl.RGBA,gl.FLOAT,px);if(++n%24===0)await new Promise(r=>{const m=new MessageChannel();m.port1.onmessage=r;m.port2.postMessage(0);});}if(gl.isContextLost())throw new Error('context lost');}
 const o=new Float32Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.FLOAT,o);if(gl.isContextLost())throw new Error('context lost');
 const u=new Uint8Array(o.buffer);let r='';for(let i=0;i<u.length;i+=32768)r+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(r);
};
const sum=new Float64Array(W*H*4);let done=0,fails=0,T=40,size=Math.min(8,N);
while(done<N){const b=await launch();try{const pg=await b.newPage();
  while(done<N){const k=Math.min(size,N-done);const d=Buffer.from(await pg.evaluate(chunk,src,+layer,W,H,done,k,zoom.split(',').map(Number),T),'base64');const f=new Float32Array(d.buffer,d.byteOffset,d.length/4);for(let i=0;i<f.length;i++)sum[i]+=f[i];done+=k;
   if(N>64&&done%64===0)console.log(done+'/'+N,Math.round((Date.now()-t0)/1000)+'s');}
 }catch(e){if(/GLSL/.test(e.message)||++fails>40)throw e;T=Math.max(20,T>>1);size=Math.max(2,size>>1);}finally{await b.close();}}
fs.writeFileSync(out,Buffer.from(Float32Array.from(sum,v=>v/N).buffer));console.log('rendered',out,N+'spp',(Date.now()-t0)/1000+'s','retries',fails,'tile',T);
