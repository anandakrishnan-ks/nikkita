#version 300 es
precision highp float; precision highp int;
uniform vec2 uRes; uniform int uSample; uniform int uLayer; uniform vec3 uZoom;
out vec4 outColor;
const float PI=3.14159265;
// ---------- random + noise
uvec3 rs;
uvec3 pcg3(uvec3 v){v=v*1664525u+1013904223u;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;v^=v>>16u;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;return v;}
vec3 rnd3(){rs=pcg3(rs);return vec3(rs)*(1./4294967296.);}
float h1(ivec3 i){uvec3 v=pcg3(uvec3(i+ivec3(4096)));return float(v.x)*(1./4294967296.);}
float noise(vec3 p){vec3 f=floor(p);ivec3 i=ivec3(f);f=p-f;f=f*f*(3.-2.*f);
 return mix(mix(mix(h1(i),h1(i+ivec3(1,0,0)),f.x),mix(h1(i+ivec3(0,1,0)),h1(i+ivec3(1,1,0)),f.x),f.y),
            mix(mix(h1(i+ivec3(0,0,1)),h1(i+ivec3(1,0,1)),f.x),mix(h1(i+ivec3(0,1,1)),h1(i+ivec3(1,1,1)),f.x),f.y),f.z);}
float furN(vec3 q){return noise(q)*.5+noise(q*2.1+7.)*.32+noise(q*4.3+3.)*.18;}
// ---------- sdf helpers
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float smax(float a,float b,float k){return -smin(-a,-b,k);}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a*(a-1.)/max(b,1e-4);}
float cap(vec3 p,vec3 a,vec3 b,float r1,float r2){vec3 pa=p-a,ba=b-a;float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.);return length(pa-ba*h)-mix(r1,r2,h);}
float rbox(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
float d2(vec3 v){return dot(v,v);}
vec2 bez(vec3 pos,vec3 A,vec3 B,vec3 C){vec3 a=B-A,b=A-2.*B+C,c=a*2.,d=A-pos;float kk=1./dot(b,b),kx=kk*dot(a,b),ky=kk*(2.*dot(a,a)+dot(d,b))/3.,kz=kk*dot(d,a);
 float p=ky-kx*kx,p3=p*p*p,q=kx*(2.*kx*kx-3.*ky)+kz,h=q*q+4.*p3;vec2 r;
 if(h>=0.){h=sqrt(h);vec2 x=(vec2(h,-h)-q)/2.;vec2 uv=sign(x)*pow(abs(x),vec2(1./3.));float t=clamp(uv.x+uv.y-kx,0.,1.);r=vec2(d2(d+(c+b*t)*t),t);}
 else{float z=sqrt(-p),v=acos(clamp(q/(p*z*2.),-1.,1.))/3.,m=cos(v),n=sin(v)*1.732050808;vec3 t=clamp(vec3(m+m,-n-m,n-m)*z-kx,0.,1.);
  float a1=d2(d+(c+b*t.x)*t.x),a2=d2(d+(c+b*t.y)*t.y);r=a1<a2?vec2(a1,t.x):vec2(a2,t.y);}
 return vec2(sqrt(r.x),r.y);}
vec3 bezP(vec3 A,vec3 B,vec3 C,float t){return mix(mix(A,B,t),mix(B,C,t),t);}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float furTorus(vec3 p,vec2 R,float r,float len,float F){float a=atan(p.z/R.y,p.x/R.x);vec3 c=vec3(cos(a)*R.x,0.,sin(a)*R.y),v=p-c;float l=length(v);float d=l-r;if(d>len*2.)return d-len;vec3 q=c+v/max(l,1e-4)*r;q.y-=max(d,0.)*-.5;return d-len*furN(q*F);}
float furBall(vec3 p,float r,float len,float F){float l=length(p),d=l-r;if(d>len*2.)return d-len;return d-len*furN(p/max(l,1e-4)*r*F+11.);}
// ---------- materials
const float RED=1.,FUR=2.,SKIN=3.,HAIR=4.,BELT=5.,GOLD=6.,MITT=7.,BOOT=8.,EYE=9.,MOUTH=10.,LIP=11.,SACK=12.,TEETH=13.,CORD=14.;
const float UP=.20,HS=1.20;
const vec3 HC=vec3(0.,2.60,.09);            // head centre
const vec3 EL=vec3(-.98,1.72,.14),WR=vec3(-1.17,2.15,.28); // waving elbow and wrist
const vec3 EYEC=vec3(.168,.125,.300);
const vec3 ULN=vec3(.085,.955,-.28);const float ULO=.088;
vec3 toHead(vec3 p){vec3 q=(p-HC)/HS;q.xz=rot(.15)*q.xz;q.xy=rot(.06)*q.xy;return q;}
void U(inout vec2 r,float d,float m){if(d<r.x)r=vec2(d,m);}
vec2 head(vec3 q){
 vec2 r=vec2(1e3,0.);vec3 m=vec3(abs(q.x),q.yz);
 // skull, smiling cheeks, big round nose
 float s=ell(q-vec3(0.,.07,0.),vec3(.47,.50,.43));
 s=smin(s,ell(m-vec3(.245,-.065,.325),vec3(.165,.135,.145)),.11);
 s=smin(s,ell(m-vec3(.17,.315,.34),vec3(.15,.06,.09)),.10);
 s=smax(s,-(length(m-vec3(.172,.125,.50))-.118),.08);
 s=smin(s,ell(q-vec3(0.,.085,.40),vec3(.048,.11,.06)),.08);
 float nose=ell(q-vec3(0.,.012,.520),vec3(.140,.122,.122));
 nose=smin(nose,length(m-vec3(.098,-.022,.470))-.056,.05);
 s=smin(s,nose,.03);
 // soft eyelids
 vec3 e=m-EYEC;float le=length(e);
 float up=max(le-.162,ULO-dot(e,ULN));float lo=max(le-.159,dot(e,normalize(vec3(-.12,1.,.22)))+.066);
 s=smin(s,smin(up,lo,.004),.014);
 // open smile, corners up
 vec3 mp=q-vec3(0.,-.330,.470);mp.y-=mp.x*mp.x*2.6;
 float mo=ell(mp,vec3(.196,.112,.23));
 s=smax(s,-mo,.02);
 U(r,s,mo<.016?MOUTH:SKIN);U(r,le-.147,EYE);
 // beard: big sculpted locks, then finer strands
 float b=ell(q-vec3(0.,-.24,.07),vec3(.53,.38,.42));
 b=smin(b,ell(q-vec3(0.,-.53,.22),vec3(.50,.37,.37)),.16);
 b=smin(b,ell(q-vec3(.0,-.79,.46),vec3(.29,.28,.25)),.16);b=smin(b,ell(q-vec3(.03,-.955,.55),vec3(.12,.13,.12)),.15);
 b=smin(b,cap(m,vec3(.45,-.16,.07),vec3(.465,.36,.02),.115,.07),.10);
 b=smax(b,-ell(q-vec3(0.,.085,.47),vec3(.365,.245,.30)),.05);
 if(b<.14){
  float a=atan(q.x,q.z+.28),w=a*7.2+sin(q.y*7.5+a*2.6)*1.15+noise(q*2.7)*1.7;
  float l1=pow(abs(cos(w)),.6);
  float w2=w*3.1+sin(q.y*12.+w)*.7;
  float l2=pow(abs(cos(w2)),.7);
  float l3=noise(vec3(w*8.,q.y*8.,q.z*4.));
  b-=.062*l1-.030+.016*l2+.011*l3;
 }
 b=smax(b,-(mo-.020),.03);
 U(r,b*.68,mo<.010?MOUTH:HAIR);
 // moustache, swept up at the tips
 {vec3 A=vec3(.0,-.128,.560),B=vec3(.225,-.222,.650),C=vec3(.455,.035,.365);vec2 z=bez(m,A,B,C);float t=z.y;
  float rad=mix(.056,.088,smoothstep(0.,.35,t))*mix(1.,.14,smoothstep(.38,1.,t));float d=z.x-rad;
  if(d<.08){vec3 v=m-bezP(A,B,C,t);float an=atan(v.y,v.z);float g=an*4.5+t*5.+noise(vec3(t*5.,an*2.,q.x>0.?3.:9.))*1.3;
   d-=(.022*pow(abs(cos(g)),.7)-.008+.007*pow(abs(cos(g*3.2+t*4.)),.7)+.006*noise(vec3(g*7.,t*9.,1.)))*(1.-.6*t);}
  U(r,d*.72,HAIR);}
 // raised, happy eyebrows
 {vec3 A=vec3(.092,.412,.462),B=vec3(.225,.490,.515),C=vec3(.385,.300,.335);vec2 z=bez(m,A,B,C);float t=z.y;float d=z.x-mix(.046,.020,t*t)*smoothstep(-.25,.2,t);
  if(d<.06){vec3 v=m-bezP(A,B,C,t);float an=atan(v.y,v.z);d-=.013*pow(abs(cos(an*3.+t*9.)),.7)+.010*noise(vec3(an*9.,t*16.,q.x>0.?1.:5.));}
  U(r,d*.75,HAIR);}
 // mouth interior
 U(r,ell(q-vec3(0.,-.415,.455),vec3(.115,.055,.110)),LIP);
 U(r,smax(ell(q-vec3(0.,-.25,.455),vec3(.188,.13,.118)),-(q.y+.322-2.3*q.x*q.x),.014),TEETH);
 {vec2 z=bez(q,vec3(-.172,-.285,.490),vec3(0.,-.560,.680),vec3(.172,-.285,.490));U(r,z.x-.021*(1.-.6*pow(abs(z.y*2.-1.),3.)),LIP);}
 // hat: chained soft cones, so the fold stays smooth
 vec3 hq=q;hq.y-=.045;hq.yz=rot(.14)*hq.yz;
 {float d=cap(hq,vec3(0.,.50,-.01),vec3(.0,.78,-.05),.480,.345);
  d=smin(d,cap(hq,vec3(.0,.78,-.05),vec3(.13,1.03,-.06),.345,.215),.10);
  d=smin(d,cap(hq,vec3(.13,1.03,-.06),vec3(.36,1.06,-.02),.215,.140),.12);
  d=smin(d,cap(hq,vec3(.36,1.06,-.02),vec3(.60,.86,.03),.140,.075),.12);
  float fo=sin(hq.y*17.-hq.x*9.+noise(hq*3.)*4.);d+=.014*fo*smoothstep(.62,.85,hq.y)*smoothstep(.75,.45,hq.x);
  d=smax(d,.46-hq.y,.03);U(r,d*.8,RED);}
 U(r,furTorus(hq-vec3(0.,.500,-.005),vec2(.462,.435),.098,.062,27.)*.66,FUR);
 U(r,furBall(hq-vec3(.655,.745,.05),.125,.070,24.)*.66,FUR);
 return r;
}
float coat(vec3 p){
 float d=ell(p-vec3(0.,1.15,.04),vec3(.80,.70,.75));
 d=smin(d,ell(p-vec3(0.,1.60,-.02),vec3(.62,.46,.49)),.28);
 d=smin(d,ell(p-vec3(0.,.80,.0),vec3(.82,.52,.77)),.18);
 return smax(d,.50-p.y,.04);
}
vec2 foreArm(vec3 p){
 vec2 r=vec2(1e3,0.);float bb=length(p-vec3(-1.15,2.21,.26))-.75;if(bb>.2)return vec2(bb,RED);
 vec3 u=normalize(WR-EL),s=normalize(cross(u,vec3(.375,0.,.927))),n=cross(s,u);
 float d=cap(p,EL,mix(EL,WR,.72),.195,.200);float t=dot(p-EL,u);
 d+=.011*sin(t*24.+noise(p*5.)*4.)*smoothstep(.36,.0,abs(t-.02));
 U(r,d*.85,RED);
 vec3 l=p-WR;vec3 q=vec3(dot(l,s),dot(l,u),dot(l,n));
 U(r,furTorus(q-vec3(0.,.02,0.),vec2(.165),.092,.064,28.)*.66,FUR);
 // mitten: palm, finger block and thumb, gently cupped
 vec3 k=q-vec3(0.,.28,0.);k.z+=k.y*k.y*.35;
 float g=ell(k,vec3(.172,.20,.115));g=smin(g,ell(k-vec3(-.012,.185,0.),vec3(.150,.165,.095)),.11);
 g=smin(g,cap(k,vec3(.10,-.04,.02),vec3(.235,.125,.04),.075,.066),.065);
 g=smin(g,cap(k,vec3(0.,-.25,0.),vec3(0.,-.1,0.),.13,.13),.08);
 U(r,g*.9,MITT);return r;
}
vec2 body(vec3 w,bool upper){
 vec2 r=vec2(1e3,0.);vec3 p=w-vec3(0.,UP,0.);
 float c=coat(p);
 if(c<.3){
  float f=sin(atan(p.x,p.z)*13.+noise(p*3.)*4.)*.013*smoothstep(1.0,.55,p.y)+sin(p.y*24.+noise(p*3.5)*6.)*.006*smoothstep(.2,.0,abs(p.y-1.22));
  U(r,(c+f)*.85,RED);
  // fur placket
  float pl=smax(c-.035,abs(p.x)-.085,.05);pl=max(pl,-p.z);if(pl<.1)pl-=.045*furN(p*34.);U(r,pl*.7,FUR);
  // belt + buckle
  float by=p.y-1.03+.02*cos(p.x*2.);float be=smax(abs(c-.062)-.020,abs(by)-.092,.018);U(r,be,BELT);
  vec3 bk=p-vec3(0.,1.02,.872);bk.z+=bk.x*bk.x*.55;float o=rbox(bk,vec3(.178,.150,.030),.028);o=smax(o,-rbox(bk,vec3(.112,.086,.2),.02),.022);U(r,o,GOLD);
  U(r,cap(bk,vec3(-.13,0.,.018),vec3(.06,0.,.022),.017,.014),GOLD);
 }else U(r,c-.1,RED);
 U(r,furTorus(p-vec3(0.,.50,.0),vec2(.735,.69),.105,.072,26.)*.66,FUR);
 U(r,furTorus(p-vec3(0.,1.93,.0),vec2(.42,.36),.105,.072,26.)*.66,FUR);
 // legs and boots
 vec3 m=vec3(abs(w.x),w.yz);
 U(r,cap(m,vec3(.31,.72,0.),vec3(.33,.56,.01),.235,.20),RED);
 float bt=cap(m,vec3(.33,.42,.0),vec3(.335,.17,.02),.205,.19);
 bt=smin(bt,ell(m-vec3(.365,.135,.19),vec3(.205,.165,.335)),.12);
 bt+=.008*sin(w.y*34.+noise(w*5.)*3.)*smoothstep(.42,.24,w.y)*smoothstep(.10,.2,w.y);
 float sole=max(bt-.022,abs(w.y-.022)-.030);bt=smax(bt,-w.y+.01,.02);U(r,bt,BOOT);U(r,sole,BELT);
 U(r,furTorus(m-vec3(.33,.415,.0),vec2(.175),.066,.050,30.)*.66,FUR);
 // sleeves
 if(upper){float a=cap(p,vec3(-.46,1.66,0.),EL-vec3(0.,UP,0.),.235,.195);a+=.010*sin(p.x*22.+noise(p*5.)*4.)*smoothstep(-.5,-.75,p.x);U(r,a*.85,RED);}
 vec3 e2=vec3(.93,1.26,.20),w2=vec3(.70,1.53,.57);
 float a2=cap(p,vec3(.46,1.66,0.),e2,.235,.20);a2=smin(a2,cap(p,e2,mix(e2,w2,.62),.20,.200),.06);
 a2+=.010*sin(dot(p,vec3(9.,-19.,9.))+noise(p*5.)*4.)*smoothstep(.45,.1,length(p-e2));U(r,a2*.85,RED);
 {vec3 u=normalize(w2-e2),s=normalize(cross(u,vec3(0.,0.,1.))),n=cross(s,u),l=p-w2;vec3 q=vec3(dot(l,s),dot(l,u),dot(l,n));
  U(r,furTorus(q-vec3(0.,.01,0.),vec2(.165),.092,.064,28.)*.66,FUR);
  vec3 k=l-u*.20;float g=ell(k,vec3(.165,.175,.155));g=smin(g,ell(k-vec3(-.03,.03,.06),vec3(.135,.135,.11)),.06);
  g=smin(g,cap(k,vec3(.085,-.075,.125),vec3(-.045,.035,.185),.062,.056),.022);U(r,g*.9,MITT);}
 // sack slung over the shoulder
 {vec3 A=vec3(.60,1.80,.60),B=vec3(.66,2.12,.08),C=vec3(.74,1.78,-.42);vec2 z=bez(p,A,B,C);float t=z.y;
  float d=z.x-mix(.062,.26,smoothstep(.35,1.,t));
  float sb=ell(p-vec3(.80,1.28,-.74),vec3(.62,.74,.52));sb=smin(sb,ell(p-vec3(.82,1.02,-.72),vec3(.60,.50,.50)),.2);
  d=smin(d,sb,.22);float a=atan(p.x-.78,p.z+.6);
  if(d<.2)d+=.016*sin(a*9.+noise(p*2.6)*5.)*smoothstep(1.0,1.75,p.y)+.022*(noise(p*3.2)-.5);
  U(r,d*.8,SACK);
  U(r,bez(p,vec3(.60,1.88,.60),vec3(.60,1.90,.70),vec3(.60,1.70,.72)).x-.045,SACK);}
 return r;
}
// g: 0 body layer, 1 forearm only, 2 everything lighting the forearm
vec2 map(vec3 p,int g){
 if(g==1)return foreArm(p);
 vec2 r=body(p,g==0);
 float hb=cap(p,vec3(.06,1.98,.30),vec3(.16,3.20,.10),1.02,1.02);
 if(hb>.15){if(hb<r.x)r=vec2(hb,HAIR);}else{vec2 h=head(toHead(p));h.x*=HS;if(h.x<r.x)r=h;}
 if(g==2){vec2 a=foreArm(p);if(a.x<r.x)r=a;}
 return r;
}
vec3 nrm(vec3 p,int g,float e){vec2 k=vec2(1.,-1.);return normalize(k.xyy*map(p+k.xyy*e,g).x+k.yyx*map(p+k.yyx*e,g).x+k.yxy*map(p+k.yxy*e,g).x+k.xxx*map(p+k.xxx*e,g).x);}
bool box(vec3 o,vec3 d,out float t0,out float t1){vec3 a=(vec3(-1.75,-.05,-1.6)-o)/d,b=(vec3(1.75,4.3,1.5)-o)/d,mn=min(a,b),mx=max(a,b);t0=max(max(mn.x,mn.y),max(mn.z,0.));t1=min(mx.x,min(mx.y,mx.z));return t1>t0;}
float march(vec3 o,vec3 d,int g,int N,out float m){float t0,t1;m=0.;if(!box(o,d,t0,t1))return -1.;float t=t0;
 for(int i=0;i<N;i++){vec2 h=map(o+d*t,g);if(h.x<.0007){m=h.y;return t;}t+=max(h.x,.0006);if(t>t1)return -1.;}
 return -1.;}
float vis(vec3 o,vec3 d,int g){float t0,t1;if(!box(o,d,t0,t1))return 1.;float t=0.;for(int i=0;i<90;i++){float h=map(o+d*t,g).x;if(h<.0006)return 0.;t+=max(h,.004);if(t>t1)return 1.;}return 0.;}
vec3 ortho(vec3 n){return normalize(abs(n.y)<.9?cross(n,vec3(0,1,0)):cross(n,vec3(1,0,0)));}
vec3 cone(vec3 d,float a,vec2 u){vec3 x=ortho(d),y=cross(d,x);float r=sqrt(u.x)*a,f=u.y*2.*PI;return normalize(d+(x*cos(f)+y*sin(f))*r);}
vec3 cosH(vec3 n,vec2 u){vec3 x=ortho(n),y=cross(n,x);float r=sqrt(u.x),f=u.y*2.*PI;return normalize(x*r*cos(f)+y*r*sin(f)+n*sqrt(1.-u.x));}
// ---------- camera + lights (camera space, so the look follows the lens)
vec3 cR,cU,cF;
vec3 L(vec3 v){return normalize(cR*v.x+cU*v.y-cF*v.z);}
vec3 sky(vec3 d,bool spec){float y=d.y*.5+.5;vec3 c=mix(vec3(.10,.15,.125),vec3(.50,.51,.53),smoothstep(0.,1.,y))*.66;
 c+=vec3(.55,.45,.33)*.35*max(dot(d,L(vec3(-.4,.3,.9))),0.);
 if(spec){vec3 k=L(vec3(-.55,.62,.62)),x=normalize(cross(k,vec3(0,1,0))),y2=cross(x,k);float z=dot(d,k);vec2 q=vec2(dot(d,x),dot(d,y2))/max(z,1e-3);
  if(z>0.){float w=(1.-smoothstep(.26,.29,abs(q.x)))*(1.-smoothstep(.30,.33,abs(q.y)));c+=vec3(1.,.95,.87)*8.*w;}
  vec3 k2=L(vec3(.8,-.05,.75));c+=vec3(1.,.8,.5)*1.2*smoothstep(.95,.98,dot(d,k2));}
 return c;}
struct Mat{vec3 a;float ro,f0,wrap,sheen,coat;};
Mat mat(float m,vec3 p,inout vec3 n,vec3 rd){
 Mat o=Mat(vec3(.5),.6,.04,0.,0.,0.);
 if(m==RED){float f=noise(p*70.)*.6+noise(p*150.)*.4;o.a=vec3(.56,.022,.026)*(.82+.36*f);o.ro=.8;o.f0=.02;o.sheen=.55;
  n=normalize(n+.20*(vec3(noise(p*95.),noise(p*95.+17.),noise(p*95.+31.))-.5));}
 else if(m==FUR){o.a=vec3(.78,.745,.68);o.ro=.9;o.f0=.0;o.wrap=.45;o.sheen=.20;}
 else if(m==HAIR){o.a=vec3(.80,.785,.755);o.ro=.42;o.f0=.02;o.wrap=.40;o.sheen=.15;}
 else if(m==SKIN){vec3 q=toHead(p),s=vec3(abs(q.x),q.yz);o.a=vec3(.76,.420,.285);
  float bl=exp(-d2((s-vec3(.265,-.055,.43))*vec3(1.,1.2,.8))/.0150);float no=exp(-d2(q-vec3(0.,.005,.62))/.0210);
  o.a=mix(o.a,vec3(.78,.150,.105),clamp(bl*.74+no*.72,0.,.85));
  vec3 e=s-EYEC;float lid=dot(e,ULN)-ULO;if(length(e)<.170&&lid>-.006&&lid<.010)o.a=vec3(.10,.045,.03);
  o.a*=.95+.10*noise(p*60.);o.ro=.42;o.f0=.028;o.wrap=.2;o.sheen=.10;}
 else if(m==BELT){o.a=vec3(.055,.030,.020)*(.8+.4*noise(p*40.));o.ro=.34;o.f0=.045;o.coat=.35;}
 else if(m==GOLD){o.a=vec3(.95,.66,.27);o.ro=.24;o.f0=.9;n=normalize(n+.05*(noise(p*vec3(160.,14.,60.))-.5));}
 else if(m==MITT){float f=noise(p*80.)*.6+noise(p*170.)*.4;o.a=vec3(.030,.165,.095)*(.75+.5*f);o.ro=.8;o.f0=.02;o.sheen=.55;
  n=normalize(n+.26*(vec3(noise(p*90.),noise(p*90.+17.),noise(p*90.+31.))-.5));}
 else if(m==BOOT){o.a=vec3(.060,.034,.024)*(.8+.4*noise(p*30.));o.ro=.30;o.f0=.045;o.coat=.6;}
 else if(m==EYE){vec3 q=toHead(p);float sg=q.x<0.?-1.:1.;vec3 c=EYEC;c.x*=sg;vec3 v=normalize(q-c);
  vec3 gz=normalize(vec3(.195-.03*sg,.02,1.));vec3 x=normalize(cross(vec3(0,1,0),gz)),y=cross(gz,x);float a=acos(clamp(dot(v,gz),-1.,1.));float th=atan(dot(v,y),dot(v,x));
  o.a=mix(vec3(.90,.885,.86),vec3(.86,.62,.55),smoothstep(.75,1.3,a)*.5);
  float ir=.60;if(a<ir){float k=a/ir;float st=noise(vec3(th*9.,k*2.5,3.))*.6+noise(vec3(th*22.,k*3.,8.))*.4;
   vec3 ic=mix(vec3(.115,.045,.016),vec3(.34,.145,.045),st)*(1.15-.35*k);ic*=1.+1.1*smoothstep(.2,-.9,dot(v,y)/sin(ir));
   ic*=1.-.80*smoothstep(.80,1.,k);ic=mix(vec3(.006),ic,smoothstep(.52,.57,k));o.a=mix(o.a,ic,smoothstep(1.,.965,k));}
  o.ro=.05;o.f0=.04;o.coat=1.;}
 else if(m==MOUTH){o.a=vec3(.20,.030,.028);o.ro=.5;}
 else if(m==LIP){o.a=vec3(.74,.235,.205);o.ro=.32;o.f0=.04;o.wrap=.2;}
 else if(m==TEETH){o.a=vec3(.90,.87,.80);o.ro=.2;o.f0=.04;}
 else if(m==SACK){float f=noise(p*60.)*.6+noise(p*130.)*.4;o.a=vec3(.66,.475,.265)*(.82+.36*f);o.ro=.85;o.f0=.02;o.sheen=.50;
  n=normalize(n+.22*(vec3(noise(p*85.),noise(p*85.+17.),noise(p*85.+31.))-.5));}
 return o;}
float ggx(vec3 n,vec3 v,vec3 l,float r,float f0){vec3 h=normalize(v+l);float a=r*r,a2=a*a,nh=max(dot(n,h),0.),nl=max(dot(n,l),0.),nv=max(dot(n,v),1e-3);float d=nh*nh*(a2-1.)+1.;float D=a2/(PI*d*d);float k=(r+1.)*(r+1.)/8.;float G=1./((nl*(1.-k)+k)*(nv*(1.-k)+k));float F=f0+(1.-f0)*pow(1.-max(dot(h,v),0.),5.);return D*G*F*.25*nl;}
vec3 direct(vec3 p,vec3 n,vec3 v,Mat m,float id,int g,vec3 ld,float sz,vec3 lc){
 vec3 r=rnd3();vec3 l=cone(ld,sz,r.xy);float nl=dot(n,l);vec3 c=vec3(0.);
 if(id==SKIN||id==LIP){ // light diffuses further through skin in red than in blue
  float e=-log(max(r.z,1e-3));vec3 ds=vec3(.075,.026,.014),w=vec3(.42,.17,.08);vec3 df=max((vec3(nl)+w)/(1.+w),0.);
  for(int i=0;i<3;i++)if(df[i]>0.)c[i]+=m.a[i]*df[i]*vis(p+n*.003+l*e*ds[i],l,g);
  if(nl>0.)c+=ggx(n,v,l,m.ro,m.f0)*PI*vis(p+n*.004,l,g);return c*lc;}
 float df=max((nl+m.wrap)/(1.+m.wrap),0.);if(df<=0.)return c;
 float off=m.wrap>.3?.004+.030*-log(max(r.z,1e-3)):.003;float s=vis(p+n*.004+(m.wrap>.3?l*off:vec3(0.)),l,g);if(s<=0.)return c;
 float fr=pow(1.-max(dot(n,v),0.),3.);
 vec3 base=id==GOLD?vec3(0.):m.a*df;c+=base+m.sheen*fr*df*mix(m.a,vec3(1.),.35);
 float sp=ggx(n,v,l,max(m.ro,.16),m.f0)*PI;c+=sp*(id==GOLD?m.a:vec3(1.));
 return c*lc;}
void main(){
 rs=uvec3(gl_FragCoord.xy,uint(uSample)*7919u+uint(uLayer)*131u+17u);rnd3();
 float az=.36,D=15.;vec3 ta=vec3(.055,2.02,.0),ro=ta+vec3(sin(az)*D,.55,cos(az)*D);
 cF=normalize(ta-ro);cR=normalize(cross(cF,vec3(0,1,0)));cU=cross(cR,cF);
 vec3 j=rnd3();vec3 j2=rnd3();vec2 jit=vec2(j.x+j2.x-.5,j.y+j2.y-.5)*1.;
 vec2 uv=(gl_FragCoord.xy-.5+jit-.5*uRes)/uRes.y*uZoom.z+uZoom.xy;vec3 rd=normalize(cF+(uv.x*cR+uv.y*cU)*4.36/D);
 int gp=uLayer,gs=uLayer==0?0:2;float id;float t=march(ro,rd,gp,260,id);if(t<0.){outColor=vec4(0.);return;}
 vec3 key=L(vec3(-.55,.62,.62)),r1=L(vec3(.86,.34,-.62)),r2=L(vec3(-.82,.42,-.66));
 vec3 col=vec3(0.),th=vec3(1.);vec3 p=ro+rd*t;float al=1.;if(uLayer==1)al=smoothstep(-.17,-.02,dot(p-EL,normalize(WR-EL)));
 for(int b=0;b<4;b++){
  vec3 n=nrm(p,b==0?gp:gs,b==0?.0011:.003);vec3 v=-rd;Mat m=mat(id,p,n,rd);if(dot(n,v)<.02)n=normalize(n+v*(.04-dot(n,v)));
  vec3 kc=vec3(1.,.925,.83)*1.62,c1=vec3(1.,.72,.40)*2.0,c2=vec3(.95,.85,.62)*1.3,c;
  if(b==0)c=direct(p,n,v,m,id,gs,key,.22,kc)+direct(p,n,v,m,id,gs,r1,.16,c1)+direct(p,n,v,m,id,gs,r2,.16,c2);
  else{float u=rnd3().x;c=u<.5?direct(p,n,v,m,id,gs,key,.22,kc*2.):u<.75?direct(p,n,v,m,id,gs,r1,.16,c1*4.):direct(p,n,v,m,id,gs,r2,.16,c2*4.);}
  col+=th*min(c,vec3(6.));
  vec3 q=rnd3();float F=m.f0+(1.-m.f0)*pow(1.-max(dot(n,v),0.),5.)*(1.-m.ro);float ps=id==GOLD?1.:(m.coat>0.?clamp(F*m.coat+.10*m.coat,0.,.9):0.);bool sp=q.z<ps;
  if(sp){vec3 rr=reflect(rd,n);vec3 h=rnd3();rd=cone(rr,m.ro*m.ro*1.3,h.xy);if(dot(rd,n)<0.)rd=reflect(rd,n);th*=id==GOLD?m.a:vec3(F*m.coat/ps);}
  else{rd=cosH(n,q.xy);th*=id==GOLD?vec3(0.):m.a/(1.-ps);if(m.wrap>.3)th=mix(th,vec3(max(th.x,max(th.y,th.z))),.04);}
  if(b==3||max(th.x,max(th.y,th.z))<.01)break;
  vec3 o=p+n*.004;float tt=march(o,rd,gs,90,id);if(tt<0.){col+=th*min(sky(rd,sp),vec3(9.));break;}p=o+rd*tt;
 }
 if(any(isnan(col))||any(isinf(col)))col=vec3(0.);
  outColor=vec4(min(col,vec3(8.))*al,al);
}
