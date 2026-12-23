# Re-times JPN_heavy_cruisers_port_flank.csv 0800-0900 to an even speed along the same drawn path.
# Run after build_tracks.py (which writes the original SIB 22 p27 tick timing), then rerun build_escorts.py.
import csv, math, sys
fn=sys.argv[1] if len(sys.argv)>1 else 'JPN_heavy_cruisers_port_flank.csv'
T0,T1=480,540
rs=list(csv.DictReader(open(fn))); cols=list(rs[0].keys()); d={int(r['minutes_after_0000']):r for r in rs}
LAT0,LON0=11.5,126.0; COS=math.cos(math.radians(LAT0)); NM=1852
def ll(x,y): return LAT0+y/NM/60, LON0+x/(NM*60*COS)
def dm(v,h): dd=int(v); mm=(v-dd)*60; return f"{dd}-{mm:04.1f}{h}"
pts=[(float(d[m]['x_east_m']),float(d[m]['y_north_m'])) for m in range(T0,T1+1)]
cum=[0]
for a,b in zip(pts,pts[1:]): cum.append(cum[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
L=cum[-1]; sp=L/NM/((T1-T0)/60)
def at(s):
    for i in range(len(cum)-1):
        if cum[i]<=s<=cum[i+1]:
            f=(s-cum[i])/(cum[i+1]-cum[i]) if cum[i+1]>cum[i] else 0
            return (pts[i][0]+(pts[i+1][0]-pts[i][0])*f, pts[i][1]+(pts[i+1][1]-pts[i][1])*f)
    return pts[-1]
new={m:at(L*(m-T0)/(T1-T0)) for m in range(T0,T1+1)}
for m in range(T0,T1+1):
    r=d[m]; x,y=new[m]; la,lo=ll(x,y); nx,ny=new[min(m+1,T1)]; px,py=new[max(m-1,T0)]
    r.update(lat_N=round(la,5),lon_E=round(lo,5),lat_dm=dm(la,'N'),lon_dm=dm(lo,'E'),x_east_m=round(x),y_north_m=round(y),
             course_true=round(math.degrees(math.atan2(nx-px,ny-py))%360),speed_kts=round(sp,1))
    if T0<m<T1 and r['point']!='re-timed (even speed)':
        r['point']='re-timed (even speed)'
        r['note']=((r.get('note') or '')+' 0800-0900 re-timed to an even speed along the same path (USSBS App. 94 check)').strip()
with open(fn,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); [w.writerow(r) for r in rs]
print('even speed %.1f kts over %.1f nm'%(sp,L/NM))
