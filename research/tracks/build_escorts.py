import math, csv, json, sys, os
OUT=sys.argv[1]; HJ=sys.argv[2]
LAT0,LON0=11.5,126.0; COS=math.cos(math.radians(LAT0)); NM=1852.0; YD=0.9144
def xy(lat,lon): return ((lon-LON0)*60*NM*COS,(lat-LAT0)*60*NM)
def ll(x,y): return LAT0+y/NM/60, LON0+x/(NM*60*COS)
def mins(t): return int(t[:2])*60+int(t[2:])
def hm(m): m=int(round(m)); return f"{m//60:02d}{m%60:02d}"
def dm(v,p,n):
    s=p if v>=0 else n; v=abs(v); d=int(v); mm=(v-d)*60
    if mm>=59.95: d+=1; mm=0
    return f"{d}-{mm:04.1f}{s}"
def load(name):
    T={}
    for r in csv.DictReader(open(f"{OUT}/{name}.csv")):
        T[int(r['minutes_after_0000'])]=(float(r['x_east_m']),float(r['y_north_m']),float(r['course_true']))
    return T
G=load('Taffy3_formation'); CA=load('JPN_heavy_cruisers_port_flank'); MB=load('JPN_main_body')
def g(m): return G[m][:2]
def ghead(m): return G[m][2]
def pol(b,d_m): return (d_m*math.sin(math.radians(b)), d_m*math.cos(math.radians(b)))
def brg(a,b): return math.degrees(math.atan2(b[0]-a[0],b[1]-a[1]))%360
def dist(a,b): return math.hypot(b[0]-a[0],b[1]-a[1])
# ---- keyframe helpers: each returns absolute (x,y) at minute m
def station(b,yd): return lambda m: tuple(a+c for a,c in zip(g(m),pol(b,yd*YD)))
def rel_head(relb,yd): return lambda m: tuple(a+c for a,c in zip(g(m),pol((ghead(m)+relb)%360,yd*YD)))
def from_enemy(T,yd):  # yd from enemy position, on the line from enemy toward the guide
    def f(m):
        e=T[m][:2]; b=brg(e,g(m)); return tuple(a+c for a,c in zip(e,pol(b,yd*YD)))
    return f
TR={}  # finished tracks: minute -> (x,y)
def from_ship(name,relb,yd,use_heading=True):
    def f(m):
        p=TR[name][m]; h=TR[name+'_h'][m] if use_heading else 0
        return tuple(a+c for a,c in zip(p,pol((h+relb)%360,yd*YD)))
    return f
def hold(): return None
def retire_from(f0,t0,kts):  # from keyframe f0 at time t0, steam toward the guide at kts
    def f(m):
        p=f0(mins(t0)); d=kts*NM*(m-mins(t0))/60; b=brg(p,g(m)); return (p[0]+d*math.sin(math.radians(b)), p[1]+d*math.cos(math.radians(b)))
    return f
# ---- Heermann from her own action-report diagram (Enclosure G)
H=json.load(open(HJ)); rel={int(k):v for k,v in H['rel'].items()}; pre={int(k):v for k,v in H['pre_abs'].items()}
fbabs=H['fb_abs']
# frame shift Heermann chart -> p27 chart, from Fanshaw Bay at 0725/0800/0814
sh=[(xy(*fbabs[t])[0]-g(mins(t))[0], xy(*fbabs[t])[1]-g(mins(t))[1]) for t in ('0725','0800','0814')]
SHIFT=(sum(s[0] for s in sh)/3, sum(s[1] for s in sh)/3)
print('Heermann frame shift (m east, north):', [round(v) for v in SHIFT], 'spread', [ (round(s[0]-SHIFT[0]),round(s[1]-SHIFT[1])) for s in sh])
heer={}
DIAG={int(k):v for k,v in H['pre_px'].items()}
e725,n725=rel[mins('0725')]; H725=(g(mins('0725'))[0]+e725*NM, g(mins('0725'))[1]+n725*NM)
P725=DIAG[mins('0725')] if mins('0725') in DIAG else None
def diag_rel(m):  # Heermann 0651-0725 from her own diagram, relative to her 0725 point
    px=DIAG[m]; return (H725[0]+(px[0]-H['h0725px'][0])/54.0*NM, H725[1]-(px[1]-H['h0725px'][1])/54.0*NM)
o651=None
o725=(e725*NM, n725*NM)
for m in range(mins('0554'),mins('1133')+1):
    if m < mins('0725'): heer[m]=(g(m)[0]+o725[0], g(m)[1]+o725[1])
    elif m in rel: e,n=rel[m]; gx,gy=g(m); heer[m]=(gx+e*NM, gy+n*NM)
    else:
        last=max(k for k in rel); e,n=rel[last]; gx,gy=g(m); heer[m]=(gx+e*NM, gy+n*NM)
