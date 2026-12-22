import requests
import json
import os
from datetime import datetime, timezone, timedelta
import time

def timestamp_to_datetime(timestamp):
    """
    毫秒时间戳转换为北京时间

    :param timestamp: 13位毫秒时间戳
    :return: YYYY-MM-DD HH:MM:SS
    """
    if not timestamp:
        return None

    beijing_tz = timezone(timedelta(hours=8))

    dt = datetime.fromtimestamp(
        timestamp / 1000,
        tz=beijing_tz
    )

    return dt.strftime("%Y-%m-%d %H:%M:%S")


usr_mapper = {
    "092567532121546755": "吴映凯",
    "03461344626926103958": "李启北",
    "3265071450786393": "徐浩"
}


def get_access_token():
    url = "https://api.dingtalk.com/v1.0/oauth2/accessToken"

    app_key = os.environ.get("DINGTALK_APP_KEY", "")
    app_secret = os.environ.get("DINGTALK_APP_SECRET", "")
    if not app_key or not app_secret:
        raise RuntimeError("请通过环境变量 DINGTALK_APP_KEY / DINGTALK_APP_SECRET 提供钉钉应用凭据")

    payload = json.dumps({
    "appKey": app_key,
    "appSecret": app_secret
    })
    headers = {
    'Content-Type': 'application/json'
    }

    response = requests.request("POST", url, headers=headers, data=payload)

    access_token = response.json()["accessToken"]
    return access_token




def get_dingtalk_attendance(
        access_token: str,
        work_date_from: str,
        work_date_to: str,
        user_list: list,
        limit: int = 50,
        is_i18n: bool = False
):
    """
    获取钉钉全部考勤打卡记录（员工分组 + 自动分页）

    :param access_token: 钉钉 access_token
    :param work_date_from: 开始时间
    :param work_date_to: 结束时间
    :param user_list: 员工列表，包含 user_id 和 name
    :param limit: 每页数量，最大100
    :param is_i18n: 是否国际化
    :return: attendance_list
    """

    url = "https://oapi.dingtalk.com/attendance/list"

    params = {
        "access_token": access_token
    }

    # 建立 user_id 和 name 的映射
    user_name_dict = {
        user.get("user_id"): user.get("name", "")
        for user in user_list
        if user.get("user_id")
    }

    # 提取员工 ID
    user_id_list = list(user_name_dict.keys())

    attendance_list = []

    try:
        # 每50个员工分成一组
        for i in range(0, len(user_id_list), 50):

            current_user_ids = user_id_list[i:i + 50]

            offset = 0

            # 当前员工组分页查询
            while True:

                data = {
                    "workDateFrom": work_date_from,
                    "workDateTo": work_date_to,
                    "userIdList": current_user_ids,
                    "offset": offset,
                    "limit": limit,
                    "isI18n": is_i18n
                }

                response = requests.post(
                    url,
                    params=params,
                    json=data,
                    timeout=30
                )

                response.raise_for_status()

                result = response.json()

                if result.get("errcode") != 0:
                    raise Exception(
                        f"钉钉考勤接口调用失败：{result}"
                    )

                record_list = result.get("recordresult", [])

                # 提取考勤记录
                for record in record_list:

                    user_id = record.get("userId", "")

                    attendance_list.append({
                        "userId": user_id,
                        "name": user_name_dict.get(user_id, ""),
                        "userCheckTime": timestamp_to_datetime(record.get("userCheckTime", "")),
                        "checkType": "上班打卡" if record.get("checkType", "") == "OnDuty" else "下班打卡" if record.get("checkType", "") == "OffDuty" else ""
                    })

                # 判断是否还有下一页
                if not result.get("hasMore", False):
                    break

                next_offset = offset + limit

                if next_offset == offset:
                    break

                offset = next_offset

        return attendance_list

    except requests.RequestException as e:
        print(f"请求异常：{e}")
        raise

    except Exception as e:
        print(f"接口异常：{e}")
        raise


def get_dingtalk_department_list(
        access_token: str,
        language: str = "zh_CN"
):
    """
    获取钉钉子部门列表

    :param access_token: 钉钉 access_token
    :param dept_id: 父部门 ID，默认 100（根部门）
    :param language: 通讯录语言，默认中文
    :return: 接口返回 JSON
    """
    department_list = []
    url = "https://oapi.dingtalk.com/topapi/v2/department/listsub"

    params = {
        "access_token": access_token
    }

    data = {
        "language": language
    }

    try:
        response = requests.post(
            url,
            params=params,
            json=data,
            timeout=30
        )

        response.raise_for_status()

        result = response.json()


        if result.get("errcode") != 0:
            raise Exception(f"钉钉接口调用失败：{result}")
        
        for dept in result["result"]:
            department_list.append({
                "dept_id": dept["dept_id"],
                "dept_name": dept["name"]
            })

        return department_list

    except requests.RequestException as e:
        print(f"请求异常：{e}")
        raise

    except Exception as e:
        print(f"接口异常：{e}")
        raise

