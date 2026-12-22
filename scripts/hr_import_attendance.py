# -*- coding: utf-8 -*-
"""
从钉钉拉取员工打卡记录，直接写入系统打卡表（端到端，一步完成）。

用法：直接改下面「配置区」的变量，然后运行脚本即可（无命令行参数）：
  python scripts/hr_import_attendance.py

流程：
  配置区时间区间 -> 钉钉 access_token -> 员工列表 -> 拉取该区间打卡
  -> 字段映射 -> 登录系统 -> 分批 POST /clock-record/batch

注意：
  - 打卡表无唯一键，每次运行都是纯新增；同一区间不要重复运行，否则会重复插入。
  - 钉钉考勤接口对单次查询跨度有限制（建议不超过 7 天），区间太长请分批改变量运行。
  - 复用 hr_get_daka_data.py（钉钉取数）与 hr_add_data.py（系统写入）中的函数。

依赖：pip install requests
"""
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ==================== 配置区（直接改这里） ====================
# 打卡时间区间（含两端），格式 YYYY-MM-DD；两个都留空则默认取昨天
DATE_FROM = "2026-12-21"
DATE_TO = "2026-12-21"

# 系统地址与登录账号（走 nginx 时填前端地址，接口路径自带 /api）
# 密码从环境变量 ADMIN_PASSWORD 读取，避免在公开仓库中暴露明文凭据
BASE_URL = "http://127.0.0.1:8080"
USERNAME = "admin"
PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
# ============================================================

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
    get_dingtalk_attendance,
)
from hr_add_data import (
    login,
    post_batch,
    chunked,
    build_clock_records,
)

# 北京时间时区
BEIJING_TZ = timezone(timedelta(hours=8))


def resolve_work_date(date_from: str = None, date_to: str = None):
    """返回 (work_date_from, work_date_to, 日期标签)。

    - 传入起止日期则按区间返回；只填一个则起止相同（单日）；
    - 两个都留空则默认取昨天（北京时间）。
    """
    if not date_from and not date_to:
        target = (datetime.now(BEIJING_TZ) - timedelta(days=1)).date()
        date_from = date_to = target.strftime("%Y-%m-%d")
    elif not date_from:
        date_from = date_to
    elif not date_to:
        date_to = date_from
    label = date_from if date_from == date_to else f"{date_from} ~ {date_to}"
    return f"{date_from} 00:00:00", f"{date_to} 23:59:59", label


def fetch_dingtalk_users(access_token: str) -> list:
    """钉钉取员工：部门 -> 直属子部门 -> 部门名称映射 -> 用户列表。"""
    department_list = get_dingtalk_department_list(access_token)
    sub_dept_mapper = get_dingtalk_sub_dept_id_list(access_token, department_list)
    sub_dept_id_list = sub_dept_mapper.keys()
    return get_dingtalk_user_list(access_token, sub_dept_id_list, sub_dept_mapper)


def main():
    work_date_from, work_date_to, label = resolve_work_date(DATE_FROM, DATE_TO)
    print(f"打卡时间区间：{label}（{work_date_from} ~ {work_date_to}）")

    print("[1/4] 获取钉钉 access_token ...")
    ding_token = get_access_token()

    print("[2/4] 从钉钉拉取员工列表（打卡接口需要 user_id）...")
    users = fetch_dingtalk_users(ding_token)
    print(f"      共获取 {len(users)} 名员工")

    print(f"[3/4] 拉取钉钉 {label} 打卡记录 ...")
    records = get_dingtalk_attendance(
        ding_token, work_date_from, work_date_to, users
    )
    items = build_clock_records(records)
    print(f"      共获取 {len(records)} 条打卡记录")
    if not items:
        print("钉钉未返回打卡数据，终止写入")
        return

    if not PASSWORD:
        print("请通过环境变量 ADMIN_PASSWORD 提供系统登录密码", file=sys.stderr)
        return

    print("[4/4] 登录系统并写入打卡表 ...")
    sys_token = login(BASE_URL, USERNAME, PASSWORD)

    created = updated = 0
    for part in chunked(items):
        data = post_batch(BASE_URL, sys_token, "clock-record", part)
        created += int(data.get("created", 0))
        updated += int(data.get("updated", 0))
        print(f"      已处理 {len(part)} 条（累计新增 {created}，更新 {updated}）")

    print(f"\n完成：{label} 共处理 {len(items)} 条，新增 {created}，更新 {updated}")
    print("提醒：打卡表为纯新增，同一区间重复运行会产生重复数据。")


if __name__ == "__main__":
    main()
