import math, csv, os, sys
OUT = sys.argv[1]; IMG = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
# ---- georeference of COMINCH SIB 22 p27 track chart (screenshot pixels, 1013x1185)
LAT = [(356.5, 11.5), (728.5, 11.0), (1097.0, 10.5)]
LON = [(142.5, 125.5), (508.75, 126.0), (879.0, 126.5)]
def interp(v, tab):
    tab = sorted(tab)
    if v <= tab[0][0]: a, b = tab[0], tab[1]
    elif v >= tab[-1][0]: a, b = tab[-2], tab[-1]
    else:
        for i in range(len(tab)-1):
            if tab[i][0] <= v <= tab[i+1][0]: a, b = tab[i], tab[i+1]; break
    return a[1] + (v-a[0])*(b[1]-a[1])/(b[0]-a[0])
def px2ll(x, y): return interp(y, LAT), interp(x, LON)
LAT0, LON0 = 11.5, 126.0
def ll2xy(lat, lon):  # metres east/north of 11-30N 126-00E
    return (lon-LON0)*60*1852*math.cos(math.radians(LAT0)), (lat-LAT0)*60*1852
def nm(a, b):
    (x1, y1), (x2, y2) = ll2xy(*a), ll2xy(*b); return math.hypot(x2-x1, y2-y1)/1852
def brg(a, b):
    (x1, y1), (x2, y2) = ll2xy(*a), ll2xy(*b); return math.degrees(math.atan2(x2-x1, y2-y1)) % 360
def hm(m): m = int(round(m)); return f"{m//60:02d}{m%60:02d}"
def mins(t): return int(t[:2])*60+int(t[2:])
def dm(v, pos, neg):
    s = pos if v >= 0 else neg; v = abs(v); d = int(v); m = (v-d)*60
    if m >= 59.95: d += 1; m = 0
    return f"{d}-{m:04.1f}{s}"
SRC = "SIB 22 p27 chart"
# tracks: list of (time or None, x, y, note)
T = {}
T['Taffy3_formation'] = dict(src=SRC, conf_anchor='medium', pts=[
 ('0545',654.5,317,'start of chart track'),('0645',631,152.5,'first contact'),
 (None,666,152.5,''),(None,682.5,161,''),(None,725,162.5,''),
 ('0720',737.5,174,'turn to 170 (logged 0720)'),(None,747,222.5,'chart label 0745 (not used as anchor; gives 9.6/18.5 kt)'),(None,749,235,''),(None,738,266,''),
 ('0800',737.5,278,''),(None,736,286,''),(None,729,294,''),('0814',709,306,'radioed fix 11-34N 126-25E'),
 (None,697.5,328.75,''),(None,691,345,''),('0830',685,351,''),('0846',641,377,''),(None,632.5,388.75,''),
 (None,615,395,''),(None,605,398,''),('0902',591,401,''),(None,581,412.5,''),(None,569,420,''),(None,560,422.5,''),
 (None,544,426,'chart label 0920 (not used as anchor; gives 25 kt)'),(None,531.7,442.7,''),(None,523.3,450,''),(None,522.7,460,'chart label 0929 (not used as anchor; gives 27 kt)'),(None,508.3,471.7,''),
 (None,504,484,''),(None,501,502.3,''),('0940',493.3,511.7,''),(None,491,548.3,''),(None,491,590,''),
 (None,501,548.3,''),(None,509.3,560,''),('1043',517.7,522.7,''),(None,533.3,538.3,''),('1052',524,549,'kamikaze attacks 1050-1100'),
 ('1100',539.3,565,''),(None,540,578.3,''),(None,554.3,567.7,''),(None,555,620,''),(None,552.5,637.5,''),(None,565,648.5,''),
 ('1146',572.5,634,''),('1258',744,807.5,'end of track used')])
T['JPN_main_body'] = dict(src=SRC+" (enemy main body, dashed); times after 0650 assumed", conf_anchor='low', pts=[
 ('0650',445,93,'chart: main body 0650'),(None,535,135,''),(None,580,118,''),(None,631,148,'crosses Taffy 3 0645 spot'),
 (None,660,137,''),(None,715,135,''),(None,740,145,''),(None,770,178,''),('0830',797,207,'end of chart line; time assumed (avg about 20 kts)')])