# smooth the guide-relative offsets 0835-0945 (the two diagram sheets disagree by about 0.7 nm at 0910)
offs={m:(heer[m][0]-g(m)[0],heer[m][1]-g(m)[1]) for m in heer}
for m in range(mins('0835'),mins('0946')):
    w=[offs[k] for k in range(m-6,m+7) if k in offs]
    heer[m]=(g(m)[0]+sum(a for a,_ in w)/len(w), g(m)[1]+sum(b for _,b in w)/len(w))
# 0959-1045 stopped to shore bulkheads (report); then 10-15 kts back to the formation, rejoined by about 1115
p959=heer[mins('0959')]; off_end=offs[mins('1058')]
for m in range(mins('0959'),mins('1046')): heer[m]=p959
for m in range(mins('1046'),mins('1116')):
    f=(m-mins('1045'))/30; tgt=(g(m)[0]+off_end[0], g(m)[1]+off_end[1])
    heer[m]=(p959[0]+f*(tgt[0]-p959[0]), p959[1]+f*(tgt[1]-p959[1]))
for m in range(mins('1116'),mins('1133')+1): heer[m]=(g(m)[0]+off_end[0], g(m)[1]+off_end[1])
# ---- generic builder from keyframes: interpolate offsets relative to the guide
def build(keys, t0, t1, dead=None):
    K=[(mins(t),f(mins(t)),basis,conf) for t,f,basis,conf in keys]
    off=[(m,(p[0]-g(m)[0],p[1]-g(m)[1]),b,c) for m,p,b,c in K]
    track={}; meta={}
    for m in range(t0,t1+1):
        for i in range(len(off)-1):
            if off[i][0]<=m<=off[i+1][0]: a,b=off[i],off[i+1]; break
        else: a=b=off[-1] if m>off[-1][0] else off[0]
        f=0 if b[0]==a[0] else (m-a[0])/(b[0]-a[0])
        o=(a[1][0]+f*(b[1][0]-a[1][0]), a[1][1]+f*(b[1][1]-a[1][1]))
        track[m]=(g(m)[0]+o[0], g(m)[1]+o[1])
        key=next((k for k in off if k[0]==m),None)
        meta[m]=(key[2],key[3],'keyframe') if key else (f"between {hm(a[0])} and {hm(b[0])} keyframes", 'low' if 'low' in (a[3],b[3]) else 'medium-low','interpolated')
    if dead:
        p=track[dead]
        for m in range(dead+1,t1+1):
            track[m]=p; meta[m]=('dead in the water / sinking: held at last position','low','held')
    return track, meta
def headings(track):
    h={}; ms=sorted(track)
    for i,m in enumerate(ms):
        a=track[ms[max(i-1,0)]]; b=track[ms[min(i+1,len(ms)-1)]]
        h[m]=brg(a,b) if dist(a,b)>1 else (h[ms[i-1]] if i else 0)
    return h
TR['Heermann']=heer; TR['Heermann_h']=headings(heer)
def hsrc(m):
    if m < mins('0725'): return ('on screen station D until 0725 (her report); held at her 0725 offset from Fanshaw Bay on her diagram, 3.4 nm at 155 deg','medium-low','held')
    if mins('0959')<=m<=mins('1045'): return ('stopped about 45 min to shore bulkheads from 0959 (her report); held','medium-low','held')
    if mins('1046')<=m<=mins('1115'): return ('returning to the formation at 10-15 kts (her report); joins her 1058 diagram offset by about 1115','low','modeled')
    if m>mins('1115'): return ('with the formation, at her 1058 diagram offset from the guide','low','held')
    if m in rel: return ('Heermann action report, Encl. (G) track diagram (2 sheets): offset from Fanshaw Bay applied to the Taffy 3 chart track','medium','from diagram')
    return ('held at her last diagram offset from the guide','low','held')
HM={m:hsrc(m) for m in heer}
K=0  # placeholder
S=6000  # screen circle, yards
ships={}
# Johnston DD-557 (station F 257)
ships['Johnston']=([
 ('0545',station(257,S),'screen station F (6,000 yd, 257 from guide), cruising disposition 5R','medium'),
 ('0650',station(257,S),'screen station F at first contact','medium'),
 ('0710',from_enemy(CA,18000),'opens fire on the cruisers at about 18,000 yd (Johnston report)','low'),
 ('0724',from_enemy(CA,10000),'fires all ten torpedoes at Kumano from about 10,000 yd; Kumano hit 0724','low'),
 ('0800',station(300,7000),'retiring toward the formation after three 14-inch hits (c.0730); position modeled','low'),
 ('0835',from_ship('Heermann',-60,300),'near-collision with Heermann (Heermann report; Johnston report gives c.0810, Roberts 0840)','low'),
 ('0910',from_ship('Heermann',-90,2000),'"about 2,000 yards on our port beam ... afire amidships" (Heermann report, c.0907-0910)','medium-low'),
 ('0930',from_ship('Heermann',-120,2600),'going dead in the water about 0930 (Hagen); held there until she sinks at 1010 (abandon ship 0945)','low')],
 mins('0545'),mins('1010'),mins('0930'))
