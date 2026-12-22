@echo off
chcp 65001 >nul
REM ============================================================
REM 商品部工作台数据导入 - 一键运行脚本
REM 用法：双击本文件即可；或在 cmd 中执行 scripts\run_all_import.bat
REM ============================================================

cd /d E:\yihong_admin

REM 1. 设置 admin 登录密码（脚本从环境变量 ADMIN_PASSWORD 读取）
REM 优先使用已设置的环境变量；否则运行时提示输入，避免在仓库中保存明文密码
if not defined ADMIN_PASSWORD set /p "ADMIN_PASSWORD=请输入 admin 登录密码: "
if not defined ADMIN_PASSWORD (
  echo 未提供 ADMIN_PASSWORD，已退出
  exit /b 1
)

REM 2. 指定带 requests/pandas/openpyxl 的 Python 解释器
set "PY=C:\Users\Administrator\.workbuddy\binaries\python\envs\default\Scripts\python.exe"

REM 若上面的路径不存在，回退到系统 python
if not exist "%PY%" set "PY=python"

echo ============================================================
echo  目标地址: https://system.ruipaikids.com/api
echo  Python:   %PY%
echo ============================================================
echo.

echo ###### 1/7 商品编码字典表 ######
"%PY%" scripts\import_shangpin.py
echo.

echo ###### 2/7 店铺渠道表 ######
"%PY%" scripts\import_dianpu.py
echo.

echo ###### 3/7 目标表 ######
"%PY%" scripts\import_mubiao.py
echo.

echo ###### 4/7 采购单 ######
"%PY%" scripts\import_caigou_dan.py
echo.

echo ###### 5/7 销售主题分析 ######
"%PY%" scripts\import_xiaoshou_zhuti_fx.py
echo.

echo ###### 6/7 商品库存分析 ######
"%PY%" scripts\import_shangpin_kucun_fx.py
echo.

echo ###### 7/7 进销存报表 ######
"%PY%" scripts\import_jinxiaocub_baobiao_fx.py
echo.

echo ============================================================
echo  全部导入完成
echo ============================================================
pause
