import sys, os, glob, json, numpy as np, pandas as pd, xarray as xr, plotly
OUT=sys.argv[1]
st=pd.read_csv("inputs/water_quality_2024_daily.csv")
st["date"]=pd.to_datetime(st["date"].astype(str))
# 정점 대략 좌표 (API에 좌표 없음, 지명 기준 수동 입력)
LOC={"마산봉암":(128.585,35.228),"마산양덕":(128.573,35.214),"마산삼귀":(128.580,35.185),
     "광양망덕":(127.765,34.985),"광양초남":(127.660,34.950),"시화조력":(126.610,37.310),"시화반월":(126.700,37.300)}
VARS={"wtrtmp":"수온(현장, °C)","salnt":"염분(psu)","doxy":"용존산소(mg/L)","clrpla":"클로로필a(µg/L)","totn":"총질소(mg/L)",
      "totp":"총인(mg/L)","no3n":"질산성질소(mg/L)","nh4n":"암모니아성질소(mg/L)","po4p":"인산성인(mg/L)","cyanbtr":"남조류(지표)",
      "choxdm":"COD(mg/L)","prcpt_qy":"강수량(mm, 평균)","sst":"위성 수온 OISST(°C)"}
ds=xr.open_dataset("inputs/sst_korea_2024.nc")["sst"].load()
# 각 정점에서 가장 가까운 '바다' 격자
sea=ds.isel(time=0).notnull()
lat2,lon2=np.meshgrid(ds.lat.values,ds.lon.values,indexing="ij")
stations=[]
for name,(x,y) in LOC.items():
    d=np.where(sea.values,(lat2-y)**2+(lon2-x)**2,np.inf); i,j=np.unravel_index(np.argmin(d),d.shape)
    ser=ds[:,i,j].to_series()
    sub=st[st.stnpnt_korean_nm==name].set_index("date").sort_index()
    if sub.empty: continue
    df=pd.DataFrame(index=pd.date_range("2024-01-01","2024-12-31"))
    for v in VARS:
        if v=="sst": df[v]=ser.reindex(df.index)
        elif v in sub: df[v]=sub[v].reindex(df.index)
    # 적조·녹조 의심: 클로로필a가 그 정점 평균+2σ 초과 / 남조류 지표 평균+2σ 초과
    ev=[]
    for v,lab in [("clrpla","클로로필 급증(적조 의심)"),("cyanbtr","남조류 급증(녹조 의심)")]:
        x_=df[v]
        if x_.notna().sum()>30:
            thr=x_.mean()+2*x_.std()
            for t,val in x_[x_>thr].items(): ev.append({"date":t.strftime("%Y-%m-%d"),"var":v,"label":lab,"value":round(float(val),3),"thr":round(float(thr),3)})
    num=df.drop(columns=[c for c in df if df[c].notna().sum()<30])
    order=["sst"]+[c for c in num.columns if c!="sst"]          # 수온을 맨 앞에
    num=num[order]
    corr=num.corr(method="spearman").round(2)
    # 수온 중심: 위성 수온과 각 변수의 상관, 수온이 먼저 오르고 며칠 뒤 반응하는지(시차 0~30일)
    sstcorr={v:(None if pd.isna(corr.loc["sst",v]) else float(corr.loc["sst",v])) for v in num.columns if v!="sst"}
    lag={}
    for v in [c for c in ["clrpla","cyanbtr","totn","totp","no3n","po4p","doxy","salnt"] if c in num]:
        lag[v]=[None if pd.isna(r) else round(float(r),3) for r in (num["sst"].corr(num[v].shift(-L),method="spearman") for L in range(0,31))]
    # 계절 효과를 뺀 상관: 30일 이동평균을 뺀 이상값끼리
    anom=num-num.rolling(31,center=True,min_periods=10).mean()
    acorr={v:(None if pd.isna(a) else round(float(a),2)) for v,a in anom.corr(method="spearman")["sst"].items() if v!="sst"}
    stations.append({"name":name,"lon":x,"lat":y,"grid":[float(ds.lon[j]),float(ds.lat[i])],
        "sea":sub["ocean_nm"].iloc[0],"dates":[t.strftime("%Y-%m-%d") for t in df.index],
        "series":{v:[None if pd.isna(a) else round(float(a),3) for a in df[v]] for v in df},
        "events":ev,"corr":{"vars":list(corr.columns),"m":[[None if pd.isna(a) else float(a) for a in r] for r in corr.values]},
        "count":{v:int(df[v].notna().sum()) for v in df},"sstcorr":sstcorr,"lag":lag,"acorr":acorr})
