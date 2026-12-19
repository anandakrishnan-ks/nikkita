"""Grade, crop and export the two Santa layers; requires Pillow, numpy and scipy.

python3 finish.py <width> <height> <body.raw> <arm.raw> <output-directory>
"""
import os,sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
def load(f,w,h):
    a=np.fromfile(f,np.float32).reshape(h,w,4)[::-1]; return a.copy()
def tone(a,exp=1.0):
    al=a[...,3:4]; c=np.where(al>1e-4,a[...,:3]/np.maximum(al,1e-4),0)*exp
    # filmic curve with gentle highlight roll-off, hue kept by blending luminance and per-channel curves
    f=lambda x:(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14)
    k=.62; pc=f(c*k); l=(c*[.2126,.7152,.0722]).sum(-1,keepdims=True); lc=c*(f(l*k)/np.maximum(l,1e-5))
    c=np.clip(pc*.65+np.clip(lc,0,1)*.35,0,1)
    s=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
    return np.concatenate([s,np.clip(al,0,1)],-1)
def img(a): return Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8))
W,H=int(sys.argv[1]),int(sys.argv[2]);out=sys.argv[5]
az,D,view=.36,15.,4.36;ta=np.array([.055,2.02,0.])
ro=ta+np.array([np.sin(az)*D,.55,np.cos(az)*D]);F=(ta-ro)/np.linalg.norm(ta-ro);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F)
def px(p):
    v=np.array(p)-ro;z=v@F;return W/2+(v@R)/z*D/view*H, H/2-(v@U)/z*D/view*H
def despeckle(a):
    # firefly clamp: pull isolated outliers back to their neighbourhood
    c=a[...,:3];al=a[...,3:4];b=np.stack([gaussian_filter(c[...,i],1.2) for i in range(3)],-1);w=gaussian_filter(al[...,0],1.2)[...,None];b=b/np.maximum(w,1e-3)*al
    lum=c.sum(-1,keepdims=True);lb=b.sum(-1,keepdims=True);s=np.where(lum>lb*1.8+.05,(lb*1.8+.05)/np.maximum(lum,1e-5),1.);return np.concatenate([c*s,al],-1)
def smooth(rgba,amt):
    # edge-preserving (bilateral) pass in display space
    c=rgba[...,:3].copy();al=rgba[...,3];acc=np.zeros_like(c);ws=np.zeros(al.shape)
    for dy in range(-2,3):
        for dx in range(-2,3):
            q=np.roll(c,(dy,dx),(0,1));qa=np.roll(al,(dy,dx),(0,1));d=((q-c)**2).sum(-1)
            w=np.exp(-(dx*dx+dy*dy)/3.)*np.exp(-d/(2*amt*amt))*qa;acc+=q*w[...,None];ws+=w
    r=np.where(ws[...,None]>1e-3,acc/np.maximum(ws[...,None],1e-3),c);return np.concatenate([r,al[...,None]],-1)
L=[]
for f in sys.argv[3:5]:
    L.append(smooth(tone(despeckle(load(f,W,H))),.075))
cov=np.maximum(L[0][...,3],L[1][...,3])>.02;ys,xs=np.where(cov);m=3
x0,x1,y0,y1=max(xs.min()-m,0),min(xs.max()+m+1,W),max(ys.min()-m,0),min(ys.max()+m+1,H)
ex,ey=px([-.98,1.72,.14]);w,h=x1-x0,y1-y0
print('crop',w,h,'aspect',round(w/h,4),'elbow origin %.2f%% %.2f%%'%((ex-x0)/w*100,(ey-y0)/h*100))
for a,n in zip(L,('santa','santa-arm')):
    i=img(a[y0:y1,x0:x1]);i.save(f'{out}/{n}.webp',quality=84,alpha_quality=90,method=6)
    print(n,os.path.getsize(f'{out}/{n}.webp'),'bytes')