T['JPN_heavy_cruisers_port_flank'] = dict(src=SRC+" (enemy CA, dotted, time ticks)", conf_anchor='medium', pts=[
 (None,445,60,'start circle (untimed); track begins at 0705 tick'),('0705',489.5,51,''),(None,520,52.5,'chart tick 0708'),(None,537.5,46,'chart tick 0716'),('0720',559,50,''),
 (None,600,70,''),(None,632.5,92.5,'chart tick 0732'),(None,655,121,'chart tick 0736'),(None,677.5,122,'chart tick 0740'),('0744',706,121,''),(None,740,124,'chart tick 0748'),
 (None,755,134,'chart tick 0752'),(None,770,157.5,'chart tick 0756'),('0800',780,175,''),(None,797.5,206,'chart tick 0804'),(None,810,215,'chart tick 0806'),(None,819,226,'chart tick 0812'),
 ('0814',822.5,234,''),(None,815,272,'chart tick 0820'),(None,809,295,'chart tick 0823'),('0826',809,316,''),(None,776,371,'chart tick 0834'),(None,760,400,''),
 ('0850',741,436,''),('0900',694,478,''),('0920',610,499,''),(None,602,523,''),(None,610,530,''),(None,650,528,''),
 (None,675,505,''),('0952',688,448,'turning north after Kurita recall'),('1000',690,395,'end of chart line; time assumed')])
T['JPN_second_cruiser'] = dict(src=SRC+" (second of 'Two Enemy CAs')", conf_anchor='low', pts=[
 ('0901',651,441,''),('0915',634,460,''),(None,660,463,''),(None,690,445,''),(None,735,402,''),(None,774,327,''),
 ('0950',800,300,'retiring NE; time assumed (about 25 kts)')])
T['JPN_destroyers'] = dict(src=SRC+" (enemy light forces)", conf_anchor='medium', pts=[
 ('0715',503,190,''),('0734',552,208,''),(None,575,198,''),(None,590,183,''),(None,602,168,''),(None,625,152,''),
 (None,700,160,'path between 0734 and 0832 is unclear on chart'),('0832',705,215,''),(None,709,232,''),(None,708,252,''),
 (None,700,270,''),('0847',689,286,''),(None,676,300,''),(None,674,310,''),('0907',652,331,''),(None,622,351,''),
 (None,590,370,''),('0925',581,376,'torpedo attack area (0920-0925)'),(None,565,360,''),(None,583,319,''),(None,600,290,''),
 ('1000',667,262,'retiring NE; time assumed (about 25 kts)')])

def build(name, spec):
    pts = [(t, *px2ll(x, y), n) for t, x, y, n in spec['pts']]
    # cumulative distance
    cum = [0.0]
    for i in range(1, len(pts)): cum.append(cum[-1]+nm(pts[i-1][1:3], pts[i][1:3]))
    anchors = [(i, mins(p[0])) for i, p in enumerate(pts) if p[0]]
    # time for every vertex by distance between anchors
    tv = [None]*len(pts)
    for (i, ti), (j, tj) in zip(anchors, anchors[1:]):
        for k in range(i, j+1):
            f = 0 if cum[j] == cum[i] else (cum[k]-cum[i])/(cum[j]-cum[i])
            tv[k] = ti + f*(tj-ti)
    verts = [(tv[i], pts[i][1], pts[i][2], pts[i][3], bool(pts[i][0])) for i in range(len(pts)) if tv[i] is not None]
    rows = []
    t0, t1 = anchors[0][1], anchors[-1][1]
    for m in range(t0, t1+1):
        for k in range(len(verts)-1):
            if verts[k][0] <= m <= verts[k+1][0]: break
        a, b = verts[k], verts[k+1]
        f = 0 if b[0] == a[0] else (m-a[0])/(b[0]-a[0])
        lat = a[1]+f*(b[1]-a[1]); lon = a[2]+f*(b[2]-a[2])
        crs = brg(a[1:3], b[1:3]); spd = nm(a[1:3], b[1:3])/((b[0]-a[0])/60) if b[0] > a[0] else 0
        isanc = any(abs(v[0]-m) < 1e-6 and v[4] for v in verts)
        note = next((v[3] for v in verts if abs(v[0]-m) < 0.5 and v[3]), '')
        x, y = ll2xy(lat, lon)
        rows.append(dict(time_item=hm(m), minutes_after_0000=m, lat_N=round(lat, 5), lon_E=round(lon, 5),
            lat_dm=dm(lat, 'N', 'S'), lon_dm=dm(lon, 'E', 'W'), x_east_m=round(x), y_north_m=round(y),
            course_true=round(crs), speed_kts=round(spd, 1), point='chart time label' if isanc else 'interpolated',
            source=spec['src'], confidence=spec['conf_anchor'] if isanc else ('low' if spec['conf_anchor']=='low' else 'medium-low'),
            note=note))
    return verts, rows

