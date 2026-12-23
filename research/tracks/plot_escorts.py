import csv, math, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT=sys.argv[1]
def load(n): return list(csv.DictReader(open(f"{OUT}/{n}.csv")))
main={'Taffy3_formation':('#1f4e9e','Taffy 3 guide (chart)',3),'JPN_main_body':('#b2182b','Japanese main body (times assumed)',2),
 'JPN_heavy_cruisers_port_flank':('#e66101','Japanese heavy cruisers',2),'JPN_destroyers':('#7b3294','Japanese destroyers',2),
 'JPN_second_cruiser':('#fdb863','second cruiser',1.5),'Gambier_Bay':('#2aa1d8','Gambier Bay (model)',2)}
esc={'Heermann':('#1a9850','Heermann (own track diagram)','-'),'Johnston':('#66bd63','Johnston (modeled)','--'),'Hoel':('#006837','Hoel (modeled)','--'),
 'Samuel_B_Roberts':('#a6761d','Samuel B. Roberts (modeled)','--'),'John_C_Butler':('#666666','John C. Butler (modeled)','--'),
 'Raymond':('#e7298a','Raymond (modeled)','--'),'Dennis':('#d95f02','Dennis (modeled)','--')}
fig,axes=plt.subplots(1,2,figsize=(22,12))
for ax,(t0,t1,title) in zip(axes,[(345,790,'Whole morning, 0545-1310'),(405,575,'The surface action, 0645-0935 (dots every 15 min, labels every 30)')]):
    for n,(c,l,w) in main.items():
        R=[r for r in load(n) if t0<=int(r['minutes_after_0000'])<=t1]
        if n=='Gambier_Bay': R=[r for r in R if int(r['minutes_after_0000'])>=495]
        if not R: continue
        ax.plot([float(r['lon_E']) for r in R],[float(r['lat_N']) for r in R],'-',color=c,lw=w,label=l)
        for r in R:
            m=int(r['minutes_after_0000'])
            if m%15==0 and t1-t0<300: ax.plot(float(r['lon_E']),float(r['lat_N']),'o',color=c,ms=3)
            if m%30==0 and t1-t0<300 and n in ('Taffy3_formation','JPN_heavy_cruisers_port_flank'): ax.annotate(r['time_item'],(float(r['lon_E']),float(r['lat_N'])),fontsize=7,color=c,xytext=(3,3),textcoords='offset points')
    for n,(c,l,ls) in esc.items():
        R=[r for r in load(n) if t0<=int(r['minutes_after_0000'])<=t1]
        if not R: continue
        ax.plot([float(r['lon_E']) for r in R],[float(r['lat_N']) for r in R],ls,color=c,lw=1.8,label=l)
        last=R[-1]; ax.plot(float(last['lon_E']),float(last['lat_N']),'x' if n in('Johnston','Hoel','Samuel_B_Roberts') and int(last['minutes_after_0000'])<=t1 else '>',color=c,ms=9,mew=2)
        for r in R:
            m=int(r['minutes_after_0000'])
            if m%15==0 and t1-t0<300: ax.plot(float(r['lon_E']),float(r['lat_N']),'.',color=c,ms=5)
            if m%30==0 and t1-t0<300: ax.annotate(r['time_item'],(float(r['lon_E']),float(r['lat_N'])),fontsize=6,color=c,xytext=(3,-8),textcoords='offset points')
    ax.set_aspect(1/math.cos(math.radians(11.5))); ax.grid(alpha=0.3); ax.set_title(title)
    ax.set_xlabel('Longitude E'); ax.set_ylabel('Latitude N')
axes[0].legend(loc='lower left',fontsize=8)
axes[1].set_xlim(125.85,126.55); axes[1].set_ylim(11.2,11.98)
fig.suptitle('Battle off Samar, 25 Oct 1944: escorts added (x = sank). Dashed = modeled from report times and ranges; solid green = Heermann\'s own track diagram',fontsize=13)
fig.tight_layout(); fig.savefig(f"{OUT}/Samar_escorts_plot.png",dpi=120)
