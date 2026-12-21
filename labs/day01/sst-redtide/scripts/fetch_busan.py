"""부산광역시 해양환경 측정(망) 정보 API(30곳, 분기별)를 모두 받아 CSV로 저장한다. 인증키: 환경변수 DATA_GO_KR_KEY.
water01~16 = WQI, 등급, DIN(㎍/L), DIP(㎍/L), Chl-a(㎍/L), 저층산소포화도, 투명도, pH, 총대장균군, Cd, Pb, COD, DO, 수온, 전기전도도, 염분"""
import os, json, subprocess, pandas as pd
URL = "https://apis.data.go.kr/6260000/BusanMrnEnvrnInfoService/getMrnEnvrnInfo"
rows, page = [], 1
while True:
    p = subprocess.run(["curl","-s","--max-time","60","-G",URL,"--data-urlencode",f"serviceKey={os.environ['DATA_GO_KR_KEY']}",
                        "-d",f"pageNo={page}","-d","numOfRows=1000","-d","resultType=json"], capture_output=True, text=True)
    body = json.loads(p.stdout)["response"]["body"]; items = body["items"]["item"]; rows += items
    if len(rows) >= int(body["totalCount"]) or not items: break
    page += 1
pd.DataFrame(rows).to_csv("inputs/busan_marine_quality_2005_2023.csv", index=False)
print(len(rows))
