import math, numpy as np, csv, json, sys
COS=math.cos(math.radians(11.5))
PX=54.0
def s1_abs(p):  # sheet 1 px -> (lat, lon) in Heermann frame
    x,y=p; return 11.5+(1498-y)/PX/60, 126.25+(x-529)/PX/60/COS
def mins(t): return int(t[:2])*60+int(t[2:])
# similarity transform sheet1 -> sheet2 from FB common points
A=np.array([[1042,1118],[700,1474],[571,1550]],float); B=np.array([[1325,160],[970,530],[830,610]],float)
def fit(A,B):
    ca,cb=A.mean(0),B.mean(0); a=A-ca; b=B-cb
    za=a[:,0]+1j*a[:,1]; zb=b[:,0]+1j*b[:,1]; k=(np.conj(za)@zb)/(np.conj(za)@za)
    return lambda p: (lambda z: (z.real,z.imag))(k*((p[0]-ca[0])+1j*(p[1]-ca[1]))+(cb[0]+1j*cb[1])), k
T12,k=fit(A,B)
print('scale/rot', abs(k), math.degrees(np.angle(k)))
print('check H0910 s1->s2', T12((342,1740)), 'vs s2 (580,770)')
# Heermann points on sheet 1 (time or None)
H1=[('0554',(1054,1488)),('0651',(895,795)),(None,(958,804)),(None,(1042,796)),(None,(1125,762)),(None,(1283,704)),(None,(1348,692)),
    ('0725',(1300,804)),(None,(1242,725)),(None,(1150,675)),(None,(1042,625)),('0754',(1017,612)),('0800',(896,642)),(None,(850,875)),
    ('0824',(810,1172)),('0835',(685,1478)),(None,(679,1542)),(None,(642,1625)),(None,(608,1692)),(None,(558,1775)),('0902',(525,1827)),
    (None,(458,1787)),(None,(417,1758)),('0910',(342,1740)),('0917',(275,1812))]
FB1=[('0725',(1223,637)),('0800',(1042,1118)),('0814',(854,1227)),('0835',(700,1474)),('0841',(686,1483)),('0844',(571,1550))]
FB2=[('0800',(1325,160)),('0835',(970,530)),('0844',(830,610)),(None,(790,690)),(None,(670,755)),('0908',(585,860)),(None,(465,928)),
     (None,(280,1130)),(None,(280,1180)),('0946',(190,1285)),('1034',(200,1920)),(None,(265,1495)),('1133',(268,1855))]
H2=[('0910',(580,770)),(None,(470,880)),(None,(380,990)),(None,(290,1100)),('0940',(95,1260)),('0959',(40,1380)),('1040',(40,1380)),('1058',(175,1595))]
def timed(pts):
    # assign times to untimed vertices by distance between anchors
    P=[np.array(p,float) for _,p in pts]; cum=[0]
    for i in range(1,len(P)): cum.append(cum[-1]+np.linalg.norm(P[i]-P[i-1]))
    an=[(i,mins(t)) for i,(t,_) in enumerate(pts) if t]
    out=[]
    for (i,ti),(j,tj) in zip(an,an[1:]):
        for kk in range(i,j+ (1 if (j==an[-1][0]) else 0)):
            f=0 if cum[j]==cum[i] else (cum[kk]-cum[i])/(cum[j]-cum[i]); out.append((ti+f*(tj-ti),P[kk]))
    return out
def at(tp,t):
    for (t0,p0),(t1,p1) in zip(tp,tp[1:]):
        if t0<=t<=t1: f=0 if t1==t0 else (t-t0)/(t1-t0); return p0+f*(p1-p0)
    return None
h1=timed(H1); fb1=timed(FB1); fb2=timed(FB2); h2=timed(H2)
res={}
# relative offsets in nm (east, north) for t in 0725..0844 from sheet1; 0845..1133 from sheet2 (Heermann sheet1 pts mapped to sheet2 for 0844-0917)
h1_in2=[(t,np.array(T12(p))) for t,p in h1]
for m in range(mins('0554'),mins('1133')+1):
    if m < mins('0725'):
        continue
    if m <= mins('0844'):
        hp=at(h1,m); fp=at(fb1,m); sc=PX
    else:
        hp=at(h1_in2,m) if m<=mins('0910') else at(h2,m)
        if hp is None and m>mins('1058'): hp=None
        fp=at(fb2,m); sc=PX*abs(k)
    if hp is None or fp is None: continue
    d=(hp-fp)/sc; res[m]=(float(d[0]),float(-d[1]))  # east, north nm
# pre-0725: absolute positions in Heermann frame
pre={}
for m in range(mins('0554'),mins('0725')):
    hp=at(h1,m)
    if hp is not None: pre[m]=s1_abs(hp)
fb_abs={t:s1_abs(p) for t,p in FB1 if t in ('0725','0800','0814')}
pre_px={m:[float(v) for v in at(h1,m)] for m in range(mins('0651'),mins('0726'))}
json.dump({'rel':res,'pre_abs':pre,'fb_abs':fb_abs,'pre_px':pre_px,'h0725px':[1300,804]},open(sys.argv[1],'w'))
print('rel samples', {k2:res[k2] for k2 in [mins(x) for x in ['0725','0754','0800','0824','0835','0902','0910','0917','0940','1058','1133']] if k2 in res})
print('fb_abs',fb_abs)