FIELDS = ['time_item','minutes_after_0000','lat_N','lon_E','lat_dm','lon_dm','x_east_m','y_north_m','course_true','speed_kts','point','source','confidence','note']
ALL = {}
for name, spec in T.items():
    verts, rows = build(name, spec); ALL[name] = (verts, rows)
    with open(f"{OUT}/{name}.csv", 'w', newline='') as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)

def at(name, t):
    for r in ALL[name][1]:
        if r['time_item'] == t: return (r['lat_N'], r['lon_E'])

# ---- Gambier Bay: with formation to 0820, 11 kts on formation track to 0845, then dead in water till 0907
form = ALL['Taffy3_formation'][1]
def form_dist_at(m):
    d = 0; prev = None
    for r in form:
        p = (r['lat_N'], r['lon_E'])
        if prev: d += nm(prev, p)
        if r['minutes_after_0000'] == m: return d
        prev = p
def form_pos_at_dist(D):
    d = 0; prev = None
    for r in form:
        p = (r['lat_N'], r['lon_E'])
        if prev:
            s = nm(prev, p)
            if d+s >= D:
                f = (D-d)/s if s else 0
                return (prev[0]+f*(p[0]-prev[0]), prev[1]+f*(p[1]-prev[1])), r['course_true']
            d += s
        prev = p
gb = []
d820 = form_dist_at(mins('0820'))
for m in range(mins('0545'), mins('0907')+1):
    if m <= mins('0820'):
        r = form[m-mins('0545')]; pos = (r['lat_N'], r['lon_E']); crs = r['course_true']; spd = r['speed_kts']; conf='medium-low (formation guide; ignores her station 2.5 kyd off guide)'; pt='formation'
    elif m <= mins('0845'):
        D = d820 + 11*(m-mins('0820'))/60; pos, crs = form_pos_at_dist(D); spd = 11; conf='low (model)'; pt='model: 11 kts on formation track'
    else:
        D = d820 + 11*25/60; pos, crs = form_pos_at_dist(D); spd = 0; conf='low (model)'; pt='model: dead in water'
    x, y = ll2xy(*pos)
    note = {'0820':'hit; one engine (SIB 22)','0845':'dead in water (approx.)','0907':'sinks (c.0900-0911)'}.get(hm(m),'')
    gb.append(dict(time_item=hm(m), minutes_after_0000=m, lat_N=round(pos[0],5), lon_E=round(pos[1],5), lat_dm=dm(pos[0],'N','S'), lon_dm=dm(pos[1],'E','W'),
        x_east_m=round(x), y_north_m=round(y), course_true=crs, speed_kts=spd, point=pt, source='derived from Taffy 3 chart track + SIB 22/Sprague damage times', confidence=conf, note=note))
with open(f"{OUT}/Gambier_Bay.csv", 'w', newline='') as f:
    w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(gb)
ALL['Gambier_Bay'] = (None, gb)

# ---- logged fixes vs reconstruction
fixes = []
def addfix(t, what, lat, lon, src, compare_to, comp_time=None):
    rec = at(compare_to, comp_time or t)
    d = nm(rec, (lat, lon)) if rec else None; b = brg(rec, (lat, lon)) if rec else None
    fixes.append(dict(time_item=t, what=what, lat_N=round(lat,4), lon_E=round(lon,4), source=src, compared_with=f"{compare_to} {comp_time or t}",
                      rec_lat=round(rec[0],4) if rec else '', rec_lon=round(rec[1],4) if rec else '',
                      offset_nm=round(d,1) if d is not None else '', offset_bearing=round(b) if b is not None else ''))
