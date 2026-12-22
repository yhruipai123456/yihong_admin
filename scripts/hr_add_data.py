# -*- coding: utf-8 -*-
"""
把钉钉人员 / 打卡 JSON 数据，通过 hr_dp 的 HTTP 接口批量写入数据库。

数据源：
  - dingtalk_user_list.json   -> /api/workspace-hr-dp/employment/batch（人员表）
  - dingtalk_attendance.json  -> /api/workspace-hr-dp/clock-record/batch（打卡记录表）

用法（命令行参数优先，其次环境变量）：
  python hr_add_data.py --base-url http://localhost:9090 --username admin --password xxx

环境变量：
  FVA_BASE_URL  后端地址，默认 http://localhost:9090
  FVA_USERNAME  登录用户名，默认 admin
  FVA_PASSWORD  登录密码（必填，无默认值）

依赖：pip install requests
"""
import argparse
import json
import os
import sys
from pathlib import Path

import requests

SCRIPT_DIR = Path(__file__).resolve().parent

# 每批写入的条数，避免单次请求过大
BATCH_SIZE = 500


def load_json(name: str):
    path = SCRIPT_DIR / name
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def login(base_url: str, username: str, password: str) -> str:
    """OAuth2 密码模式登录，返回 accessToken。"""
    resp = requests.post(
        f"{base_url}/api/auth/login",
        data={"grant_type": "password", "username": username, "password": password},
        timeout=30,
    )
    resp.raise_for_status()
    body = resp.json()
    if not body.get("success"):
        raise RuntimeError(f"登录失败: {body.get('msg')}")
    return body["data"]["accessToken"]


def post_batch(base_url: str, token: str, endpoint: str, items: list) -> dict:
    """调用 batch 接口写入一批数据，返回接口 data 字段（含 created/updated）。"""
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.post(
        f"{base_url}/api/workspace-hr-dp/{endpoint}/batch",
        json=items,
        headers=headers,
        timeout=180,
    )
    resp.raise_for_status()
    body = resp.json()
    if not body.get("success"):
        raise RuntimeError(f"写入失败: {body.get('msg')}")
    return body.get("data") or {}


def chunked(items: list, size: int = BATCH_SIZE):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def build_employments(users: list) -> list:
    """人员字段映射：
    name        -> user_name
    user_id     -> user_id
    dept_name   -> department（无数据置空）
    title       -> title（职位，来自钉钉用户详情接口，无数据置空）
    """
    return [
        {
            "user_name": u.get("name"),
            "user_id": u.get("user_id"),
            "department": u.get("dept_name"),
            "title": u.get("title"),
        }
        for u in users
    ]


def build_clock_records(records: list) -> list:
    """打卡：name -> user_name，userCheckTime -> user_check_time，checkType -> check_type。"""
    return [
        {
            "user_name": r.get("name"),
            "user_check_time": r.get("userCheckTime"),
            "check_type": r.get("checkType"),
        }
        for r in records
    ]


def import_data(base_url: str, token: str, endpoint: str, items: list, label: str):
    total_created = total_updated = 0
    for part in chunked(items):
        data = post_batch(base_url, token, endpoint, part)
        total_created += int(data.get("created", 0))
        total_updated += int(data.get("updated", 0))
        print(f"  {label} 已处理 {len(part)} 条（累计新增 {total_created}，更新 {total_updated}）")
    return total_created, total_updated


def main():
    parser = argparse.ArgumentParser(description="导入钉钉人员 / 打卡数据")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("FVA_BASE_URL", "http://127.0.0.1:8080"),
        help="后端地址",
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("FVA_USERNAME", "admin"),
        help="登录用户名",
    )
    parser.add_argument(
        "--password",
        default=os.environ.get("FVA_PASSWORD", ""),
        help="登录密码",
    )
    args = parser.parse_args()

    if not args.password:
        print("请通过 --password 或环境变量 FVA_PASSWORD 提供登录密码", file=sys.stderr)
        sys.exit(1)

    print(f"后端地址: {args.base_url}")
    token = login(args.base_url, args.username, args.password)
    print("登录成功\n")

    # 人员表
    users = load_json("dingtalk_user_list.json")
    print(f"开始导入人员数据（共 {len(users)} 条）...")
    import_data(args.base_url, token, "employment", build_employments(users), "人员")

    # 打卡记录表
    records = load_json("dingtalk_attendance.json")
    print(f"\n开始导入打卡记录数据（共 {len(records)} 条）...")
    import_data(args.base_url, token, "clock-record", build_clock_records(records), "打卡记录")

    print("\n全部导入完成")


if __name__ == "__main__":
    main()
