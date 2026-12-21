"""해양환경공단 해양수질자동측정망(특별관리해역) API에서 2024년 5분 간격 자료를 받아 정점별 하루 평균으로 저장한다.
인증키는 환경변수 DATA_GO_KR_KEY 로 읽는다(코드나 파일에 키를 적지 않는다).
서버가 페이지당 20초 안팎으로 느려서 여러 프로세스로 나눠 받는다. 중단 후 다시 실행하면 받은 날짜는 건너뛴다.
사용: python scripts/fetch_water_quality.py <작업자번호> <작업자수>   (예: 0 16 ... 15 16 을 동시에 실행)
      python scripts/fetch_water_quality.py merge                    (작업자 파일을 inputs/water_quality_2024_daily.csv 로 합침)"""
import os, sys, json, time, glob, subprocess, datetime as dt, pandas as pd
PART = "inputs/wq_parts/part_{}.csv"
COLS = ["wtrtmp","salnt","doxy","ph_dnsty","trbdty","clrpla","choxdm","totn","totp","nh4n","no3n","po4p","cyanbtr","prcpt_qy","slrqty"]
URL = "https://apis.data.go.kr/B553931/service/OceansWemoService1/getOceansWemo1"

def merge():
    d = pd.concat([pd.read_csv(f) for f in glob.glob(PART.format("*"))]).drop_duplicates(["date","stnpnt_code"])
    d.sort_values(["date","stnpnt_code"]).to_csv("inputs/water_quality_2024_daily.csv", index=False)
    print(len(d), "rows,", d["date"].nunique(), "days")

def get(key, day, page):
    for k in range(6):
        p = subprocess.run(["curl","-s","--max-time","90","-G",URL,"--data-urlencode",f"serviceKey={key}",
                            "-d",f"pageNo={page}","-d","numOfRows=1000","-d","resultType=json","-d",f"sdate={day}","-d",f"edate={day}"],
                           capture_output=True, text=True)
        try: return json.loads(p.stdout)["getOceansWemo"]
        except Exception: time.sleep(3 + 2*k)
    return None

def main(w, nw):
    key = os.environ["DATA_GO_KR_KEY"]; os.makedirs(os.path.dirname(PART), exist_ok=True); out = PART.format(w)
    done = set()
    for f in glob.glob(PART.format("*")):
        done |= set(pd.read_csv(f)["date"].astype(str))
    days = [i for i in range(366) if i % 2 == 0] + [i for i in range(366) if i % 2 == 1]   # 이틀 간격 먼저, 나머지 나중
    for n, i in enumerate(days):
        if n % nw != w: continue
        day = (dt.date(2024,1,1) + dt.timedelta(i)).strftime("%Y%m%d")
        if day in done: continue
        first = get(key, day, 1)
        if not first or not first.get("item"): print(day, "fail/empty", flush=True); continue
        items, page = list(first["item"]), 2
        while len(items) < first["totalCount"] and page <= 10:
            r = get(key, day, page)
            if not r or not r.get("item"): break
            items += r["item"]; page += 1
        df = pd.DataFrame(items)
        for c in COLS: df[c] = pd.to_numeric(df.get(c), errors="coerce")
        g = df.groupby(["ocean_nm","eclgy_zone_area_nm","stnpnt_code","stnpnt_korean_nm"])[COLS].mean().round(4).reset_index()
        g.insert(0, "date", day)
        g.to_csv(out, mode="a", header=not os.path.exists(out), index=False)
        print(day, len(items), "/", first["totalCount"], flush=True)

if __name__ == "__main__":
    merge() if sys.argv[1] == "merge" else main(int(sys.argv[1]), int(sys.argv[2]))
