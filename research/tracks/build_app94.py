import csv, math, json, os
import numpy as np
TR=os.path.dirname(os.path.abspath(__file__))
# --- georeference of the stitched App. 94 frame (3240x2520 px) ---
# meridian x at top (y=50) and bottom (y=2460)
MER=[(125+50/60,492,490),(126.0,1043,1035),(126+10/60,1597,1585),(126+20/60,2143,2125),(126+30/60,2693,2675)]
PAR=[(11+50/60,335),(11+40/60,917),(11+30/60,1473),(11+20/60,2025)]
def interp(v,pts):
    pts=sorted(pts)
    for (a,fa),(b,fb) in zip(pts,pts[1:]):
        if v<=b or (a,fa)==pts[-2]:
            if v<a and (a,fa)!=pts[0]: continue
            return fa+(fb-fa)*(v-a)/(b-a)
def px2ll(x,y):
    lat=interp(y,[(p[1],p[0]) for p in PAR])
    t=(y-50)/(2460-50)
    mx=[(m[1]+(m[2]-m[1])*t,m[0]) for m in MER]
    lon=interp(x,mx)
    return lat,lon
LAT0,LON0=11.5,126.0
def ll2xy(lat,lon):
    return (lon-LON0)*60*1852*math.cos(math.radians(11.5)), (lat-LAT0)*60*1852
def nm(a,b):
    ax,ay=ll2xy(*a); bx,by=ll2xy(*b); return math.hypot(ax-bx,ay-by)/1852
def brg(a,b):
    ax,ay=ll2xy(*a); bx,by=ll2xy(*b); return (math.degrees(math.atan2(bx-ax,by-ay))+360)%360
def dm(v,h): d=int(v); return f"{d}-{(v-d)*60:04.1f}{h}"
# --- digitized App. 94 points: (unit, hhmm, x, y, how the time was read, confidence, note) ---
P=[
 # US carriers (Kitkun Bay radar), shaded ellipses, centre of ellipse
 ('Taffy3_carriers','0700',1714,570,'printed in ellipse','high',''),
 ('Taffy3_carriers','0740',2110,800,'ellipse label hidden under tracks; time set from spacing','low','time inferred'),
 ('Taffy3_carriers','0805',2054,1176,'printed in ellipse, third digit blurred (08?5)','medium',''),
 ('Taffy3_carriers','0830',1790,1565,'printed in ellipse','medium',''),
 ('Taffy3_carriers','0900',1326,1840,'printed in ellipse (8/9 blurred; order fixes it)','medium',''),
 ('Taffy3_carriers','0920',974,2006,'printed in ellipse','medium',''),
 # Kongo, long dash, 10-minute ticks
 ('Kongo','0700',1040,165,'printed time','high',''),
 ('Kongo','0710',1255,125,'10-minute tick','medium',''),
 ('Kongo','0720',1470,113,'10-minute tick','medium',''),
 ('Kongo','0730',1690,125,'printed time','high','cease fire, evade torpedoes'),
 ('Kongo','0740',1925,195,'10-minute tick','medium',''),
 ('Kongo','0750',2150,282,'10-minute tick','medium',''),
 ('Kongo','0800',2290,410,'printed time at ship symbol','high',''),
 ('Kongo','0810',2390,592,'10-minute tick','medium',''),
 ('Kongo','0820',2405,815,'10-minute tick (label blurred, 20 or 30)','medium-low',''),
 ('Kongo','0830',2405,1030,'ship symbol, label blurred (08?4); tick spacing gives about 0830','medium-low','Kongo and Haruna tracks meet here'),
 ('Kongo','0840',2325,1235,'10-minute tick','medium',''),
 ('Kongo','0850',2328,1440,'10-minute tick','medium',''),
 ('Kongo','0900',2305,1630,'printed time at ship symbol','high','0902 sinks DD with main battery'),
 # Yamato, heavy dash
 ('Yamato','0645',575,180,'printed time at ship symbol','high','enemy sighted, range 40,500 yd'),
 ('Yamato','0706',810,545,'printed time','high','signal to engage 0658, open fire 35,000 yd'),
 ('Yamato','0730',1395,430,'printed time at ship symbol','medium','symbol may be a cruiser on the same line'),
 ('Yamato','0740',1630,465,'10-minute tick (label blurred)','low',''),
 ('Yamato','0750',1850,465,'10-minute tick (label blurred)','low',''),
 ('Yamato','0800',2035,425,'printed time at ship symbol','high','turned north to evade torpedoes'),
 ('Yamato','0806',2055,350,'apex of northward run; time not printed','low','dive bombers, no bombs'),
 ('Yamato','0840',2130,1117,'10-minute tick (label blurred, 40)','low',''),
 ('Yamato','0900',2034,1600,'printed time at ship symbol','high',''),
 # Haruna, short dash
 ('Haruna','0650',790,326,'label blurred (read 0700; spacing gives 0650)','low',''),
 ('Haruna','0700',840,525,'printed time at turn','medium',''),
 ('Haruna','0710',1100,450,'10-minute tick','medium-low',''),
 ('Haruna','0800',2035,600,'printed time at ship symbol','high','radar ranging'),
 ('Haruna','0810',2200,755,'10-minute tick','medium-low',''),
 ('Haruna','0900',2385,1895,'printed time at ship symbol','high','ordered to attack carriers to southeast; open fire 31,100 yd'),
 # cruisers, solid, symbols
 ('Chikuma','0800',2245,465,'symbol, no time; grouped with Haguro 0800','medium-low',''),
 ('Tone','0800',2280,505,'symbol, no time; grouped with Haguro 0800','medium-low',''),
 ('Chokai','0800',2320,620,'symbol, no time; grouped with Haguro 0800','medium-low',''),
 ('Haguro','0800',2345,680,'printed time at ship symbol','high',''),
 ('Chokai','0900',1880,1705,'printed time at ship symbol','high',''),
 ('Chikuma','0857',1900,1885,'printed time at ship symbol','high',''),
 ('Tone','0900',1655,1855,'printed time at ship symbol','high',''),
 ('Haguro','0900',1630,1945,'printed time at ship symbol','high',''),
 # light forces (small symbols)
 ('Light_forces','0745',1530,590,'printed time at small symbol','medium','ship not named'),
 ('Light_forces','0802',1862,412,'printed time at small symbol','medium','ship not named'),
 ('Light_forces','0906',1435,1340,'label reads 08?6/09?6; placed by Desron 10 torpedo attack','low','probably Desron 10 group'),
]
def mins(h): return int(h[:2])*60+int(h[2:])
rows=[]
for u,h,x,y,how,conf,note in P:
    lat,lon=px2ll(x,y); X,Y=ll2xy(lat,lon)
    rows.append(dict(unit=u,time_item=h,minutes_after_0000=mins(h),lat_N=round(lat,5),lon_E=round(lon,5),lat_dm=dm(lat,'N'),lon_dm=dm(lon,'E'),x_east_m=round(X),y_north_m=round(Y),px_x=x,px_y=y,time_read=how,confidence=conf,note=note))