ships['Hoel']=([
 ('0545',station(0,S),'screen station A (6,000 yd, 000 from guide)','medium'),
 ('0650',station(0,S),'screen station A at first contact','medium'),
 ('0730',station(300,6000),'gathering the screen: "Form on me. I bear 270 from center" (0730); modeled','low'),
 ('0745',from_enemy(MB,9000),'half salvo at the leading battleship from about 9,000 yd (Hoel report gives 0727; logs put the attack order at 0742)','low'),
 ('0805',from_enemy(CA,6000),'second half salvo at a heavy cruiser from about 6,000 yd (Hoel report, no time given)','low'),
 ('0830',from_enemy(CA,5000),'dead in the water, abandon ship ordered about 0830-0840; held there until she sinks about 0855 (her reported 11-46N 126-33E is about 29 nm from the fight and is not used)','low')],
 mins('0545'),mins('0855'),mins('0830'))
ships['Samuel_B_Roberts']=([
 ('0545',station(309,S),'screen station G, "the most northwesterly screening station" (Roberts report)','medium'),
 ('0650',station(309,S),'screen station G at first contact','medium'),
 ('0735',station(330,5000),'laying smoke astern; squall 0716-0727; modeled','low'),
 ('0750',from_enemy(CA,4000),'three torpedoes at the leading cruiser from about 4,000 yd, approached unseen through smoke (Roberts report)','medium-low'),
 ('0805',retire_from(from_enemy(CA,4000),'0750',20),'retires into smoke at about 20 kts after firing; opens fire at 10,500 yd (Roberts report); position modeled','low'),
 ('0840',from_enemy(CA,7000),'range 6,000-7,500 yd 0815-0855; turns left to interpose at 0840 (Roberts report)','medium-low'),
 ('0855',from_enemy(CA,5300),'range 5,300 yd at 0855 (Roberts report)','medium-low'),
 ('0900',from_enemy(CA,4000),'range 4,000 yd at about 0900; heavy hits, all power lost (Roberts report)','medium-low'),
 ('0907',from_enemy(CA,4000),'dead in the water after the 0900 hits; abandon ship 0910; held there until she sinks stern first at 1005','low')],
 mins('0545'),mins('1005'),mins('0907'))
ships['John_C_Butler']=([
 ('0545',station(207,S),'screen station E, "6207" (Butler report)','medium'),
 ('0653',station(207,S),'station 6207 at first radar contact','medium'),
 ('0743',from_enemy(CA,13500),'closes to about 13,500 yd; enemy turns away (Butler report)','low'),
 ('0826',rel_head(135,4000),"on Fanshaw Bay's starboard quarter when ordered to interpose; cruiser 22,000 yd (Butler report)",'low'),
 ('0834',from_enemy(CA,17000),'opens fire on the heavy cruiser at about 17,000 yd (Butler report)','medium-low'),
 ('0842',from_enemy(CA,14000),'leading cruiser turns away at 14,000 yd (Butler report)','medium-low'),
 ('0900',from_enemy(CA,13000),'between cruiser and carriers, Dennis about 700 yd off; Dennis hit (Butler report)','low'),
 ('0930',rel_head(-45,4000),'checked fire 0918, low on ammunition; to the port bow to make smoke (0917-0918 orders); enemy turned away 0930','low'),
 ('1146',rel_head(-45,4000),'held on the port bow; picks up St. Lo survivors from 1145','low')],
 mins('0545'),mins('1146'))
ships['Raymond']=([
 ('0545',station(51,S),'screen station B','medium'),
 ('0650',station(51,S),'screen station B at first contact','medium'),
 ('0756',from_enemy(CA,10000),'three torpedoes from about 10,000 yd (secondary source [1]; no primary gives the time)','low'),
 ('0828',from_enemy(CA,5700),'closing a cruiser from 12,600 to 5,700 yd at 0828 (secondary source [1])','low'),
 ('0935',rel_head(-60,4000),'acknowledged order (0917-0918) to the port bow to make smoke','low'),
 ('1146',rel_head(-60,4000),'held on the port bow','low')],
 mins('0545'),mins('1146'))