ev=[(s_["name"],s_["lon"],s_["lat"],e["date"],e["label"]) for s_ in stations for e in s_["events"]]
json.dump(ev,open("results/bloom_signals_2024.json","w"),ensure_ascii=False,indent=0)
# 주간 평균 수온 격자 (지도 애니메이션)
wk=ds.resample(time="7D").mean()
grid={"lon":[float(a) for a in ds.lon.values],"lat":[float(a) for a in ds.lat.values],
      "times":[pd.Timestamp(t).strftime("%Y-%m-%d") for t in wk.time.values],
      "z":[[[None if np.isnan(a) else round(float(a),2) for a in row] for row in fr] for fr in wk.values]}
# 정점 간 클로로필 유사도
chl=pd.DataFrame({s["name"]:s["series"].get("clrpla") for s in stations if "clrpla" in s["series"]})
chl=chl.apply(pd.to_numeric,errors="coerce")
simc=chl.corr(method="spearman",min_periods=30).round(2)
sim={"names":list(simc.columns),"m":[[None if pd.isna(a) else float(a) for a in r] for r in simc.values]}
FAC={"ind":{"시화·반월":(126.73,37.31),"대산":(126.40,36.98),"당진":(126.69,36.98),"군산":(126.62,35.96),"여수":(127.68,34.83),"광양":(127.72,34.92),
     "창원":(128.67,35.20),"녹산":(128.86,35.09),"거제 옥포":(128.69,34.89),"온산":(129.35,35.43),"울산미포":(129.38,35.50),"포항":(129.39,35.99)},
     "mouth":{"한강·임진강":(126.55,37.75),"아산만(안성천)":(126.90,36.98),"삽교천":(126.83,36.89),"금강":(126.72,36.02),"만경강":(126.62,35.88),
     "동진강":(126.60,35.79),"영산강":(126.44,34.79),"탐진강":(126.88,34.63),"섬진강":(127.77,34.96),"낙동강":(128.95,35.08),"태화강":(129.37,35.54),"형산강":(129.38,36.04)}}
import base64
b=pd.read_csv("inputs/busan_marine_quality_2005_2023.csv")
for c in b.columns[3:]:
    if c!="water02": b[c]=pd.to_numeric(b[c].astype(str).str.replace(",",""),errors="coerce")
b=b.rename(columns={"water03":"DIN","water04":"DIP","water05":"Chl","water12":"COD","water14":"temp","water16":"sal"})
INNER=["동천하류","북내항","남항","자갈치시장","감천항","장림","신호","녹산","다대포어시장","다대포항","다대포해수욕장","5부두","부산대교","수영만","민락동","남천만","신항"]
b=b[b.inspecYy>=2013]; b["g"]=np.where(b.site.isin(INNER),"in","out")
bt={}
for g,x in b.groupby("g"):
    bt[g]={v:round(float(x["temp"].corr(x[v],method="spearman")),2) for v in ["DIN","DIP","Chl","COD","sal"]}
busan={"tempcorr":bt,"rows":[[r.site,r.g,int(r.inspecYy),int(r.inspecQt)]+[None if pd.isna(getattr(r,c)) else float(getattr(r,c)) for c in ["DIN","DIP","Chl","COD","temp","sal"]] for r in b.itertuples()],
       "inner":INNER,"thr":float(b.Chl.quantile(0.9))}
video="data:video/mp4;base64,"+base64.b64encode(open("results/sst_bloom_2024.mp4","rb").read()).decode() if os.path.exists("results/sst_bloom_2024.mp4") else ""
mapimg="data:image/png;base64,"+base64.b64encode(open("results/map_aug2024_facilities.png","rb").read()).decode()
last=st["date"].max().strftime("%Y-%m-%d")
data={"stations":stations,"grid":grid,"vars":VARS,"sim":sim,"fac":FAC,"busan":busan,"mapimg":mapimg,"video":video,"wq_last":last,"wq_days":int(st["date"].nunique())}
tpl=open("scripts/page_template.html",encoding="utf-8").read()
plib=open(os.path.join(os.path.dirname(plotly.__file__),"package_data","plotly.min.js"),encoding="utf-8").read()
tpl=tpl.replace('<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>','<script>'+plib.replace("</script","<\\/script")+'</script>')
open(OUT,"w",encoding="utf-8").write(tpl.replace("/*__DATA__*/null",json.dumps(data,ensure_ascii=False,separators=(",",":"))))
print("stations",[ (s["name"],s["count"].get("clrpla"),len(s["events"])) for s in stations])