addfix('0814','Taffy 3 own radioed position',11+34/60,126+25/60,'SIB 22 quoting CTU 77.4.2','Taffy3_formation')
addfix('0907','Gambier Bay sinking (Wikipedia/composite plot)',11+31/60,126+12/60,'secondary; SIB 22 p28 composite mark','Gambier_Bay')
addfix('0855','Hoel sinking (own report, from memory)',11+46/60,126+33/60,"Hoel report 15 Nov 1944",'JPN_heavy_cruisers_port_flank')
addfix('0913','Center Force (CTF 77 plot)',11+43/60,126+17/60,'P1-D #53','JPN_main_body','0830')
addfix('0930','Chikuma (combinedfleet TROM)',11+25/60,126+48/60,'TROM, secondary','JPN_heavy_cruisers_port_flank')
# relative checks
r = {}
T3 = at('Taffy3_formation','0834')
def offset(p, b, d):
    x, y = ll2xy(*p); x += d*1852*math.sin(math.radians(b)); y += d*1852*math.cos(math.radians(b))
    return LAT0 + y/1852/60, LON0 + x/(1852*60*math.cos(math.radians(LAT0)))
T2_implied = offset(T3, 120, 18)   # Stump: Taffy 3 bore about 300T, 17-19 mi
fixes.append(dict(time_item='0834', what='Taffy 2 implied by Stump (Taffy 3 bore 300T 17-19 mi)', lat_N=round(T2_implied[0],4), lon_E=round(T2_implied[1],4), source='SIB 22', compared_with='Stump logged 0841 11-13N 126-52E', rec_lat=round(11+13/60,4), rec_lon=round(126+52/60,4), offset_nm=round(nm(T2_implied,(11+13/60,126+52/60)),1), offset_bearing=''))
fixes.append(dict(time_item='0834', what='Taffy 2 implied (same)', lat_N=round(T2_implied[0],4), lon_E=round(T2_implied[1],4), source='SIB 22', compared_with='Stump corrected 0800 11-13.5N 126-32.5E', rec_lat=round(11+13.5/60,4), rec_lon=round(126+32.5/60,4), offset_nm=round(nm(T2_implied,(11+13.5/60,126+32.5/60)),1), offset_bearing=''))
E828 = offset(T2_implied, 339, 19)   # Natoma Bay radar 0828
fixes.append(dict(time_item='0828', what='Enemy by Natoma Bay radar 339T 19 mi, from implied Taffy 2', lat_N=round(E828[0],4), lon_E=round(E828[1],4), source='Natoma Bay war diary', compared_with='JPN_main_body 0828', rec_lat=round(at('JPN_main_body','0828')[0],4), rec_lon=round(at('JPN_main_body','0828')[1],4), offset_nm=round(nm(E828, at('JPN_main_body','0828')),1), offset_bearing=round(brg(at('JPN_main_body','0828'),E828))))
E916 = offset(T2_implied, 296, 18.5)
fixes.append(dict(time_item='0916', what='Enemy main force by Natoma Bay radar 296T 18.5 mi, from implied Taffy 2 (Taffy 2 drift ignored)', lat_N=round(E916[0],4), lon_E=round(E916[1],4), source='Natoma Bay war diary', compared_with='JPN_heavy_cruisers_port_flank 0916', rec_lat=round(at('JPN_heavy_cruisers_port_flank','0916')[0],4), rec_lon=round(at('JPN_heavy_cruisers_port_flank','0916')[1],4), offset_nm=round(nm(E916, at('JPN_heavy_cruisers_port_flank','0916')),1), offset_bearing=round(brg(at('JPN_heavy_cruisers_port_flank','0916'),E916))))
# Japanese own positions, USSBS Campaigns App. 89 (1YB battle summary), from Suluan light 10-45.3N 125-57.9E
SUL = (10.75569, 125.96570)
Y0600 = offset(SUL, 358, 80); Y0645 = offset(SUL, 357, 60); T3j = offset(Y0645, 121, 37/1.852); Y1148 = offset(SUL, 8, 47)
mbp = at('JPN_main_body','0650')
fixes.append(dict(time_item='0645', what='Yamato own position (357T 60 mi from Suluan light)', lat_N=round(Y0645[0],4), lon_E=round(Y0645[1],4), source='USSBS App. 89 (1YB summary)', compared_with='JPN_main_body 0650', rec_lat=round(mbp[0],4), rec_lon=round(mbp[1],4), offset_nm=round(nm(mbp,Y0645),1), offset_bearing=round(brg(mbp,Y0645))))
t3p = at('Taffy3_formation','0645')
fixes.append(dict(time_item='0645', what='Taffy 3 as sighted from Yamato (121T 37 km)', lat_N=round(T3j[0],4), lon_E=round(T3j[1],4), source='USSBS App. 89', compared_with='Taffy3_formation 0645', rec_lat=round(t3p[0],4), rec_lon=round(t3p[1],4), offset_nm=round(nm(t3p,T3j),1), offset_bearing=round(brg(t3p,T3j))))
us1145 = (11+43/60, 126+12/60)
fixes.append(dict(time_item='1148', what='Yamato own position (008T 47 mi from Suluan light)', lat_N=round(Y1148[0],4), lon_E=round(Y1148[1],4), source='USSBS App. 89', compared_with='US plane fix of Center Force 1145 (P1-D #25)', rec_lat=round(us1145[0],4), rec_lon=round(us1145[1],4), offset_nm=round(nm(us1145,Y1148),1), offset_bearing=round(brg(us1145,Y1148))))
fixes.append(dict(time_item='0600', what='Yamato own position (358T 80 mi from Suluan light)', lat_N=round(Y0600[0],4), lon_E=round(Y0600[1],4), source='USSBS App. 89', compared_with='', rec_lat='', rec_lon='', offset_nm='', offset_bearing=''))
# Butler radar 0653: enemy 290T 33000 yd from Butler at 6000 yd 207T from formation centre
c = at('Taffy3_formation','0653'); bu = offset(c, 207, 6000/2025.4); e = offset(bu, 290, 33000/2025.4)
mb = at('JPN_main_body','0653')
fixes.append(dict(time_item='0653', what='Enemy by Butler radar 290T 33,000 yd (Butler on station 6207)', lat_N=round(e[0],4), lon_E=round(e[1],4), source='Butler report I p.5', compared_with='JPN_main_body 0653', rec_lat=round(mb[0],4), rec_lon=round(mb[1],4), offset_nm=round(nm(e,mb),1), offset_bearing=round(brg(mb,e))))
# 0545-0645 leg vs logged 350 at 14 kts
a, b = at('Taffy3_formation','0545'), at('Taffy3_formation','0645')
print('0545-0645 leg: course %.0f, %.1f kts' % (brg(a,b), nm(a,b)))
FF = ['time_item','what','lat_N','lon_E','source','compared_with','rec_lat','rec_lon','offset_nm','offset_bearing']
with open(f"{OUT}/Samar_fix_check.csv", 'w', newline='') as f:
    w = csv.DictWriter(f, FF); w.writeheader(); w.writerows(fixes)
