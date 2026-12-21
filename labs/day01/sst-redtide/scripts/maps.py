import sys, json, re, glob, numpy as np, pandas as pd, xarray as xr, matplotlib, shapefile, matplotlib.dates
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import os, importlib.util
# 한글 글꼴: pip install koreanize-matplotlib 에 들어 있는 나눔고딕을 import 없이 경로만 찾아 쓴다
FD=os.path.join(os.path.dirname(importlib.util.find_spec("koreanize_matplotlib").origin),"fonts")+"/"
for f in glob.glob(FD+"*.ttf"): fm.fontManager.addfont(f)
plt.rcParams["font.family"]="NanumGothic"; plt.rcParams["axes.unicode_minus"]=False
mode, out = sys.argv[1], sys.argv[2]
VR = (4,31)
STATIC = mode=="static"
W,E,S,N = 124.0,131.5,32.0,38.5
s = xr.open_dataset("inputs/sst_korea_2024.nc")["sst"].load()
def lines(path):
    gj=json.load(open(path)); res=[]
    for ft in gj["features"]:
        g=ft["geometry"]; parts=g["coordinates"] if g["type"]=="MultiLineString" else [g["coordinates"]]
        for p in parts:
            a=np.array(p)
            if ((a[:,0]>W)&(a[:,0]<E)&(a[:,1]>S)&(a[:,1]<N)).any(): res.append((ft["properties"].get("name"),a))
    return res
coast=lines("inputs/gis/coastline_korea.geojson"); rivers=lines("inputs/gis/rivers_korea.geojson")
def dms(v):
    n=[float(x) for x in re.findall(r"[\d.]+",v)]; n+= [0]*(3-len(n)); return n[0]+n[1]/60+n[2]/3600
r=shapefile.Reader("inputs/gis/ports/fishing_ports_kcg.shp", encoding="euc_kr")
ports=np.array([(dms(x[8]),dms(x[7])) for x in r.records()])
aq=pd.read_csv("inputs/gis/buan_aquaculture_licenses.csv")
aq=aq[["위치정보_경도","위치정보_위도"]].apply(pd.to_numeric,errors="coerce").dropna()
# 주요 연안 산업단지: 대략 위치(수동 입력, 검증 필요)
ind={"시화·반월":(126.73,37.31),"대산":(126.40,36.98),"당진":(126.69,36.98),"군산":(126.62,35.96),
     "여수":(127.68,34.83),"광양":(127.72,34.92),"창원":(128.67,35.20),"녹산":(128.86,35.09),
     "거제 옥포":(128.69,34.89),"온산":(129.35,35.43),"울산미포":(129.38,35.50),"포항":(129.39,35.99)}
OFF={"시화·반월":(0.10,0.10,"left"),"대산":(-0.15,0.18,"right"),"당진":(0.15,0.15,"left"),"군산":(-0.15,0.12,"right"),
     "여수":(-0.25,-0.30,"right"),"광양":(-0.20,0.30,"right"),"창원":(-0.30,0.25,"right"),"녹산":(0.15,0.30,"left"),
     "거제 옥포":(-0.15,-0.35,"right"),"온산":(0.25,-0.20,"left"),"울산미포":(0.25,0.10,"left"),"포항":(0.15,0.05,"left")}
# 주요 하구 (대략 위치, 수동 입력)
MOUTH={"한강·임진강":(126.55,37.75),"아산만(안성천)":(126.90,36.98),"삽교천":(126.83,36.89),"금강":(126.72,36.02),
       "만경강":(126.62,35.88),"동진강":(126.60,35.79),"영산강":(126.44,34.79),"탐진강":(126.88,34.63),
       "섬진강":(127.77,34.96),"낙동강":(128.95,35.08),"태화강":(129.37,35.54),"형산강":(129.38,36.04)}