# implied speed between successive points of a unit
by={}
for r in rows: by.setdefault(r['unit'],[]).append(r)
for u,rs in by.items():
    rs.sort(key=lambda r:r['minutes_after_0000'])
    for a,b in zip(rs,rs[1:]):
        d=nm((a['lat_N'],a['lon_E']),(b['lat_N'],b['lon_E'])); dt=(b['minutes_after_0000']-a['minutes_after_0000'])/60
        b['straight_line_speed_from_previous_kts']=round(d/dt,1)
        b['course_from_previous']=round(brg((a['lat_N'],a['lon_E']),(b['lat_N'],b['lon_E'])))
cols=list(rows[0].keys())+['course_from_previous','straight_line_speed_from_previous_kts']
with open(f'{TR}/App94_digitized_points.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader()
    for u in by:
        for r in by[u]: w.writerow(r)
# --- comparison with current tracks ---
def load(fn):
    d={}
    for r in csv.DictReader(open(f'{TR}/{fn}')): d[int(r['minutes_after_0000'])]=r
    return d
CUR={'Taffy3_carriers':'Taffy3_formation.csv','Kongo':'JPN_main_body.csv','Yamato':'JPN_main_body.csv','Haruna':'JPN_main_body.csv',
     'Chikuma':'JPN_heavy_cruisers_port_flank.csv','Tone':'JPN_heavy_cruisers_port_flank.csv','Chokai':'JPN_heavy_cruisers_port_flank.csv','Haguro':'JPN_heavy_cruisers_port_flank.csv',
     'Light_forces':'JPN_destroyers.csv'}
cache={}
comp=[]
for r in rows:
    fn=CUR[r['unit']]; cache.setdefault(fn,load(fn)); d=cache[fn]
    m=r['minutes_after_0000']; c=d.get(m)
    out=dict(unit=r['unit'],time_item=r['time_item'],app94_lat_dm=r['lat_dm'],app94_lon_dm=r['lon_dm'],app94_confidence=r['confidence'],current_file=fn)
    if c is None:
        out.update(current_lat_dm='',current_lon_dm='',offset_nm='',current_is_from_app94_bearing='',note='no row at this time in current file')
    else:
        a=(r['lat_N'],r['lon_E']); b=(float(c['lat_N']),float(c['lon_E']))
        out.update(current_lat_dm=dm(b[0],'N'),current_lon_dm=dm(b[1],'E'),offset_nm=round(nm(a,b),1),current_is_from_app94_bearing=round(brg(a,b)),
                   current_point_type=c.get('point',''),note='')
    comp.append(out)
cc=['unit','time_item','app94_lat_dm','app94_lon_dm','app94_confidence','current_file','current_lat_dm','current_lon_dm','current_point_type','offset_nm','current_is_from_app94_bearing','note']
with open(f'{TR}/Samar_app94_comparison.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cc); w.writeheader(); [w.writerow(x) for x in comp]
for x in comp: print(x['unit'],x['time_item'],x['app94_lat_dm'],x['app94_lon_dm'],'|',x['current_lat_dm'],x['current_lon_dm'],x['offset_nm'],x.get('current_is_from_app94_bearing'))
print()
for u in by:
    print(u,[(r['time_item'],r.get('straight_line_speed_from_previous_kts')) for r in by[u]])

# --- minute-by-minute App. 94 tracks for the battleships and the carriers ---
# timed points from P, plus untimed path vertices (spread by distance)
VERT={
 'Yamato':[('0645',None),(None,(613,378)),('0706',None),(None,(1000,517)),(None,(1090,497)),(None,(1225,447)),('0730',None),(None,(1450,475)),('0740',None),('0750',None),(None,(1980,520)),('0800',None),('0806',None),(None,(2130,540)),('0840',None),(None,(2130,1250)),(None,(2090,1340)),(None,(1980,1485)),('0900',None)],
 'Kongo':[('0700',None),('0710',None),('0720',None),('0730',None),('0740',None),('0750',None),('0800',None),('0810',None),('0820',None),('0830',None),(None,(2330,1200)),('0840',None),('0850',None),('0900',None)],
 'Haruna':[('0650',None),(None,(825,500)),('0700',None),(None,(1000,485)),('0710',None),(None,(1150,472)),(None,(1300,460)),(None,(1500,515)),(None,(1600,505)),(None,(1700,525)),(None,(1830,560)),('0800',None),('0810',None),(None,(2330,880)),(None,(2405,1030)),(None,(2425,1170)),(None,(2380,1415)),(None,(2330,1800)),('0900',None)],
 'Taffy3_carriers':[('0700',None),('0740',None),('0805',None),('0830',None),('0900',None),('0920',None)],
}
lookup={(r['unit'],r['time_item']):r for r in rows}
NAMES={'Yamato':'App94_Yamato.csv','Kongo':'App94_Kongo.csv','Haruna':'App94_Haruna.csv','Taffy3_carriers':'App94_Taffy3_carriers.csv'}
tracks={}
for u,seq in VERT.items():
    pts=[]
    for t,v in seq:
        if t: r=lookup[(u,t)]; pts.append([r['minutes_after_0000'],r['lat_N'],r['lon_E'],r['confidence'],t])
        else: la,lo=px2ll(*v); pts.append([None,la,lo,None,None])
    # spread times across untimed vertices by distance
    idx=[i for i,p in enumerate(pts) if p[0] is not None]
    for a,b in zip(idx,idx[1:]):
        seg=[nm((pts[i][1],pts[i][2]),(pts[i+1][1],pts[i+1][2])) for i in range(a,b)]
        tot=sum(seg); acc=0
        for k,i in enumerate(range(a+1,b)):
            acc+=seg[k]; pts[i][0]=pts[a][0]+(pts[b][0]-pts[a][0])*acc/tot
    out=[]
    t0,t1=int(pts[0][0]),int(pts[-1][0])
    for m in range(t0,t1+1):
        for i in range(len(pts)-1):
            if pts[i][0]<=m<=pts[i+1][0]: break
        a,b=pts[i],pts[i+1]; f=0 if b[0]==a[0] else (m-a[0])/(b[0]-a[0])
        la=a[1]+(b[1]-a[1])*f; lo=a[2]+(b[2]-a[2])*f
        # timed anchors bracketing m
        ta=max(j for j in idx if pts[j][0]<=m) ; tb=min([j for j in idx if pts[j][0]>=m] or [ta])
        d=nm((a[1],a[2]),(b[1],b[2])); sp=d/((b[0]-a[0])/60) if b[0]>a[0] else 0
        anchor= (pts[ta][4]==f"{m//60:02d}{m%60:02d}")
        conf=pts[ta][3] if anchor else 'interpolated between '+pts[ta][4]+' ('+pts[ta][3]+') and '+pts[tb][4]+' ('+pts[tb][3]+')'
        X,Y=ll2xy(la,lo)
        out.append(dict(time_item=f"{m//60:02d}{m%60:02d}",minutes_after_0000=m,lat_N=round(la,5),lon_E=round(lo,5),lat_dm=dm(la,'N'),lon_dm=dm(lo,'E'),
            x_east_m=round(X),y_north_m=round(Y),course_true=round(brg((a[1],a[2]),(b[1],b[2]))),speed_kts=round(sp,1),
            point='App. 94 time' if anchor else 'interpolated',source='USSBS Campaigns of the Pacific War, App. 94 (Yamato plot frame)',confidence=conf))
    tracks[u]=out
    with open(f'{TR}/{NAMES[u]}','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0].keys())); w.writeheader(); [w.writerow(x) for x in out]
    print(NAMES[u],len(out),'rows', out[0]['time_item'],'-',out[-1]['time_item'],'max speed',max(x['speed_kts'] for x in out))