for fx in fixes: print(fx['time_item'], fx['what'][:60], fx['offset_nm'], fx['offset_bearing'])
for k in ['0645','0720','0814','0830','0900','0940','1052','1146','1258']:
    p = at('Taffy3_formation',k); print('T3',k, dm(p[0],'N','S'), dm(p[1],'E','W'))
# speeds summary
for name,(v,rows) in ALL.items():
    sp=[r['speed_kts'] for r in rows if r['speed_kts']]
    print(name, len(rows), 'rows; speed range', min(sp), max(sp))

# ---- plot
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image
import numpy as np
fig, axes = plt.subplots(1, 2, figsize=(20, 11))
img = np.array(Image.open(IMG).convert('L'))
colors = {'Taffy3_formation':'#1f4e9e','Gambier_Bay':'#2aa1d8','JPN_main_body':'#b2182b','JPN_heavy_cruisers_port_flank':'#e66101','JPN_second_cruiser':'#fdb863','JPN_destroyers':'#7b3294'}
labels = {'Taffy3_formation':'Taffy 3 (guide)','Gambier_Bay':'Gambier Bay from 0815 (model)','JPN_main_body':'Japanese main body (times assumed)','JPN_heavy_cruisers_port_flank':'Japanese heavy cruisers, port flank','JPN_second_cruiser':'second cruiser (low)','JPN_destroyers':'Japanese destroyers'}
ax = axes[0]
ax.imshow(img, cmap='gray', alpha=0.55)
# inverse: lat/lon -> px
def ll2px(lat, lon):
    def inv(v, tab):
        tab = sorted(tab, key=lambda t: t[1])
        for i in range(len(tab)-1):
            if tab[i][1] <= v <= tab[i+1][1] or i == len(tab)-2:
                a, b = tab[i], tab[i+1]; return a[0]+(v-a[1])*(b[0]-a[0])/(b[1]-a[1])
    return inv(lon, LON), inv(lat, LAT)
