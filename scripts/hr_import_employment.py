# -*- coding: utf-8 -*-
"""
从钉钉拉取员工信息，直接写入系统人员表（端到端，一步完成）。

流程：
  钉钉 access_token -> 部门列表 -> 直属子部门 -> 部门名称映射 -> 用户列表
  -> 字段映射 -> 登录系统 -> 分批 POST /employment/batch（按 user_name upsert）

说明：
  - 人员表唯一键为 user_name，重复运行会更新已有人员，不会重复插入。
  - 复用 hr_get_daka_data.py（钉钉取数）与 hr_add_data.py（系统写入）中的函数。

用法：
  python hr_import_employment.py --base-url http://127.0.0.1:8080 --password "$FVA_PASSWORD"

环境变量（命令行参数优先）：
  FVA_BASE_URL  系统地址，默认 http://127.0.0.1:8080（走 nginx，路径带 /api）
  FVA_USERNAME  登录用户名，默认 admin
  FVA_PASSWORD  登录密码（必填，无默认值）

依赖：pip install requests
"""
import argparse
import os
import sys
from pathlib import Path

# 保证脚本目录下模块可直接 import（无论从项目根目录还是 scripts 目录运行）
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from hr_get_daka_data import (
    get_access_token,
    get_dingtalk_department_list,
    get_dingtalk_sub_dept_id_list,
    get_dingtalk_dept_mapper,
    get_dingtalk_user_list,
    enrich_users_with_title,
)
from hr_add_data import (
    login,
    post_batch,
    chunked,
    build_employments,
)


def fetch_dingtalk_users(access_token: str) -> list:
    """钉钉取员工：部门 -> 直属子部门 -> 部门名称映射 -> 用户列表。"""
    department_list = get_dingtalk_department_list(access_token)
    sub_dept_mapper = get_dingtalk_sub_dept_id_list(access_token, department_list)
    sub_dept_id_list = sub_dept_mapper.keys()
    users = get_dingtalk_user_list(access_token, sub_dept_id_list, sub_dept_mapper)
    print(f"      补充 {len(users)} 名员工的职位信息...")
    enrich_users_with_title(access_token, users)
    return users


def main():
    parser = argparse.ArgumentParser(description="钉钉员工信息 -> 系统人员表")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("FVA_BASE_URL", "http://127.0.0.1:8080"),
        help="系统地址（走 nginx 时填前端地址，接口路径自带 /api）",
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

    print("[1/3] 获取钉钉 access_token ...")
    ding_token = get_access_token()

    print("[2/3] 从钉钉拉取员工信息 ...")
    users = fetch_dingtalk_users(ding_token)
    items = build_employments(users)
    print(f"      共获取 {len(users)} 名员工，{len(items)} 条待写入数据")
    if not items:
        print("钉钉未返回员工数据，终止写入")
        return

    print("[3/3] 登录系统并写入人员表 ...")
    sys_token = login(args.base_url, args.username, args.password)

    created = updated = 0
    for part in chunked(items):
        data = post_batch(args.base_url, sys_token, "employment", part)
        created += int(data.get("created", 0))
        updated += int(data.get("updated", 0))
        print(f"      已处理 {len(part)} 条（累计新增 {created}，更新 {updated}）")

    print(f"\n完成：共处理 {len(items)} 条，新增 {created}，更新 {updated}")


if __name__ == "__main__":
    main()