import requests


def get_dingtalk_user_list(
        access_token: str,
        dept_id_list: list,
        sub_dept_mapper: dict,
        size: int = 100,
        order_field: str = "modify_desc",
        contain_access_limit: bool = False,
        language: str = "zh_CN"
):
    """
    获取多个钉钉部门下的所有用户

    :param access_token: 钉钉 access_token
    :param dept_id_list: 部门 ID 列表，例如 [10, 20, 30]
    :param size: 每页数量
    :param order_field: 排序方式
    :param contain_access_limit: 是否包含访问受限的用户
    :param language: 语言
    :return: 用户列表
    """

    url = "https://oapi.dingtalk.com/topapi/user/listsimple"

    params = {
        "access_token": access_token
    }

    user_list = []
    user_id_set = set()  # 用于去重

    try:
        # 遍历所有部门
        for dept_id in dept_id_list:

            cursor = 0

            while True:

                data = {
                    "dept_id": dept_id,
                    "cursor": cursor,
                    "size": size,
                    "order_field": order_field,
                    "contain_access_limit": contain_access_limit,
                    "language": language
                }

                response = requests.post(
                    url,
                    params=params,
                    json=data,
                    timeout=30
                )

                response.raise_for_status()

                result = response.json()

                if result.get("errcode") != 0:
                    raise Exception(f"部门 {dept_id} 获取用户失败：{result}")

                page_result = result.get("result", {})

                # 提取当前页用户
                for user in page_result.get("list", []):

                    user_id = user.get("userid", "")

                    # 根据 user_id 去重
                    if user_id and user_id not in user_id_set:
                        user_id_set.add(user_id)

                        user_list.append({
                            "user_id": user_id,
                            "name": user.get("name", ""),
                            "dept_id": dept_id,
                            "dept_name": sub_dept_mapper.get(str(dept_id), "")
                        })

                # 判断是否还有下一页
                if not page_result.get("has_more", False):
                    break

                next_cursor = page_result.get("next_cursor")

                if next_cursor is None or next_cursor == cursor:
                    break

                cursor = next_cursor

        return user_list

    except requests.RequestException as e:
        print(f"请求异常：{e}")
        raise

    except Exception as e:
        print(f"接口异常：{e}")
        raise


def get_dingtalk_sub_dept_id_list(
        access_token: str,
        department_list: list,
        request_interval: float = 0.1,
        max_retries: int = 5
):
    """
    获取多个最上层部门下所有层级的子部门 ID 映射

    :param access_token: 钉钉 access_token
    :param department_list: 最上层部门列表
    :param request_interval: 每次请求间隔，默认 0.1 秒
    :param max_retries: 限流最大重试次数

    :return:
        {
            "101": "运营部",
            "102": "运营部",
            "201": "商品部"
        }
    """

    url = "https://oapi.dingtalk.com/topapi/v2/department/listsubid"

    params = {
        "access_token": access_token
    }

    session = requests.Session()

    # 待查询队列
    pending_dept_list = [
        (item["dept_id"], item["dept_name"])
        for item in department_list
    ]

    queried_dept_set = set()
    sub_dept_mapper = {}

    while pending_dept_list:

        dept_id, top_dept_name = pending_dept_list.pop(0)

        if dept_id in queried_dept_set:
            continue

        queried_dept_set.add(dept_id)

        data = {
            "dept_id": dept_id
        }

        # 请求接口，限流时自动重试
        for attempt in range(max_retries + 1):

            try:
                response = session.post(
                    url,
                    params=params,
                    json=data,
                    timeout=30
                )

                response.raise_for_status()
                result = response.json()

                if result.get("errcode") == 0:
                    break

                # 钉钉接口限流
                if result.get("errcode") == 88:
                    if attempt < max_retries:
                        wait_time = 2 ** attempt
                        print(
                            f"部门 {dept_id} 请求频率受限，"
                            f"等待 {wait_time} 秒后重试 "
                            f"({attempt + 1}/{max_retries})"
                        )
                        time.sleep(wait_time)
                        continue

                raise Exception(
                    f"部门 {dept_id} 获取子部门失败：{result}"
                )

            except requests.RequestException as e:
                if attempt < max_retries:
                    time.sleep(2 ** attempt)
                    continue
                raise Exception(
                    f"请求部门 {dept_id} 失败：{e}"
                ) from e

        else:
            raise Exception(f"部门 {dept_id} 请求失败，已达到最大重试次数")

        # 获取直属子部门
        child_dept_list = result.get(
            "result", {}
        ).get("dept_id_list", [])

        for child_dept_id in child_dept_list:

            child_dept_id = str(child_dept_id)

            if child_dept_id not in sub_dept_mapper:
                sub_dept_mapper[child_dept_id] = top_dept_name

            if child_dept_id not in queried_dept_set:
                pending_dept_list.append(
                    (child_dept_id, top_dept_name)
                )

        # 控制请求频率
        time.sleep(request_interval)

    session.close()

    return sub_dept_mapper




