"""NOAA OISST 2024 전 지구 일평균 파일에서 한반도 주변(32~38.5°N, 124~131.5°E)만 잘라 저장한다.
사용: python scripts/crop_sst.py <sst.day.mean.2024.nc 경로>"""
import sys, xarray as xr
s = xr.open_dataset(sys.argv[1])["sst"].sel(lat=slice(32.0, 38.5), lon=slice(124.0, 131.5)).load()
s.to_dataset(name="sst").to_netcdf("inputs/sst_korea_2024.nc")
print(s.shape)
