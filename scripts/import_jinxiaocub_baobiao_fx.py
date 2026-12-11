# -*- coding: utf-8 -*-
"""
进销存报表（出入库明细）批量导入脚本

流程：
1. 登录超管账号，获取 accessToken
2. 用 pandas 读取 Excel 进销存报表
3. 列名映射为接口字段，空值丢弃，缺少唯一键(商品编码/日期)的记录跳过
4. 分批调用 POST /jxcbb/batch 批量新增/更新
"""
import sys
import time
from datetime import date, datetime

import pandas as pd
import requests

# ---------- 配置 ----------
BASE_URL = "http://127.0.0.1:8080/api"          # 经 nginx 代理的前端地址
LOGIN_URL = f"{BASE_URL}/auth/login"
BATCH_URL = f"{BASE_URL}/workspace-product-dp/jxcbb/batch"

USERNAME = "admin"
PASSWORD = __import__("os").getenv("ADMIN_PASSWORD", "")

EXCEL_PATH = r"D:\aaa业务系统聚水潭表格\新业务系统\进销存报表.xlsx"
BATCH_SIZE = 500

# Excel 列名 -> 接口字段名 映射
# 注：模型里的 churuku(出入库)、kucun_zhuanzhou_tianshu(库存周转天数) 两列 Excel 无此数据，故不映射
COLUMNS = {
    "日期": "riqi",
    "商品编码": "shangpin_bianma",
    "期初数量": "qichu_shuliang",
    "加工进仓": "jiagong_jincang",
    "采购退货": "caigou_tuihuo",
    "采购进仓": "caigou_jincang",
    "其它进仓": "qita_jincang",
    "其它退货": "qita_tuihuo",
    "销售出仓": "xiaoshou_chucang",
    "盘点": "pandian",
    "加工出仓": "jiagong_chucang",
    "调拨出": "diaobo_chu",
    "销售退货": "xiaoshou_tuihuo",
    "调拨入": "diaobo_ru",
    "期初": "qichu",
    "其它出库": "qita_chuku",
    "期末数量": "qimo_shuliang",
}

# 整型字段
INT_FIELDS = {
    "qichu_shuliang",
    "jiagong_jincang",
    "caigou_tuihuo",
    "caigou_jincang",
    "qita_jincang",
    "qita_tuihuo",
    "xiaoshou_chucang",
    "pandian",
    "jiagong_chucang",
    "diaobo_chu",
    "xiaoshou_tuihuo",
    "diaobo_ru",
    "qichu",
    "qita_chuku",
    "qimo_shuliang",
}


def login() -> str:
    """登录并返回 accessToken。"""
    resp = requests.post(
        LOGIN_URL,
        data={"username": USERNAME, "password": PASSWORD},
        timeout=30,
    )
    resp.raise_for_status()
    body = resp.json()
    if body.get("code") != 200:
        raise RuntimeError(f"登录失败: {body}")
    token = body.get("data", {}).get("accessToken")
    if not token:
        raise RuntimeError("登录响应中缺少 accessToken")
    return token


def _to_str(value):
    """单元格 -> 字符串，NaN/空值返回 None。"""
    if value is None:
        return None
    if isinstance(value, float):
        if pd.isna(value):
            return None
        if value.is_integer():  # 1.0 -> "1"
            value = int(value)
    s = str(value).strip()
    return s or None


def _to_date_str(value):
    """日期单元格 -> 'YYYY-MM-DD' 字符串，空值/无法解析返回 None。"""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    s = str(value).strip()
    if not s:
        return None
    try:
        return pd.to_datetime(s).strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def _to_int(value):
    """单元格 -> int，NaN/空值返回 None。"""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    return int(value)


def build_records(df: pd.DataFrame) -> tuple:
    """读取并清洗，返回 (记录列表, 跳过条数)。

    唯一键 (shangpin_bianma, riqi) 任一为空则跳过整行。
    """
    missing = [col for col in COLUMNS if col not in df.columns]
    if missing:
        raise RuntimeError(f"Excel 缺少列: {missing}")

    df = df[list(COLUMNS.keys())].rename(columns=COLUMNS)

    records = []
    skipped = 0
    for row in df.to_dict(orient="records"):
        bianma = _to_str(row.get("shangpin_bianma"))
        riqi = _to_date_str(row.get("riqi"))
        if not bianma or not riqi:
            skipped += 1
            continue

        item = {"shangpin_bianma": bianma, "riqi": riqi}
        for field, value in row.items():
            if field in ("shangpin_bianma", "riqi"):
                continue
            if field in INT_FIELDS:
                v = _to_int(value)
                if v is not None:
                    item[field] = v
        records.append(item)

    return records, skipped


def batch_import(token: str, records: list) -> None:
    """分批调用批量接口。"""
    total = len(records)
    created = updated = 0
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    for i in range(0, total, BATCH_SIZE):
        chunk = records[i:i + BATCH_SIZE]
        resp = requests.post(BATCH_URL, headers=headers, json=chunk, timeout=120)
        resp.raise_for_status()
        body = resp.json()
        if body.get("code") != 200:
            raise RuntimeError(f"第 {i // BATCH_SIZE + 1} 批导入失败: {body}")

        data = body.get("data") or {}
        created += data.get("created", 0)
        updated += data.get("updated", 0)
        print(f"  已提交 {min(i + BATCH_SIZE, total)}/{total}，"
              f"本批新增 {data.get('created', 0)} 更新 {data.get('updated', 0)}")

    print(f"\n导入完成：共 {total} 条，新增 {created}，更新 {updated}")


def main() -> int:
    start = time.time()

    print("正在读取 Excel ...")
    df = pd.read_excel(EXCEL_PATH)
    records, skipped = build_records(df)
    if not records:
        print("Excel 中没有可导入的数据，退出")
        return 0
    print(f"共读取 {len(records)} 条记录"
          + (f"，跳过 {skipped} 条（缺少商品编码/日期）" if skipped else ""))

    print("正在登录 ...")
    token = login()
    print("登录成功")

    print("开始批量导入 ...")
    batch_import(token, records)

    print(f"总耗时 {time.time() - start:.2f} 秒")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        sys.exit(1)
