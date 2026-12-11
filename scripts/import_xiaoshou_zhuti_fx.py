# -*- coding: utf-8 -*-
"""
销售主题分析批量导入脚本

流程：
1. 登录超管账号，获取 accessToken
2. 用 pandas 读取 Excel 销售主题分析表
3. 列名映射为接口字段，空值丢弃，缺少唯一键(日期/商品编码/店铺)的记录跳过
4. 分批调用 POST /xsztfx/batch 批量新增/更新
"""
import sys
import time
from datetime import date, datetime

import pandas as pd
import requests

# ---------- 配置 ----------
BASE_URL = "http://127.0.0.1:8080/api"          # 经 nginx 代理的前端地址
LOGIN_URL = f"{BASE_URL}/auth/login"
BATCH_URL = f"{BASE_URL}/workspace-product-dp/xsztfx/batch"

USERNAME = "admin"
PASSWORD = __import__("os").getenv("ADMIN_PASSWORD", "")

EXCEL_PATH = r"D:\aaa业务系统聚水潭表格\新业务系统\销售主题分析.xlsx"
BATCH_SIZE = 500

# Excel 列名 -> 接口字段名 映射
COLUMNS = {
    "日期": "riqi",
    "商品编码": "shangpin_bianma",
    "店铺": "dianpu",
    "其它价格4": "qita_jiage_4",
    "活动最低限价": "huodong_zuidi_xianjia",
    "基本售价": "jiben_shoujia",
    "市场吊牌价": "shichang_diaopai_jia",
    "销售单数": "xiaoshou_danshu",
    "销售数量": "xiaoshou_shuliang",
    "实发单数": "shifa_danshu",
    "当期退货单数": "dangqi_tuihuo_danshu",
    "实发数量": "shifa_shuliang",
    "实发金额": "shifa_jine",
    "销售金额": "xiaoshou_jine",
    "当期退货数量": "dangqi_tuihuo_shuliang",
    "当期实退数量": "dangqi_shitui_shuliang",
    "当期退货金额": "dangqi_tuihuo_jine",
    "当期实退金额": "dangqi_shitui_jine",
    "已付金额": "yifu_jine",
    "优惠金额": "youhui_jine",
    "运费收入": "yunfei_shouru",
}

# 整型字段（销售单数/数量等）
INT_FIELDS = {
    "xiaoshou_danshu",
    "xiaoshou_shuliang",
    "shifa_danshu",
    "dangqi_tuihuo_danshu",
    "shifa_shuliang",
    "dangqi_tuihuo_shuliang",
    "dangqi_shitui_shuliang",
}

# 金额/价格字段（decimal，转为字符串发送避免 float 精度丢失）
DECIMAL_FIELDS = {
    "qita_jiage_4",
    "huodong_zuidi_xianjia",
    "jiben_shoujia",
    "shichang_diaopai_jia",
    "shifa_jine",
    "xiaoshou_jine",
    "dangqi_tuihuo_jine",
    "dangqi_shitui_jine",
    "yifu_jine",
    "youhui_jine",
    "yunfei_shouru",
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
    """日期单元格 -> 'YYYY-MM-DD' 字符串，空值返回 None。"""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    s = str(value).strip()
    return s or None


def _to_int(value):
    """单元格 -> int，NaN/空值返回 None。"""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    return int(value)


def _to_decimal_str(value):
    """金额单元格 -> 十进制字符串，NaN/空值返回 None。

    用字符串而非 float 发送，避免 float -> Decimal 的精度损失。
    """
    if value is None:
        return None
    if isinstance(value, float):
        if pd.isna(value):
            return None
        return str(value)
    s = str(value).strip()
    return s or None


def build_records(df: pd.DataFrame) -> tuple:
    """读取并清洗，返回 (记录列表, 跳过条数)。

    唯一键 (riqi, shangpin_bianma, dianpu) 任一为空则跳过整行。
    """
    missing = [col for col in COLUMNS if col not in df.columns]
    if missing:
        raise RuntimeError(f"Excel 缺少列: {missing}")

    df = df[list(COLUMNS.keys())].rename(columns=COLUMNS)

    records = []
    skipped = 0
    for row in df.to_dict(orient="records"):
        riqi = _to_date_str(row.get("riqi"))
        bianma = _to_str(row.get("shangpin_bianma"))
        dianpu = _to_str(row.get("dianpu"))
        if not riqi or not bianma or not dianpu:
            skipped += 1
            continue

        item = {"riqi": riqi, "shangpin_bianma": bianma, "dianpu": dianpu}
        for field, value in row.items():
            if field in ("riqi", "shangpin_bianma", "dianpu"):
                continue
            if field in INT_FIELDS:
                v = _to_int(value)
                if v is not None:
                    item[field] = v
            elif field in DECIMAL_FIELDS:
                v = _to_decimal_str(value)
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
          + (f"，跳过 {skipped} 条（缺少日期/商品编码/店铺）" if skipped else ""))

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
