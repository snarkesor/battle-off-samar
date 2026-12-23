import csv, json, os, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
TR=os.path.dirname(os.path.abspath(__file__))
def rd(fn,t0=None,t1=None):
    xs,ys,ts=[],[],[]
    for r in csv.DictReader(open(f'{TR}/{fn}')):
        m=int(r['minutes_after_0000'])
        if (t0 and m<t0) or (t1 and m>t1): continue
        xs.append(float(r['x_east_m'])/1852); ys.append(float(r['y_north_m'])/1852); ts.append(m)
    return xs,ys,ts
fig,ax=plt.subplots(figsize=(11,11))
cur=[('Taffy3_formation.csv','Taffy 3 (SIB 22 p27)','tab:blue'),('JPN_main_body.csv','Main body (p27)','tab:red'),
     ('JPN_heavy_cruisers_port_flank.csv','Cruisers (p27)','tab:orange'),('JPN_destroyers.csv','Destroyers (p27)','tab:purple')]
new=[('App94_Taffy3_carriers.csv','Carriers (App. 94)','tab:blue'),('App94_Yamato.csv','Yamato (App. 94)','darkred'),
     ('App94_Kongo.csv','Kongo (App. 94)','red'),('App94_Haruna.csv','Haruna (App. 94)','salmon')]
for fn,lab,c in cur:
    x,y,t=rd(fn,400,560); ax.plot(x,y,'-',color=c,lw=1.5,alpha=.45,label=lab)
for fn,lab,c in new:
    x,y,t=rd(fn); ax.plot(x,y,'--',color=c,lw=2,label=lab)
    for xi,yi,ti in zip(x,y,t):
        if ti%30==0: ax.plot(xi,yi,'o',color=c,ms=4); ax.annotate(f'{ti//60:02d}{ti%60:02d}',(xi,yi),fontsize=7,color=c,xytext=(3,3),textcoords='offset points')
pts=list(csv.DictReader(open(f'{TR}/App94_digitized_points.csv')))
for r in pts:
    if r['unit'] in ('Chikuma','Tone','Chokai','Haguro','Light_forces'):
        x=float(r['x_east_m'])/1852; y=float(r['y_north_m'])/1852
        ax.plot(x,y,'s',color='darkorange' if r['unit']!='Light_forces' else 'purple',ms=5)
        ax.annotate(f"{r['unit'].replace('Light_forces','DD')} {r['time_item']}",(x,y),fontsize=7,xytext=(3,-8),textcoords='offset points')
for fn,c in [('Taffy3_formation.csv','tab:blue'),('JPN_main_body.csv','tab:red'),('JPN_heavy_cruisers_port_flank.csv','tab:orange')]:
    x,y,t=rd(fn,400,560)
    for xi,yi,ti in zip(x,y,t):
        if ti%30==0: ax.plot(xi,yi,'x',color=c,ms=6,alpha=.6); ax.annotate(f'{ti//60:02d}{ti%60:02d}',(xi,yi),fontsize=6,color=c,alpha=.7,xytext=(-24,-9),textcoords='offset points')
ax.set_aspect('equal'); ax.grid(alpha=.3)
ax.set_xlabel('nm east of 126-00E'); ax.set_ylabel('nm north of 11-30N')
ax.set_title('Battle off Samar: current tracks (solid, x = half-hour marks) vs USSBS App. 94 (dashed, dots = half-hour marks)\nsquares = App. 94 cruiser and light-force symbols with printed times',fontsize=9)
ax.legend(fontsize=8,loc='lower left'); plt.tight_layout(); plt.savefig(f'{TR}/Samar_app94_plot.png',dpi=130)