ORDER = ['Gambier_Bay','JPN_main_body','JPN_heavy_cruisers_port_flank','JPN_second_cruiser','JPN_destroyers','Taffy3_formation']
def shown(name):
    rows = ALL[name][1]
    return [r for r in rows if r['minutes_after_0000'] >= 495] if name == 'Gambier_Bay' else rows
for name in ORDER:
    rows = shown(name)
    xs, ys = zip(*[ll2px(r['lat_N'], r['lon_E']) for r in rows])
    ax.plot(xs, ys, '-', color=colors[name], lw=2, label=labels[name])
ax.set_title('Check: digitized tracks over the COMINCH track chart (SIB 22, p.27)')
ax.set_xlim(380, 1013); ax.set_ylim(880, 0); ax.legend(loc='lower left', fontsize=8); ax.set_xticks([]); ax.set_yticks([])
ax = axes[1]
for name in ORDER:
    rows = shown(name)
    lons = [r['lon_E'] for r in rows]; lats = [r['lat_N'] for r in rows]
    ax.plot(lons, lats, '-', color=colors[name], lw=3 if name=='Taffy3_formation' else 2, label=labels[name])
    for r in rows:
        if r['minutes_after_0000'] % 15 == 0 and name in ('Taffy3_formation','JPN_heavy_cruisers_port_flank','JPN_destroyers','JPN_main_body'):
            ax.plot(r['lon_E'], r['lat_N'], 'o', color=colors[name], ms=3)
            if r['minutes_after_0000'] % 30 == 0: ax.annotate(r['time_item'], (r['lon_E'], r['lat_N']), fontsize=7, color=colors[name], xytext=(3,3), textcoords='offset points')
mk = {'Taffy 3 own radioed':'s','Gambier Bay':'X','Hoel':'D','Center Force (CTF 77':'^','Chikuma':'v','Enemy by Natoma Bay radar 339':'P','Enemy main force by Natoma':'P','Enemy by Butler':'*','Taffy 2 implied by':'h','Yamato own':'s','Taffy 3 as sighted':'d'}
for fx in fixes:
    if fx['what'].startswith('Taffy 2 implied (same)'): continue
    m = next((v for k,v in mk.items() if fx['what'].startswith(k)), 'o')
    ax.plot(fx['lon_E'], fx['lat_N'], m, color='k', ms=8, mfc='none', mew=1.5)
    ax.annotate(f"{fx['time_item']} {fx['what'].split('(')[0].strip()[:34]}", (fx['lon_E'], fx['lat_N']), fontsize=7, xytext=(5,-9), textcoords='offset points')
ax.plot(126+32.5/60, 11+13.5/60, 'h', color='gray', ms=8); ax.annotate('0800 Taffy 2 (Stump, corrected)', (126+32.5/60, 11+13.5/60), fontsize=7, color='gray', xytext=(5,3), textcoords='offset points')
ax.plot(126+49/60, 11+13/60, 'h', color='gray', ms=8, mfc='none'); ax.annotate('0800 Taffy 2 (Stump, logged)', (126+49/60, 11+13/60), fontsize=7, color='gray', xytext=(5,3), textcoords='offset points')
ax.set_aspect(1/math.cos(math.radians(11.5))); ax.grid(alpha=0.3)
ax.set_xlabel('Longitude E'); ax.set_ylabel('Latitude N')
ax.set_title('Reconstructed tracks (chart frame) and logged fixes (black outlines)')
ax.legend(loc='lower left', fontsize=8)
fig.suptitle('Battle off Samar, 25 Oct 1944: tracks digitized from the COMINCH Taffy 3 track chart', fontsize=14)
fig.tight_layout(); fig.savefig(f"{OUT}/Samar_tracks_plot.png", dpi=130)
print('done')
