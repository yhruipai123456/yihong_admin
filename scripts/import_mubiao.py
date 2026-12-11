# -*- coding: utf-8 -*-
"""
目标表批量导入脚本

流程：
1. 登录超管账号，获取 accessToken
2. 用 pandas 读取 Excel 目标表（宽表）
3. 按 5 个渠道列展开成多条 mubiao 记录
4. 分批调用 POST /mubiao/batch 批量新增/更新目标
"""
import sys
import time

import pandas as pd
import requests

# ---------- 配置 ----------
BASE_URL = "http://127.0.0.1:8080/api"          # 经 nginx 代理的前端地址
LOGIN_URL = f"{BASE_URL}/auth/login"
BATCH_URL = f"{BASE_URL}/workspace-product-dp/mubiao/batch"

USERNAME = "admin"
PASSWORD = __import__("os").getenv("ADMIN_PASSWORD", "")

EXCEL_PATH = r"D:\aaa业务系统聚水潭表格\新业务系统\目标.xlsx"
BATCH_SIZE = 500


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


def _to_int(value) -> int:
    """空值（None / NaN / 空字符串）返回 0，否则转 int。"""
    if value is None:
        return 0
    if isinstance(value, float) and pd.isna(value):
        return 0
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return 0
    return int(value)


def build_records(df: pd.DataFrame) -> list:
    """把宽表展开成多条 mubiao 记录。

    列结构：商品编码 | 月份 | 5 个渠道 | 5 个渠道主推标记。
    """
    bianma_col = df.columns[0]
    yuefen_col = df.columns[1]
    qudao_cols = list(df.columns[2:7])
    zhutui_cols = list(df.columns[7:])

    records = []
    for _, row in df.iterrows():
        bianma = row[bianma_col]
        if bianma is None or (isinstance(bianma, float) and pd.isna(bianma)):
            continue
        bianma = str(bianma).strip()
        if not bianma:
            continue

        yuefen = _to_int(row[yuefen_col])

        for index, qudao in enumerate(qudao_cols):
            is_zhutui = 0 if pd.isna(row[zhutui_cols[index]]) else 1
            records.append(
                {
                    "shangpin_bianma": bianma,
                    "yuefen": yuefen,
                    "qudao": str(qudao),
                    "is_zhutui": is_zhutui,
                    "mubiao": _to_int(row[qudao]),
                }
            )
    return records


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
    records = build_records(df)
    if not records:
        print("Excel 中没有可导入的数据，退出")
        return 0
    print(f"共展开 {len(records)} 条目标记录")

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
