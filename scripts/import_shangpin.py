# -*- coding: utf-8 -*-
"""
商品编码字典表批量导入脚本

流程：
1. 登录超管账号，获取 accessToken
2. 用 pandas 读取 Excel 商品编码字典表
3. 列名映射为接口字段，空值丢弃，缺少唯一键(商品编码)的记录跳过
4. 分批调用 POST /shangpin/batch 批量新增/更新商品
"""
import math
import sys
import time

import pandas as pd
import requests

# ---------- 配置 ----------
BASE_URL = "http://127.0.0.1:8080/api"          # 经 nginx 代理的前端地址
LOGIN_URL = f"{BASE_URL}/auth/login"
BATCH_URL = f"{BASE_URL}/workspace-product-dp/shangpin/batch"

USERNAME = "admin"
PASSWORD = __import__("os").getenv("ADMIN_PASSWORD", "")

EXCEL_PATH = r"D:\aaa业务系统聚水潭表格\新业务系统\商品编码字典表.xlsx"
BATCH_SIZE = 500

# Excel 列名 -> 接口字段名 映射
COLUMN_MAPPING = {
    "商品编码": "shangpin_bianma",
    "款式编码": "kuanshi_bianma",
    "颜色": "yanse",
    "销售属性": "xiaoshou_shuxing",
    "对应款号": "duiying_kuanhao",
    "对应板号": "duiying_banhao",
    "品类风格": "pinlei_fengge",
    "大小号": "daxiao_hao",
    "标记": "biaoji",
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


def _clean(value):
    """把单元格统一清洗为字符串（接口字段均为 str），NaN/空值返回 None。"""
    if value is None:
        return None
    if hasattr(value, "item"):  # numpy 标量 -> 原生 Python 类型
        value = value.item()
    if isinstance(value, float):
        if math.isnan(value):
            return None
        if value.is_integer():  # 5.0 -> "5"
            value = int(value)
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return str(value)


def read_excel(path: str) -> tuple:
    """读取 Excel 并映射为接口字段，返回 (记录列表, 跳过条数)。

    空值字段直接丢弃；缺少唯一键 shangpin_bianma 的记录跳过。
    """
    df = pd.read_excel(path)
    missing = [col for col in COLUMN_MAPPING if col not in df.columns]
    if missing:
        raise RuntimeError(f"Excel 缺少列: {missing}")

    df = df[list(COLUMN_MAPPING.keys())].rename(columns=COLUMN_MAPPING)

    records = []
    skipped = 0
    for row in df.to_dict(orient="records"):
        item = {key: val for key, val in ((k, _clean(v)) for k, v in row.items()) if val is not None}
        if not item.get("shangpin_bianma"):
            skipped += 1
            continue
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
    records, skipped = read_excel(EXCEL_PATH)
    if not records:
        print("Excel 中没有可导入的数据，退出")
        return 0
    print(f"共读取 {len(records)} 条商品记录"
          + (f"，跳过 {skipped} 条（缺少商品编码）" if skipped else ""))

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