MOFF={"한강·임진강":(-0.1,0.12,"right"),"아산만(안성천)":(0.12,0.0,"left"),"삽교천":(0.15,-0.12,"left"),"금강":(0.2,0.12,"left"),
      "만경강":(0.25,0.02,"left"),"동진강":(0.25,-0.1,"left"),"영산강":(-0.25,0.15,"right"),"탐진강":(0.0,-0.25,"center"),
      "섬진강":(0.05,0.38,"center"),"낙동강":(0.05,-0.28,"left"),"태화강":(-0.3,0.08,"right"),"형산강":(-0.3,0.08,"right")}
# 해류 개념도(실측 아님)
cur=[("대마난류",[(126.3,32.2),(128.0,33.6),(129.3,34.6),(129.9,35.6)]),
     ("동한난류",[(129.9,35.6),(129.9,36.6),(130.2,37.8)]),
     ("황해난류(겨울)",[(125.0,32.4),(124.6,34.0),(124.5,35.8)]),
     ("서해 연안류",[(126.0,37.2),(125.9,36.0),(126.1,34.6)])]
LBL={"동한난류":(130.05,36.9),"대마난류":(127.9,33.25),"서해 연안류":(125.3,36.3),"황해난류(겨울)":(124.15,33.6)}
def draw(ax, t=None, field=None):
    global CL
    CL=[25] if not STATIC else list(np.arange(np.ceil(VR[0]),VR[1],1.0))
    m=ax.pcolormesh(s.lon,s.lat,field,shading="nearest",cmap=plt.get_cmap("turbo").with_extremes(bad="#eeeeee"),vmin=VR[0],vmax=VR[1])
    ax.contour(s.lon,s.lat,field,levels=CL,colors="white",linewidths=1.0)
    for _,a in coast: ax.plot(a[:,0],a[:,1],color="k",lw=0.6)
    for nm,a in rivers: ax.plot(a[:,0],a[:,1],color="#1f5fbf",lw=1.0)
    ax.scatter(ports[:,0],ports[:,1],marker="^",s=14,c="#ffffff",edgecolors="k",linewidths=0.5,label="항·포구 (해경)",zorder=4)
    ax.scatter(aq.iloc[:,0],aq.iloc[:,1],s=4,c="#00a650",label="양식어업 면허 (부안군만)",zorder=4)
    for k,(x,y) in ind.items():
        ax.scatter(x,y,marker="*",s=110,c="#8e24aa",edgecolors="white",linewidths=0.6,zorder=5)
        dx,dy,ha=OFF.get(k,(0.08,0.05,"left"))
        ax.annotate(k,(x,y),xytext=(x+dx,y+dy),fontsize=7.5,color="#4a0072",ha=ha,va="center",zorder=6,
                    bbox=dict(fc="white",ec="none",alpha=0.75,pad=0.6),
                    arrowprops=dict(arrowstyle="-",color="#4a0072",lw=0.5) if abs(dx)+abs(dy)>0.2 else None)
    ax.scatter([],[],marker="*",s=80,c="#8e24aa",label="주요 연안 산업단지 (대략 위치)")
    for nm,pts in cur:
        p=np.array(pts); ax.plot(p[:-1,0],p[:-1,1],color="k",lw=1.6,ls="--",zorder=5)
        ax.annotate("",xy=p[-1],xytext=p[-2],arrowprops=dict(arrowstyle="-|>",color="k",lw=1.6,ls="--"),zorder=5)
        lx,ly=LBL.get(nm,(p[1,0]+0.08,p[1,1]-0.15)); ax.text(lx,ly,nm,fontsize=8,fontweight="bold",zorder=6,bbox=dict(fc="white",ec="none",alpha=0.6,pad=0.5))
    for k,(x,y) in MOUTH.items():
        ax.scatter(x,y,marker="o",s=36,c="#1f5fbf",edgecolors="white",linewidths=0.8,zorder=6)
        dx,dy,ha=MOFF[k]
        ax.annotate(k,(x,y),xytext=(x+dx,y+dy),fontsize=7,color="#0d3b80",ha=ha,va="center",zorder=6,
                    bbox=dict(fc="#e8f0ff",ec="none",alpha=0.8,pad=0.5),arrowprops=dict(arrowstyle="-",color="#0d3b80",lw=0.5))
    ax.scatter([],[],marker="o",s=30,c="#1f5fbf",edgecolors="white",label="주요 하구 (대략 위치)")
    ax.plot([],[],color="k",ls="--",label="해류 개념도 (실측 아님)"); ax.plot([],[],color="#1f5fbf",label="주요 하천만 (Natural Earth)")
    ax.add_patch(plt.Rectangle((129.0,34.5),0.25,0.25,fill=False,ec="k",lw=1.5,zorder=6))
    ax.set(xlim=(W,E),ylim=(S,N),aspect="equal",xlabel="경도 (°E)",ylabel="위도 (°N)")
    return m