def get_dingtalk_dept_mapper(
        access_token: str,
        sub_dept_id_list: list,
        language: str = "zh_CN"
):
    """
    获取钉钉部门ID与部门名称映射

    :param access_token: 钉钉 access_token
    :param sub_dept_id_list: 部门ID列表，例如 [2, 3, 4, 5]
    :param language: 语言，默认中文
    :return: sub_dept_mapper
    """

    url = "https://oapi.dingtalk.com/topapi/v2/department/get"

    params = {
        "access_token": access_token
    }

    sub_dept_mapper = {}

    try:
        for dept_id in sub_dept_id_list:

            data = {
                "dept_id": dept_id,
                "language": language
            }

            response = requests.post(
                url,
                params=params,
                json=data,
                timeout=30
            )

            response.raise_for_status()

            result = response.json()

            if result.get("errcode") != 0:
                raise Exception(
                    f"部门 {dept_id} 获取详情失败：{result}"
                )

            # 提取部门详情
            dept_info = result.get("result", {})

            dept_id = dept_info.get("dept_id")
            dept_name = dept_info.get("name", "")

            if dept_id is not None:
                sub_dept_mapper[str(dept_id)] = dept_name

        return sub_dept_mapper

    except requests.RequestException as e:
        print(f"请求异常：{e}")
        raise

    except Exception as e:
        print(f"接口异常：{e}")
        raise


def get_dingtalk_user_detail(
        access_token: str,
        userid: str,
        language: str = "zh_CN"
):
    """
    获取钉钉用户详情（列表接口不返回职位，需逐个查详情拿 title）

    :param access_token: 钉钉 access_token
    :param userid: 用户 userid
    :param language: 返回语言
    :return: 用户详情 dict，含 title（职位）等字段
    """
    url = "https://oapi.dingtalk.com/topapi/v2/user/get"
    params = {
        "access_token": access_token
    }
    data = {
        "userid": userid,
        "language": language
    }
    response = requests.post(
        url,
        params=params,
        json=data,
        timeout=30
    )
    response.raise_for_status()
    result = response.json()
    if result.get("errcode") != 0:
        raise Exception(
            f"获取用户 {userid} 详情失败：{result}"
        )
    return result.get("result", {})


def enrich_users_with_title(
        access_token: str,
        user_list: list,
        request_interval: float = 0.1
):
    """
    批量补充员工职位：对每个用户查详情，把 title 写回 user_list。

    单个用户查询失败不会中断整体，对应 title 置空并打印提示。
    :param access_token: 钉钉 access_token
    :param user_list: get_dingtalk_user_list 返回的用户列表（原地修改）
    :param request_interval: 每次请求间隔（秒），避免限流
    :return: 补充后的 user_list
    """
    total = len(user_list)
    for idx, user in enumerate(user_list, 1):
        userid = user.get("user_id")
        if not userid:
            user["title"] = None
            continue
        try:
            detail = get_dingtalk_user_detail(access_token, userid)
            user["title"] = detail.get("title")
        except Exception as e:
            print(f"[{idx}/{total}] 用户 {userid}({user.get('name')}) 职位获取失败：{e}")
            user["title"] = None
        if request_interval:
            time.sleep(request_interval)
    return user_list


if __name__ == "__main__":
    access_token = get_access_token()
    start_date = "2026-12-13 00:00:00"
    end_date = "2026-12-13 23:59:59"
    department_list = get_dingtalk_department_list(access_token)
    dept_id_list = [dept["dept_id"] for dept in department_list]
    print(dept_id_list)
    sub_dept_id_list = get_dingtalk_sub_dept_id_list(access_token, dept_id_list)
    print(sub_dept_id_list)
    sub_dept_mapper = get_dingtalk_dept_mapper(access_token, sub_dept_id_list)
    user_list = get_dingtalk_user_list(access_token, sub_dept_id_list, sub_dept_mapper)
    print(f"获取到 {len(user_list)} 名员工，开始补充职位信息...")
    enrich_users_with_title(access_token, user_list)
    with open("dingtalk_user_list.json", "w", encoding="utf-8") as f:
        json.dump(user_list, f, ensure_ascii=False, indent=4)
    attendance = get_dingtalk_attendance(
        access_token,
        start_date,
        end_date,
        user_list
    )
    with open("dingtalk_attendance.json", "w", encoding="utf-8") as f:
        json.dump(attendance, f, ensure_ascii=False, indent=4)


    # recordresult = attendance["recordresult"]
    # for record in recordresult:
    #     user_name = usr_mapper[record["userId"]]
    #     userCheckTime = timestamp_to_datetime(record["userCheckTime"])
    #     checkType = record["checkType"]
    #     print(f"{user_name} {userCheckTime} {checkType}")