order=['Johnston','Hoel','Samuel_B_Roberts','John_C_Butler','Raymond']
built={}
for n in order:
    tr,meta=build(*ships[n]); built[n]=(tr,meta); TR[n]=tr; TR[n+'_h']=headings(tr)
# Dennis: station C, torpedo run with the DEs, then ~700 yd from Butler 0826-0900
ships['Dennis']=([
 ('0545',station(103,S),'screen station C','medium'),
 ('0650',station(103,S),'screen station C at first contact','medium'),
 ('0750',from_enemy(CA,8000),'DE torpedo attack c.0750-0800; no torpedoes left by 0829 (TBS); position modeled','low'),
 ('0826',from_ship('John_C_Butler',90,700,True),'with Butler, ordered to interpose on the port quarter (0826)','low'),
 ('0856',from_ship('John_C_Butler',90,700,True),'"hit below the water line" 0856-0900, about 700 yd from Butler (Butler report, TBS)','low'),
 ('0915',rel_head(150,4000),'both main batteries out (0906); retires behind Butler\'s smoke toward the formation','low'),
 ('1146',rel_head(150,4000),'held astern of the formation','low')],
 mins('0545'),mins('1146'))
tr,meta=build(*ships['Dennis']); built['Dennis']=(tr,meta); TR['Dennis']=tr; TR['Dennis_h']=headings(tr)
built['Heermann']=(heer,HM)
FIELDS=['time_item','minutes_after_0000','lat_N','lon_E','lat_dm','lon_dm','x_east_m','y_north_m','course_true','speed_kts','point','track_type','source','confidence','note']
summary={}
for n,(tr,meta) in built.items():
    ms=sorted(tr); rows=[]; sp=[]
    for i,m in enumerate(ms):
        a=tr[ms[max(i-1,0)]]; b=tr[ms[min(i+1,len(ms)-1)]]
        dt=(ms[min(i+1,len(ms)-1)]-ms[max(i-1,0)])/60
        spd=dist(a,b)/NM/dt if dt else 0; crs=brg(a,b) if dist(a,b)>1 else ''
        lat,lon=ll(*tr[m]); sp.append(spd)
        mt=meta[m]
        rows.append(dict(time_item=hm(m),minutes_after_0000=m,lat_N=round(lat,5),lon_E=round(lon,5),lat_dm=dm(lat,'N','S'),lon_dm=dm(lon,'E','W'),
            x_east_m=round(tr[m][0]),y_north_m=round(tr[m][1]),course_true=round(crs) if crs!='' else '',speed_kts=round(spd,1),
            point=mt[2],track_type='logged (own track diagram)' if n=='Heermann' else 'modeled from report times and ranges',
            source=mt[0] if mt[2]!='interpolated' else '',confidence=mt[1],note=mt[0] if mt[2]=='keyframe' else ''))
    with open(f"{OUT}/{n}.csv",'w',newline='') as f:
        w=csv.DictWriter(f,FIELDS); w.writeheader(); w.writerows(rows)
    summary[n]=(hm(ms[0]),hm(ms[-1]),round(max(sp),1))
    print(n, summary[n])
# checks
def rb(a,m):  # range/bearing of Heermann to guide etc.
    return round(dist(a,g(m))/NM,2), round(brg(g(m),a))
for n,(tr,meta) in built.items():
    ks=[m for m in sorted(meta) if meta[m][2] in ('keyframe',)]
    segs=[]
    for a,b in zip(ks,ks[1:]):
        segs.append(f"{hm(a)}-{hm(b)}:{dist(tr[a],tr[b])/NM/((b-a)/60):.0f}")
    print(n,' '.join(segs))
for n,(tr,meta) in built.items():
    ms=sorted(tr); bad=[]
    for a,b in zip(ms,ms[1:]):
        v=dist(tr[a],tr[b])/NM*60
        if v>36: bad.append((hm(a),round(v)))
    if bad: print('FAST',n,bad[:20])
rr=built['Samuel_B_Roberts'][0]
for t in ('0805','0815','0840'): print('Roberts range to CA at',t, round(dist(rr[mins(t)],CA[mins(t)][:2])/YD),'yd')
print('Heermann 0554 vs guide (nm, brg from guide):', rb(heer[mins('0554')],mins('0554')))
print('Heermann 0650 vs guide:', rb(heer[mins('0650')],mins('0650')))
print('Heermann 0754 to Tone(CA) range yd/brg:', round(dist(heer[474],CA[474][:2])/YD), round(brg(heer[474],CA[474][:2])))
print('Heermann 0800 to main body range yd/brg:', round(dist(heer[480],MB[480][:2])/YD), round(brg(heer[480],MB[480][:2])))
json.dump({n:{str(m):v for m,v in tr.items()} for n,(tr,meta) in built.items()}, open(f"{OUT}/_escorts_xy.json",'w'))