if mode=="static":
    fig,ax=plt.subplots(figsize=(9,8),dpi=100)
    f=s.sel(time=slice("2024-08-01","2024-08-31")).mean("time")
    VR=tuple(np.round(np.nanpercentile(f.values,[2,98]),1))
    m=draw(ax,field=f); ax.set_title("2024년 8월 평균 해수면 온도와 연안 시설 (흰 선 = 1°C 간격 등온선)")
    fig.colorbar(m,ax=ax,label="해수면 온도 (°C)",shrink=0.8); ax.legend(loc="lower right",fontsize=8,framealpha=0.85)
    fig.tight_layout(); fig.savefig(out,dpi=130)
else:
    EV=json.load(open("results/bloom_signals_2024.json"))
    wq=pd.read_csv("inputs/water_quality_2024_daily.csv")
    wq["date"]=pd.to_datetime(wq["date"].astype(str))
    STN={"광양망덕":(127.765,34.985),"광양초남":(127.660,34.950),"시화조력":(126.610,37.310),"마산삼귀":(128.580,35.185)}
    COL={"광양망덕":"#d81b60","광양초남":"#8e24aa","시화조력":"#1e88e5","마산삼귀":"#43a047"}
    fig=plt.figure(figsize=(9,11.2),dpi=100)
    gs=fig.add_gridspec(3,1,height_ratios=[4.2,1.15,1.15],hspace=0.16)
    ax=fig.add_subplot(gs[0]); tx_=fig.add_subplot(gs[1]); bx=fig.add_subplot(gs[2],sharex=tx_)
    m=draw(ax,field=s.isel(time=0)); cb=fig.colorbar(m,ax=ax,label="해수면 온도 (°C, 연중 고정)",shrink=0.85,pad=0.02,ticks=range(4,32,2))
    for nm,(x,y) in STN.items():
        ax.scatter(x,y,marker="D",s=46,c=COL[nm],edgecolors="white",linewidths=1.2,zorder=7)
    ax.scatter([],[],marker="D",s=40,c="gray",edgecolors="white",label="수질 측정 정점 (아래 그래프 색)")
    ax.scatter([],[],s=200,facecolors="none",edgecolors="red",linewidths=2.5,label="클로로필·남조류 급증 (평균+2σ, 적조·녹조 의심)")
    ax.legend(loc="lower right",fontsize=7.5,framealpha=0.9)
    days=pd.date_range("2024-01-01","2024-12-31")
    # 가운데: 정점 위치의 위성 수온 (연중 고정 축)
    sea0=s.isel(time=0).notnull().values; la2,lo2=np.meshgrid(s.lat.values,s.lon.values,indexing="ij")
    for nm,(x,y) in STN.items():
        dd=np.where(sea0,(la2-y)**2+(lo2-x)**2,np.inf); i_,j_=np.unravel_index(np.argmin(dd),dd.shape)
        tx_.plot(days,s[:,i_,j_].values,lw=1.4,color=COL[nm],label=nm)
    tx_.axhline(25,color="#b44419",ls="--",lw=1); tx_.text(days[3],25.6,"25°C",fontsize=8,color="#b44419")
    tx_.set_ylim(0,32); tx_.set_ylabel("정점 수온 (°C)",fontsize=9); tx_.grid(alpha=0.3); tx_.tick_params(labelsize=8,labelbottom=False)
    tx_.legend(loc="upper left",fontsize=7.5,ncol=4,framealpha=0.9)
    tline=tx_.axvline(days[0],color="k",lw=1.5)
    # 아래: 정점별 클로로필a 일평균
    for nm in STN:
        sub=wq[wq.stnpnt_korean_nm==nm].set_index("date")["clrpla"].reindex(days)
        if sub.notna().sum()<10: continue
        bx.plot(sub.index,sub.values,"o-",ms=2.5,lw=1.2,color=COL[nm],label=nm)
        evd=[pd.Timestamp(e[3]) for e in EV if e[0]==nm]
        bx.scatter(evd,sub.reindex(evd).values,s=70,facecolors="none",edgecolors="red",linewidths=1.8,zorder=5)
    have=wq.groupby("date").size().reindex(days).notna()
    last=wq["date"].max()
    bx.set_yscale("log"); bx.set_ylim(0.3,300)
    miss=~have
    if miss.any():
        for a,b_ in zip(*[days[np.flatnonzero(np.diff(np.r_[0,miss.values.astype(int),0])==1)], days[np.flatnonzero(np.diff(np.r_[0,miss.values.astype(int),0])==-1)-1]]):
            if (b_-a).days>=2: bx.axvspan(a,b_+pd.Timedelta(days=1),color="#eeeeee",zorder=0)
    bx.set_xlim(days[0],days[-1]); bx.set_ylabel("클로로필a (㎍/L)",fontsize=9)
    bx.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m월")); bx.tick_params(labelsize=8)
    pass; bx.grid(alpha=0.3)
    vline=bx.axvline(days[0],color="k",lw=1.5)
    fig.subplots_adjust(left=0.08,right=0.97,top=0.965,bottom=0.035)
    mesh=m; title=ax.set_title(""); cs=[None]; rings=[]
    ONLY=os.environ.get("ONLY")
    for i,t in enumerate(s.time.values):
        if ONLY and str(i) not in ONLY.split(","): continue
        f=s.isel(time=i); mesh.set_array(f.values.ravel())
        lo,hi=4,31
        for r_ in rings: r_.remove()
        rings=[]; day=pd.Timestamp(t)
        for nm,x,y,d,lab in EV:
            dd=abs((pd.Timestamp(d)-day).days)
            if dd<=3 and nm in STN:
                rings.append(ax.scatter(x,y,s=900-150*dd,facecolors="none",edgecolors="red",linewidths=3-0.5*dd,zorder=8))
                tx,ty=(x-0.9,y+0.75) if nm.startswith("광양") else (x+0.45,y+0.35)
                if nm=="광양초남": tx,ty=x-1.6,y+0.45
                if nm.startswith("마산"): tx,ty=x-1.5,y+0.9
                rings.append(ax.annotate(f"{nm} {lab.split('(')[0]}",(x,y),xytext=(tx,ty),fontsize=9,color="#b71c1c",fontweight="bold",zorder=9,
                    bbox=dict(fc="white",ec="#b71c1c",alpha=0.9,pad=2),arrowprops=dict(arrowstyle="-",color="#b71c1c",lw=1)))
        if cs[0] is not None: cs[0].remove()
        cs[0]=ax.contour(s.lon,s.lat,f,levels=np.arange(6,31,2),colors="white",linewidths=0.6)
        vline.set_xdata([day,day]); tline.set_xdata([day,day])
        title.set_text(f"{day:%Y-%m-%d}  해수면 온도와 연안 시설 (흰 선 = 2°C 등온선)")
        fig.savefig(f"{out}/g{i:03d}.png",dpi=int(os.environ.get("DPI","100")))
