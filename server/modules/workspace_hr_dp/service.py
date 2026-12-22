# _*_ coding : UTF-8 _*_
# @File : service.py
# @Comment : 人力行政部工作台服务层（业务 CRUD + 菜单权限初始化）
import json
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

from modules.workspace_hr_dp.model import (
    HrDpCustomerSchedule,
    HrDpEmployment,
    HrDpLegacyShiftSchedule,
    HrDpRestDay,
    HrDpShiftSchedule,
)

# 考勤模块允许统计的部门集合。
# 考勤模块只统计这些部门（用户指定：排除「生产中心」「市场推广中心」）；
# 设为 None 表示不过滤，统计全部部门。
ALLOWED_DEPARTMENTS: Optional[set] = {
    "战略管理中心", "运营中心", "创意内容中心", "创意视觉中心",
    "产品研发中心", "销售中心", "客户服务中心", "组织驱动中心", "供应链中心",
}

# 考勤模块排除的职位集合。
# 抖音主播/中控已改为按日排班，不再排除；设为 None 表示不排除任何职位。
EXCLUDED_TITLES: Optional[set] = None

# 主播/中控和客服使用两张新排班表；其他人员继续使用原有排班与班次规则。
ANCHOR_TITLES = {"抖音主播", "抖音中控"}
CUSTOMER_SERVICE_DEPARTMENT = "客户服务中心"

# 按日排班页面写入休息记录时使用的默认原因，用于识别仅配置了休息的人员。
SCHEDULE_REST_REASON = "排班休息"

# 客户客服固定班次。早/午/晚含 30 分钟弹性用餐时间，中班为固定午休。
CUSTOMER_SHIFT_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "早": {
        "start_time": time(8, 0),
        "end_time": time(16, 30),
        "break_minutes": 30,
    },
    "中": {
        "start_time": time(8, 30),
        "end_time": time(18, 0),
        "break_start": time(12, 0),
        "break_end": time(13, 30),
        "break_minutes": 0,
    },
    "午": {
        "start_time": time(13, 0),
        "end_time": time(21, 30),
        "break_minutes": 30,
    },
    "晚": {
        "start_time": time(15, 0),
        "end_time": time(23, 30),
        "break_minutes": 30,
    },
}
CUSTOMER_NON_WORK_SHIFTS = {"/", "休", "请假", "调休"}


def _is_allowed(row) -> bool:
    """判断一条人员记录是否纳入考勤。

    Args:
        row: 人员 ORM 记录或人员字典；函数会读取其中的 department 和 title 字段。

    Returns:
        部门在允许集合内且职位不在排除集合内时返回 True，否则返回 False。
    """
    if isinstance(row, dict):
        dept = row.get("department")
        title = row.get("title")
    else:
        dept = getattr(row, "department", None)
        title = getattr(row, "title", None)
    # 配置了部门白名单时，不属于白名单的记录直接排除。
    if ALLOWED_DEPARTMENTS and dept not in ALLOWED_DEPARTMENTS:
        return False
    # 配置了职位排除名单时，命中排除名单的记录直接剔除。
    if EXCLUDED_TITLES and title in EXCLUDED_TITLES:
        return False
    return True


def _row_value(row, field: str):
    if isinstance(row, dict):
        return row.get(field)
    return getattr(row, field, None)


def _is_anchor_employee(row) -> bool:
    return _row_value(row, "title") in ANCHOR_TITLES


def _is_customer_employee(row) -> bool:
    return _row_value(row, "department") == CUSTOMER_SERVICE_DEPARTMENT


def _uses_new_schedule(row) -> bool:
    return _is_anchor_employee(row) or _is_customer_employee(row)


def _filter_allowed(rows: list) -> list:
    """按部门白名单和职位排除名单过滤人员记录。

    Args:
        rows: 待过滤的人员或带人员属性的记录列表。

    Returns:
        仅保留允许纳入考勤的记录的新列表。
    """
    # r 为遍历中的单条记录，只保留 _is_allowed 返回 True 的记录。
    return [r for r in rows if _is_allowed(r)]


def _as_time(value) -> Optional[time]:
    """把 Tortoise TimeField 的原始值统一转换为 datetime.time。

    MySQL 驱动下 TimeField 可能返回 datetime.time，也可能返回 timedelta
    （表示距零点的偏移），datetime.combine() 只接受 time，故需规范化。

    Args:
        value: TimeField 返回的值，可能是 None、time、timedelta 或字符串。

    Returns:
        规范化后的 datetime.time；无法识别或原值为 None 时返回 None。
    """
    # 空值保持为空，供上层按“未配置时间”处理。
    if value is None:
        return None
    # 已经是标准 time 对象时可直接返回。
    if isinstance(value, time):
        return value
    # MySQL TIME 可能被驱动映射为从零点开始的 timedelta。
    if isinstance(value, timedelta):
        # 总秒数，用来拆分时、分、秒。
        total = int(value.total_seconds())
        # 小时数及剩余秒数。
        hours, rem = divmod(total, 3600)
        # 分钟数及剩余秒数。
        minutes, seconds = divmod(rem, 60)
        return time(hours, minutes, seconds)
    # 兼容接口或旧数据传入的 HH:MM[:SS] 字符串。
    if isinstance(value, str):
        # 按时、分、秒拆分字符串。
        parts = value.split(":")
        return time(int(parts[0]), int(parts[1]), int(parts[2]) if len(parts) > 2 else 0)
    # 其他无法识别的类型不参与考勤时间计算。
    return None


def _as_date(value) -> Optional[date]:
    """把数据库返回的日期值统一转换为 datetime.date。"""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip()[:10])
        except ValueError:
            return None
    return None


def _as_datetime(value) -> Optional[datetime]:
    """把数据库返回的时间值统一转换为不带时区的 datetime。"""
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            return parsed.replace(tzinfo=None)
        except ValueError:
            return None
    return None


def _format_time(value) -> Optional[str]:
    parsed = _as_time(value)
    return parsed.strftime("%H:%M:%S") if parsed else None


def _format_datetime(value) -> Optional[str]:
    parsed = _as_datetime(value)
    return parsed.strftime("%Y-%m-%d %H:%M:%S") if parsed else None


from modules.workspace_hr_dp.repository import (
    HrDpAttendanceDetailRepository,
    HrDpClockRecordRepository,
    HrDpCustomerScheduleRepository,
    HrDpEmploymentRepository,
    HrDpLeaveRecordRepository,
    HrDpRestDayRepository,
    HrDpShiftScheduleRepository,
    HrDpShiftRuleRepository,
)


class _HrDpBaseService:
    """基础服务：把通用 CRUD 转发给对应的 Repository。"""

    # 子类必须指定具体的 Repository 类，基类默认不绑定任何仓储。
    repository = None

    @classmethod
    async def get_list(
        cls,
        page: int,
        page_size: int,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[List[str]] = None,
    ) -> Tuple[List[dict], int]:
        """分页查询业务列表。

        Args:
            page: 页码，从 1 开始。
            page_size: 每页返回的记录数。
            filters: 传给仓储层的 ORM 过滤条件。
            order_by: 排序字段列表；未提供时使用仓储默认排序。

        Returns:
            二元组：当前页记录字典列表、满足条件的总记录数。
        """
        return await cls.repository.get_list(page, page_size, filters, order_by)

    @classmethod
    async def get_info(cls, record_id: int) -> Optional[dict]:
        """按主键查询单条业务记录的字典数据。

        Args:
            record_id: 记录主键。

        Returns:
            存在时返回记录字典，不存在时返回 None。
        """
        return await cls.repository.get_info(record_id)

    @classmethod
    async def create(
        cls, data: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> Dict[str, int]:
        """新增或批量写入业务数据。

        Args:
            data: 单条记录字典或记录字典列表。

        Returns:
            包含 created（新增数）和 updated（更新数）的统计字典。
        """
        return await cls.repository.create(data)

    @classmethod
    async def update(cls, record_id: int, data: Dict[str, Any]):
        """按主键修改一条业务记录。

        Args:
            record_id: 待修改记录的主键。
            data: 要写入的字段字典。

        Returns:
            更新后的 ORM 对象；记录不存在时返回 None。
        """
        return await cls.repository.update(record_id, data)

    @classmethod
    async def delete(cls, record_id: int) -> bool:
        """按主键物理删除一条业务记录。

        Args:
            record_id: 待删除记录的主键。

        Returns:
            删除成功返回 True，记录不存在返回 False。
        """
        return await cls.repository.delete(record_id)

    @classmethod
    async def batch_delete(cls, ids: List[int]) -> Tuple[int, int]:
        """按主键批量物理删除业务记录。

        Args:
            ids: 待删除记录的主键列表。

        Returns:
            二元组：实际删除数量和未找到数量。
        """
        return await cls.repository.batch_delete(ids)


class HrDpEmploymentService(_HrDpBaseService):
    """人员数据服务，提供通用 CRUD、级联树构建和姓名唯一性校验。"""

    # 人员服务使用人员表仓储。
    repository = HrDpEmploymentRepository

    @classmethod
    async def build_scope_tree(cls) -> List[Dict[str, Any]]:
        """构建部门->职位->人员三级级联树，供前端 ElCascader 使用。

        返回结构（Element Plus Cascader 格式）：
        [
          {"value": "运营中心", "label": "运营中心", "children": [
            {"value": "技术总监", "label": "技术总监", "children": [
              {"value": "<user_id>", "label": "张三"}
            ]}
          ]}
        ]
        value 命名：部门/职位用名称本身；人员用 user_id（无 user_id 时回退 name）。
        """
        # 读取全部人员 ORM 记录。
        rows = await cls.repository.model.all()
        # 仅保留允许纳入考勤范围的人员。
        rows = _filter_allowed(rows)
        # 三级树暂存结构：部门 -> 职位 -> {人员 value: 人员显示名}。
        tree: Dict[str, Dict[str, Dict[str, str]]] = {}
        # e 为当前遍历的人员 ORM 记录。
        for e in rows:
            # 部门节点值；空部门归入“未分配部门”。
            dept = e.department or "未分配部门"
            # 职位节点值；空职位归入“未分配职位”。
            title = e.title or "未分配职位"
            # 人员显示名；没有姓名时使用空字符串。
            name = e.user_name or ""
            # 人员节点值优先使用钉钉 user_id，缺失时回退到姓名。
            uid = e.user_id or name
            # 既无 user_id 又无姓名的记录无法展示，直接跳过。
            if not uid:
                continue
            # 将当前人员写入对应部门和职位；uid 可保证同一人只保留一个叶子节点。
            tree.setdefault(dept, {}).setdefault(title, {})[uid] = name

        # 转换后的 Element Plus Cascader 节点列表。
        result = []
        # dept 为部门名称，titles 为该部门下的职位映射。
        for dept, titles in tree.items():
            # 当前部门的职位节点列表。
            title_nodes = []
            # title 为职位名称，users 为该职位下的人员映射。
            for title, users in titles.items():
                # uid 为人员 value，name 为人员 label；姓名缺失时用 uid 兜底。
                user_nodes = [
                    {"value": uid, "label": name or uid}
                    for uid, name in users.items()
                ]
                # 组装当前职位节点及其人员子节点。
                title_nodes.append(
                    {"value": title, "label": title, "children": user_nodes}
                )
            # 组装当前部门节点及其职位子节点。
            result.append({"value": dept, "label": dept, "children": title_nodes})
        return result

    @classmethod
    async def update(cls, record_id: int, data: Dict[str, Any]):
        """修改人员信息，并在修改姓名时校验姓名是否已被其他人员使用。

        Args:
            record_id: 待修改人员的主键。
            data: 人员更新字段。

        Returns:
            更新后的人员 ORM 对象；人员不存在时返回 None。

        Raises:
            ValueError: 新姓名已经被其他人员占用时抛出。
        """
        # 本次请求是否修改姓名；未传该字段时为 None。
        user_name = data.get("user_name")
        # 仅在显式传入非空姓名时检查唯一性。
        if user_name:
            # 按姓名查询当前已存在的其他人员记录。
            existing = await HrDpEmployment.get_or_none(user_name=user_name)
            # 姓名存在且主键不是当前修改对象，说明与其他人员冲突。
            if existing and int(existing.id) != int(record_id):
                raise ValueError("姓名已存在")
        # 校验通过后交给通用服务完成实际更新。
        return await super().update(record_id, data)


class HrDpClockRecordService(_HrDpBaseService):
    """打卡记录服务，直接复用通用增删改查能力。"""

    # 打卡记录服务使用打卡记录仓储。
    repository = HrDpClockRecordRepository


class HrDpShiftRuleService(_HrDpBaseService):
    """班次规则服务，除 CRUD 外负责把时间字段格式化为展示字符串。"""

    # 班次规则服务使用班次规则仓储。
    repository = HrDpShiftRuleRepository

    @classmethod
    def _fmt_time(cls, value) -> Optional[str]:
        """把 TimeField 的值格式化为 HH:MM:SS 字符串。

        Args:
            value: 时间原始值，可能是 None、字符串、秒数、timedelta 或 time。

        Returns:
            格式化后的 HH:MM:SS 字符串；原值为 None 时返回 None。
        """
        # 未配置时间时保持空值，前端可显示为空白。
        if value is None:
            return None
        # 字符串形式视为已经完成格式化，直接返回。
        if isinstance(value, str):
            return value
        # 数值表示从零点开始的秒数。
        if isinstance(value, (int, float)):
            # 取整后的总秒数。
            total = int(value)
            # 小时和余下秒数。
            h, rem = divmod(total, 3600)
            # 分钟和秒数。
            m, s = divmod(rem, 60)
            return f"{h:02d}:{m:02d}:{s:02d}"
        # MySQL 驱动可能把 TIME 映射为 timedelta。
        if isinstance(value, timedelta):
            # 将时间差换算成从零点起算的总秒数。
            total = int(value.total_seconds())
            # 小时和余下秒数。
            h, rem = divmod(total, 3600)
            # 分钟和秒数。
            m, s = divmod(rem, 60)
            return f"{h:02d}:{m:02d}:{s:02d}"
        # 标准 time 对象按固定格式输出。
        if isinstance(value, time):
            return value.strftime("%H:%M:%S")
        # 无法预判的驱动返回值统一转成字符串，避免接口序列化失败。
        return str(value)

    @classmethod
    async def list_formatted(
        cls, filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """查询并格式化班次规则列表。

        Args:
            filters: 传给仓储层的班次规则过滤条件。

        Returns:
            时间字段统一为 HH:MM:SS 字符串的规则字典列表。
        """
        # 规则列表；第二个返回值是总数，此处当前接口不需要。
        rules, _ = await cls.repository.get_list(1, 1000, filters or {})
        # r 为当前需要处理时间字段的规则字典。
        for r in rules:
            # 需要统一格式化的四个时间字段。
            for field in ("work_start", "work_end", "break_start", "break_end"):
                r[field] = cls._fmt_time(r.get(field))
        return rules


class HrDpShiftScheduleService(_HrDpBaseService):
    """按日排班服务：同一人同一天可配置多个工作时段，并联动休息/待排状态。"""

    repository = HrDpShiftScheduleRepository

    @classmethod
    async def get_list(
        cls,
        page: int,
        page_size: int,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[List[str]] = None,
    ) -> Tuple[List[dict], int]:
        """分页查询主播每日排班，并解析当天多个时段。"""
        rows, total = await super().get_list(
            page, page_size, filters, order_by or ["schedule_date", "user_name", "id"]
        )
        for row in rows:
            parsed_date = _as_date(row.get("schedule_date"))
            row["schedule_date"] = parsed_date.isoformat() if parsed_date else None
            row["segments"] = cls._decode_segments(row.pop("segments_json", None))
        return rows, total

    @staticmethod
    def _decode_segments(raw_value: Any) -> List[Dict[str, Any]]:
        if not raw_value:
            return []
        try:
            segments = json.loads(raw_value) if isinstance(raw_value, str) else raw_value
        except (TypeError, ValueError):
            return []
        if not isinstance(segments, list):
            return []
        decoded = []
        for item in segments:
            if not isinstance(item, dict):
                continue
            start_time = _format_time(item.get("start_time"))
            end_time = _format_time(item.get("end_time"))
            if not start_time or not end_time:
                continue
            decoded.append(
                {
                    "start_time": start_time,
                    "end_time": end_time,
                    "room_name": item.get("room_name"),
                    "remark": item.get("remark"),
                }
            )
        return decoded

    @staticmethod
    def _validate_segments(segments) -> List[Dict[str, Any]]:
        """校验并规范化单个人员当天的多个工作时段。"""
        if not segments:
            raise ValueError("请至少添加一个班次时间段")
        if len(segments) > 50:
            raise ValueError("单日班次时间段不能超过 50 个")

        normalized: List[Dict[str, Any]] = []
        for seg in segments:
            start = _as_time(seg.start_time)
            end = _as_time(seg.end_time)
            if start is None or end is None:
                raise ValueError("班次时间格式不正确")
            if start >= end:
                raise ValueError("下班时间必须晚于上班时间")
            normalized.append(
                {
                    "start_time": start,
                    "end_time": end,
                    "room_name": (seg.room_name or "").strip() or None,
                    "remark": (seg.remark or "").strip() or None,
                }
            )

        normalized.sort(key=lambda item: item["start_time"])
        for index in range(1, len(normalized)):
            if normalized[index]["start_time"] < normalized[index - 1]["end_time"]:
                raise ValueError("同一天的班次时间段不能重叠")
        return normalized

    @classmethod
    async def get_day_list(
        cls,
        start_date: Union[date, str],
        end_date: Union[date, str],
        scope_users: Optional[List[str]] = None,
        user_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """查询日期区间内的排班时段、休息记录和涉及人员，供排班月历展示。"""
        parsed_start = _as_date(start_date)
        parsed_end = _as_date(end_date)
        if parsed_start is None or parsed_end is None:
            raise ValueError("start_date 和 end_date 必须为 date 或 YYYY-MM-DD 字符串")
        if parsed_start > parsed_end:
            raise ValueError("start_date 不能晚于 end_date")

        employees = _filter_allowed(await HrDpEmployment.all())
        emp_by_uid = {e.user_id: e for e in employees if e.user_id}
        emp_by_name = {e.user_name: e for e in employees if e.user_name}

        scope_id_set = {str(x).strip() for x in (scope_users or []) if str(x).strip()}
        name_keyword = (user_name or "").strip()

        schedule_query = HrDpShiftSchedule.filter(
            schedule_date__gte=parsed_start, schedule_date__lte=parsed_end
        )
        if scope_id_set:
            schedule_query = schedule_query.filter(user_id__in=list(scope_id_set))
        if name_keyword:
            schedule_query = schedule_query.filter(user_name__contains=name_keyword)
        schedule_rows = await schedule_query.order_by(
            "schedule_date", "user_name"
        ).all()

        schedules: List[Dict[str, Any]] = []
        rests: List[Dict[str, Any]] = []
        record_employees = []
        for row in schedule_rows:
            emp = emp_by_uid.get(row.user_id) or emp_by_name.get(row.user_name)
            if emp:
                record_employees.append(emp)
            row_date = _as_date(row.schedule_date)
            if row.mode == "shift":
                for segment in cls._decode_segments(row.segments_json):
                    schedules.append(
                        {
                            "id": row.id,
                            "user_id": row.user_id,
                            "user_name": row.user_name,
                            "department": emp.department if emp else None,
                            "title": emp.title if emp else None,
                            "schedule_date": row_date.isoformat() if row_date else None,
                            **segment,
                        }
                    )
            elif row.mode == "rest":
                rests.append(
                    {
                        "id": row.id,
                        "user_name": row.user_name,
                        "rest_date": row_date.isoformat() if row_date else None,
                        "reason": row.reason,
                    }
                )

        if scope_id_set:
            scope_employees = [
                e for e in employees if (e.user_id or e.user_name) in scope_id_set
            ]
        elif name_keyword:
            scope_employees = [
                e for e in employees if name_keyword in (e.user_name or "")
            ]
        else:
            scope_employees = []

        relevant_employees: Dict[str, Any] = {}

        def add_employee(emp_obj) -> None:
            if not emp_obj:
                return
            key = emp_obj.user_id or emp_obj.user_name
            if key and key not in relevant_employees:
                relevant_employees[key] = emp_obj

        for emp in scope_employees:
            add_employee(emp)
        for emp in record_employees:
            add_employee(emp)
        for item in schedules:
            add_employee(
                emp_by_uid.get(item.get("user_id")) or emp_by_name.get(item.get("user_name"))
            )
        for item in rests:
            add_employee(emp_by_name.get(item.get("user_name")))

        people = [
            {
                "user_id": emp.user_id or emp.user_name,
                "user_name": emp.user_name,
                "department": emp.department,
                "title": emp.title,
            }
            for emp in sorted(
                relevant_employees.values(),
                key=lambda e: (e.department or "", e.title or "", e.user_name or ""),
            )
        ]

        return {
            "start_date": parsed_start.isoformat(),
            "end_date": parsed_end.isoformat(),
            "schedules": schedules,
            "rests": rests,
            "people": people,
        }

    @classmethod
    async def save_day(cls, params) -> Dict[str, Any]:
        """保存单个人员某一天的排班、休息或待排状态。"""
        emp = None
        if params.user_id:
            emp = await HrDpEmployment.get_or_none(user_id=params.user_id)
        if not emp and params.user_name:
            emp = await HrDpEmployment.get_or_none(user_name=params.user_name)
        if not emp:
            raise ValueError("人员不存在，请先在人员管理中维护")
        if not _is_allowed(emp):
            raise ValueError("该人员不在考勤统计范围内")

        schedule_user_id = emp.user_id or emp.user_name
        user_name = emp.user_name or params.user_name or schedule_user_id
        schedule_date = _as_date(params.schedule_date)
        if schedule_date is None:
            raise ValueError("排班日期不正确")

        normalized_segments: List[Dict[str, Any]] = []
        if params.mode == "shift":
            normalized_segments = cls._validate_segments(params.segments)
        elif params.mode not in ("rest", "pending"):
            raise ValueError("排班状态不正确")

        reason = (params.reason or "").strip() or None
        if params.mode == "rest" and not reason:
            reason = SCHEDULE_REST_REASON
        segments = [
            {
                "start_time": _format_time(item["start_time"]),
                "end_time": _format_time(item["end_time"]),
                "room_name": item["room_name"],
                "remark": item["remark"],
            }
            for item in normalized_segments
        ]
        await HrDpShiftSchedule.update_or_create(
            defaults={
                "user_name": user_name,
                "mode": params.mode,
                "segments_json": json.dumps(segments, ensure_ascii=False)
                if segments
                else None,
                "reason": reason,
            },
            user_id=schedule_user_id,
            schedule_date=schedule_date,
        )

        return {
            "mode": params.mode,
            "user_id": schedule_user_id,
            "user_name": user_name,
            "schedule_date": schedule_date.isoformat(),
            "segment_count": len(normalized_segments),
        }

    @classmethod
    async def batch_save_days(cls, items) -> Dict[str, Any]:
        saved = []
        for item in items:
            saved.append(await cls.save_day(item))
        return {"count": len(saved), "result": saved}


class HrDpCustomerScheduleService(_HrDpBaseService):
    """客户排班服务：固定班次映射、月历查询及按日维护。"""

    repository = HrDpCustomerScheduleRepository

    @staticmethod
    def normalize_shift_type(raw_value: Any) -> str:
        raw = str(raw_value or "").strip()
        if raw in {"", "/", "待排", "未排班"}:
            return "/"
        if raw[0] in CUSTOMER_SHIFT_DEFINITIONS:
            return raw[0]
        if "请假" in raw or raw.startswith("事假"):
            return "请假"
        if "调休" in raw:
            return "调休"
        if raw.startswith("休"):
            return "休"
        raise ValueError("客户班次仅支持早、中、午、晚、休、请假、调休或待排")

    @classmethod
    def build_shift_fields(cls, raw_value: Any) -> Dict[str, Any]:
        raw = str(raw_value or "").strip() or "/"
        shift_type = cls.normalize_shift_type(raw)
        definition = CUSTOMER_SHIFT_DEFINITIONS.get(shift_type, {})
        return {
            "shift_type": shift_type,
            "shift_code": raw,
            "start_time": definition.get("start_time"),
            "end_time": definition.get("end_time"),
            "break_start": definition.get("break_start"),
            "break_end": definition.get("break_end"),
            "break_minutes": definition.get("break_minutes", 0),
        }

    @staticmethod
    def _format_row(row, employee=None) -> Dict[str, Any]:
        row_date = _as_date(row.schedule_date)
        return {
            "id": row.id,
            "user_id": row.user_id,
            "user_name": row.user_name,
            "department": employee.department if employee else None,
            "title": employee.title if employee else None,
            "schedule_date": row_date.isoformat() if row_date else None,
            "shift_type": row.shift_type,
            "shift_code": row.shift_code,
            "start_time": _format_time(row.start_time),
            "end_time": _format_time(row.end_time),
            "break_start": _format_time(row.break_start),
            "break_end": _format_time(row.break_end),
            "break_minutes": row.break_minutes,
            "remark": row.remark,
            "source_file": row.source_file,
        }

    @classmethod
    async def get_day_list(
        cls,
        start_date: Union[date, str],
        end_date: Union[date, str],
        scope_users: Optional[List[str]] = None,
        user_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        parsed_start = _as_date(start_date)
        parsed_end = _as_date(end_date)
        if parsed_start is None or parsed_end is None:
            raise ValueError("start_date 和 end_date 必须为 date 或 YYYY-MM-DD 字符串")
        if parsed_start > parsed_end:
            raise ValueError("start_date 不能晚于 end_date")

        employees = _filter_allowed(await HrDpEmployment.all())
        emp_by_uid = {e.user_id or e.user_name: e for e in employees}
        emp_by_name = {e.user_name: e for e in employees if e.user_name}
        scope_id_set = {str(x).strip() for x in (scope_users or []) if str(x).strip()}
        name_keyword = (user_name or "").strip()

        query = HrDpCustomerSchedule.filter(
            schedule_date__gte=parsed_start, schedule_date__lte=parsed_end
        )
        if scope_id_set:
            query = query.filter(user_id__in=list(scope_id_set))
        if name_keyword:
            query = query.filter(user_name__contains=name_keyword)
        rows = await query.order_by("schedule_date", "user_name").all()

        schedules = []
        relevant_employees: Dict[str, Any] = {}
        for row in rows:
            emp = emp_by_uid.get(row.user_id) or emp_by_name.get(row.user_name)
            schedules.append(cls._format_row(row, emp))
            if emp:
                relevant_employees[emp.user_id or emp.user_name] = emp

        if scope_id_set:
            scope_employees = [
                e for e in employees if (e.user_id or e.user_name) in scope_id_set
            ]
        elif name_keyword:
            scope_employees = [
                e for e in employees if name_keyword in (e.user_name or "")
            ]
        else:
            scope_employees = []
        for emp in scope_employees:
            relevant_employees[emp.user_id or emp.user_name] = emp

        people = [
            {
                "user_id": emp.user_id or emp.user_name,
                "user_name": emp.user_name,
                "department": emp.department,
                "title": emp.title,
            }
            for emp in sorted(
                relevant_employees.values(),
                key=lambda item: item.user_name or "",
            )
        ]
        return {
            "start_date": parsed_start.isoformat(),
            "end_date": parsed_end.isoformat(),
            "schedules": schedules,
            "people": people,
        }

    @classmethod
    async def save_day(cls, params) -> Dict[str, Any]:
        emp = None
        if params.user_id:
            emp = await HrDpEmployment.get_or_none(user_id=params.user_id)
        if not emp and params.user_name:
            emp = await HrDpEmployment.get_or_none(user_name=params.user_name)
        if not emp:
            raise ValueError("人员不存在，请先在人员管理中维护")
        if not _is_allowed(emp):
            raise ValueError("该人员不在考勤统计范围内")

        schedule_date = _as_date(params.schedule_date)
        if schedule_date is None:
            raise ValueError("排班日期不正确")
        user_id = emp.user_id or emp.user_name
        user_name = emp.user_name or params.user_name or user_id
        shift_fields = cls.build_shift_fields(params.shift_type)
        defaults = {
            **shift_fields,
            "user_name": user_name,
            "remark": (params.remark or "").strip() or None,
            "source_file": (params.source_file or "").strip() or None,
        }
        obj, _ = await HrDpCustomerSchedule.update_or_create(
            defaults=defaults,
            user_id=user_id,
            schedule_date=schedule_date,
        )
        return cls._format_row(obj, emp)

    @classmethod
    async def batch_save(cls, items) -> Dict[str, Any]:
        saved = []
        for item in items:
            saved.append(await cls.save_day(item))
        return {"count": len(saved), "result": saved}


class HrDpRestDayService(_HrDpBaseService):
    """休息日期服务，直接复用通用增删改查能力。"""

    # 休息日期服务使用休息日期仓储。
    repository = HrDpRestDayRepository


class HrDpLeaveRecordService(_HrDpBaseService):
    """假别记录服务，直接复用通用增删改查能力。"""

    # 假别记录服务使用假别记录仓储。
    repository = HrDpLeaveRecordRepository


class HrDpAttendanceService:
    """区间考勤汇总服务：不落库，实时计算并汇总。"""

    @staticmethod
    def _overlap_seconds(
        first_check: datetime,
        last_check: datetime,
        schedule_start: datetime,
        schedule_end: datetime,
    ) -> float:
        """计算打卡区间与一个排班时段的重合秒数。"""
        start = max(first_check, schedule_start)
        end = min(last_check, schedule_end)
        return max(0.0, (end - start).total_seconds())

    @staticmethod
    def _default_rule_segments(row: Dict[str, Any]) -> List[Dict[str, Any]]:
        """把个人默认班次规则转换成与按日排班一致的时段列表。"""
        work_start = _as_time(row.get("work_start"))
        work_end = _as_time(row.get("work_end"))
        if not work_start or not work_end or work_end <= work_start:
            return []
        return [
            {
                "start_time": work_start,
                "end_time": work_end,
                "room_name": None,
                "remark": None,
            }
        ]

    @staticmethod
    def _format_schedule_segments(
        segments: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """规范化班次时段并按开始时间排序，返回 HH:MM:SS 字符串。"""
        formatted: List[Dict[str, Any]] = []
        for seg in segments:
            start = _as_time(seg.get("start_time"))
            end = _as_time(seg.get("end_time"))
            if start is None or end is None or end <= start:
                continue
            formatted.append(
                {
                    "start_time": start,
                    "end_time": end,
                    "room_name": seg.get("room_name"),
                    "remark": seg.get("remark"),
                }
            )
        formatted.sort(key=lambda item: item["start_time"])
        return [
            {
                "start_time": _format_time(item["start_time"]),
                "end_time": _format_time(item["end_time"]),
                "room_name": item.get("room_name"),
                "remark": item.get("remark"),
            }
            for item in formatted
        ]

    @classmethod
    def _build_detail_from_segments(
        cls,
        row: Dict[str, Any],
        check_date: date,
        check_count: int,
        raw_segments: List[Dict[str, Any]],
        break_start: Optional[time] = None,
        break_end: Optional[time] = None,
        min_work_minutes: Optional[int] = None,
        break_minutes: int = 0,
    ) -> Dict[str, Any]:
        """按一个或多个工作时段计算单日打卡时长、迟到分钟和漏卡次数。"""
        first_check = _as_datetime(row.get("first_check_time"))
        last_check = _as_datetime(row.get("last_check_time"))
        schedule_segments = cls._format_schedule_segments(raw_segments)

        windows: List[Tuple[datetime, datetime]] = []
        for seg in schedule_segments:
            start = _as_time(seg["start_time"])
            end = _as_time(seg["end_time"])
            if start is None or end is None:
                continue
            windows.append(
                (
                    datetime.combine(check_date, start),
                    datetime.combine(check_date, end),
                )
            )

        work_minutes = 0
        late_minutes = 0
        miss_count = 0
        computed_minutes = sum(
            int((end - start).total_seconds() // 60) for start, end in windows
        )

        if windows:
            schedule_start = min(start for start, _ in windows)
            schedule_end = max(end for _, end in windows)

            # 漏卡继续保持整天口径：当天打卡少于 2 次，或全部打卡都在下班后。
            if check_count < 2 or first_check is None or last_check is None:
                miss_count = 1
            elif first_check > schedule_end and last_check > schedule_end:
                miss_count = 1
            else:
                worked_seconds = 0.0
                for window_start, window_end in windows:
                    worked_seconds += cls._overlap_seconds(
                        first_check, last_check, window_start, window_end
                    )
                # 个人默认规则保留固定午休；按日排班由多个时间段之间的空档表示休息。
                if break_start and break_end and break_end > break_start:
                    break_start_dt = datetime.combine(check_date, break_start)
                    break_end_dt = datetime.combine(check_date, break_end)
                    worked_seconds -= cls._overlap_seconds(
                        first_check, last_check, break_start_dt, break_end_dt
                    )
                if break_minutes > 0:
                    worked_seconds = max(0.0, worked_seconds - break_minutes * 60)
                work_minutes = int(max(0.0, worked_seconds) // 60)
                if first_check > schedule_start:
                    late_minutes = int(
                        (first_check - schedule_start).total_seconds() // 60
                    )
        elif 0 < check_count < 2:
            # 没有配置规则时保持原有漏卡口径。
            miss_count = 1

        display_minutes = (
            min_work_minutes if min_work_minutes is not None else computed_minutes
        )
        return {
            "check_date": check_date.isoformat(),
            "work_start": schedule_segments[0]["start_time"] if schedule_segments else None,
            "work_end": schedule_segments[-1]["end_time"] if schedule_segments else None,
            "break_start": _format_time(break_start),
            "break_end": _format_time(break_end),
            "min_work_minutes": display_minutes if schedule_segments else None,
            "check_count": check_count,
            "first_check_time": _format_datetime(first_check),
            "last_check_time": _format_datetime(last_check),
            "work_minutes": work_minutes,
            "late_minutes": late_minutes,
            "miss_count": miss_count,
            "schedule_segments": schedule_segments,
        }

    @classmethod
    def _build_range_detail(
        cls, row: Dict[str, Any], check_date: date, check_count: int
    ) -> Dict[str, Any]:
        """按个人默认班次规则计算单日打卡明细，供其他人员使用。"""
        return cls._build_detail_from_segments(
            row,
            check_date,
            check_count,
            cls._default_rule_segments(row),
            break_start=_as_time(row.get("break_start")),
            break_end=_as_time(row.get("break_end")),
            min_work_minutes=row.get("min_work_minutes"),
        )

    @classmethod
    async def range_summary(
        cls, start_date: Union[date, str], end_date: Union[date, str]
    ) -> Dict[str, Any]:
        """按日期区间汇总每位员工的打卡时长、迟到分钟和漏卡次数。"""
        parsed_start = _as_date(start_date)
        parsed_end = _as_date(end_date)
        if parsed_start is None or parsed_end is None:
            raise ValueError("start_date 和 end_date 必须为 date 或 YYYY-MM-DD 字符串")
        if parsed_start > parsed_end:
            raise ValueError("start_date 不能晚于 end_date")

        rows = await HrDpAttendanceDetailRepository.get_daily_attendance(
            parsed_start, parsed_end
        )
        rest_rows = await HrDpRestDayRepository.model.filter(
            rest_date__gte=parsed_start,
            rest_date__lte=parsed_end,
        ).all()
        rest_dates_by_name: Dict[str, set] = {}
        for rest_row in rest_rows:
            rest_date = _as_date(rest_row.rest_date)
            if rest_row.user_name and rest_date is not None:
                rest_dates_by_name.setdefault(rest_row.user_name, set()).add(rest_date)

        leave_rows = await HrDpLeaveRecordRepository.model.filter(
            leave_date__gte=parsed_start,
            leave_date__lte=parsed_end,
            leave_type__in=["请假", "调休", "事假", "personal", "compoff"],
        ).all()
        leave_dates_by_uid: Dict[str, set] = {}
        leave_dates_by_name: Dict[str, set] = {}
        for leave_row in leave_rows:
            if getattr(leave_row, "leave_type", None) not in {
                "请假",
                "调休",
                "事假",
                "personal",
                "compoff",
            }:
                continue
            leave_date = _as_date(leave_row.leave_date)
            if leave_date is None:
                continue
            if leave_row.user_id:
                leave_dates_by_uid.setdefault(leave_row.user_id, set()).add(leave_date)
            if leave_row.user_name:
                leave_dates_by_name.setdefault(leave_row.user_name, set()).add(leave_date)

        def is_leave_day(
            user_id: Optional[str], user_name: Optional[str], check_date: date
        ) -> bool:
            return check_date in leave_dates_by_uid.get(
                user_id or "", set()
            ) or check_date in leave_dates_by_name.get(user_name or "", set())

        customer_rows = await HrDpCustomerSchedule.filter(
            schedule_date__gte=parsed_start,
            schedule_date__lte=parsed_end,
        ).all()
        customer_by_uid_date: Dict[Tuple[str, date], Any] = {}
        customer_by_name_date: Dict[Tuple[str, date], Any] = {}
        customer_work_days: Dict[Tuple[str, str, date], Any] = {}
        for customer_row in customer_rows:
            customer_date = _as_date(customer_row.schedule_date)
            if customer_date is None:
                continue
            if customer_row.user_id:
                customer_by_uid_date[(customer_row.user_id, customer_date)] = customer_row
            if customer_row.user_name:
                customer_by_name_date[(customer_row.user_name, customer_date)] = customer_row
            if customer_row.shift_type in CUSTOMER_SHIFT_DEFINITIONS:
                day_key = (
                    customer_row.user_id or customer_row.user_name or "",
                    customer_row.user_name or "",
                    customer_date,
                )
                customer_work_days[day_key] = customer_row

        def get_customer_schedule(
            user_id: Optional[str], user_name: Optional[str], check_date: date
        ):
            if user_id and (user_id, check_date) in customer_by_uid_date:
                return customer_by_uid_date[(user_id, check_date)]
            if user_name and (user_name, check_date) in customer_by_name_date:
                return customer_by_name_date[(user_name, check_date)]
            return None

        def build_customer_detail(
            row: Dict[str, Any],
            check_date: date,
            check_count: int,
            customer_row,
        ) -> Dict[str, Any]:
            start_time = _as_time(customer_row.start_time)
            end_time = _as_time(customer_row.end_time)
            segments = (
                [
                    {
                        "start_time": start_time,
                        "end_time": end_time,
                        "room_name": None,
                        "remark": customer_row.remark,
                    }
                ]
                if start_time and end_time and end_time > start_time
                else []
            )
            return cls._build_detail_from_segments(
                row,
                check_date,
                check_count,
                segments,
                break_start=_as_time(customer_row.break_start),
                break_end=_as_time(customer_row.break_end),
                min_work_minutes=480 if segments else None,
                break_minutes=int(customer_row.break_minutes or 0),
            )

        schedule_rows = await HrDpShiftSchedule.filter(
            schedule_date__gte=parsed_start,
            schedule_date__lte=parsed_end,
        ).all()
        anchor_by_uid_date: Dict[Tuple[str, date], Any] = {}
        anchor_by_name_date: Dict[Tuple[str, date], Any] = {}
        anchor_work_days: Dict[Tuple[str, str, date], Dict[str, Any]] = {}
        for schedule_row in schedule_rows:
            schedule_date = _as_date(schedule_row.schedule_date)
            if schedule_date is None:
                continue
            if schedule_row.user_id:
                anchor_by_uid_date[(schedule_row.user_id, schedule_date)] = schedule_row
            if schedule_row.user_name:
                anchor_by_name_date[(schedule_row.user_name, schedule_date)] = schedule_row
            if schedule_row.mode != "shift":
                continue
            segments = HrDpShiftScheduleService._decode_segments(
                schedule_row.segments_json
            )
            if not segments:
                continue
            day_key = (
                schedule_row.user_id or schedule_row.user_name or "",
                schedule_row.user_name or "",
                schedule_date,
            )
            anchor_work_days[day_key] = {
                "user_id": schedule_row.user_id,
                "user_name": schedule_row.user_name,
                "date": schedule_date,
                "segments": segments,
            }

        def get_anchor_schedule(
            user_id: Optional[str], user_name: Optional[str], check_date: date
        ):
            if user_id and (user_id, check_date) in anchor_by_uid_date:
                return anchor_by_uid_date[(user_id, check_date)]
            if user_name and (user_name, check_date) in anchor_by_name_date:
                return anchor_by_name_date[(user_name, check_date)]
            return None

        legacy_rows = await HrDpLegacyShiftSchedule.filter(
            schedule_date__gte=parsed_start,
            schedule_date__lte=parsed_end,
        ).all()
        legacy_by_uid_date: Dict[Tuple[str, date], List[Dict[str, Any]]] = {}
        legacy_by_name_date: Dict[Tuple[str, date], List[Dict[str, Any]]] = {}
        legacy_days: Dict[Tuple[str, str, date], Dict[str, Any]] = {}
        for legacy_row in legacy_rows:
            legacy_date = _as_date(legacy_row.schedule_date)
            if legacy_date is None:
                continue
            segment = {
                "start_time": legacy_row.start_time,
                "end_time": legacy_row.end_time,
                "room_name": legacy_row.room_name,
                "remark": legacy_row.remark,
            }
            if legacy_row.user_id:
                legacy_by_uid_date.setdefault(
                    (legacy_row.user_id, legacy_date), []
                ).append(segment)
            if legacy_row.user_name:
                legacy_by_name_date.setdefault(
                    (legacy_row.user_name, legacy_date), []
                ).append(segment)
            day_key = (
                legacy_row.user_id or legacy_row.user_name or "",
                legacy_row.user_name or "",
                legacy_date,
            )
            day_info = legacy_days.get(day_key)
            if day_info is None:
                day_info = {
                    "user_id": legacy_row.user_id,
                    "user_name": legacy_row.user_name,
                    "date": legacy_date,
                    "segments": [],
                }
                legacy_days[day_key] = day_info
            day_info["segments"].append(segment)

        employee_by_name: Dict[str, Dict[str, Any]] = {}
        for row in rows:
            if row.get("user_name"):
                employee_by_name[row["user_name"]] = row

        people: Dict[str, Dict[str, Any]] = {}
        processed_dates: set = set()
        for row in rows:
            if not _is_allowed(row):
                continue
            user_name = row.get("user_name")
            if not user_name:
                continue

            summary = people.get(user_name)
            if summary is None:
                summary = {
                    "employment_id": row.get("employment_id"),
                    "user_name": user_name,
                    "department": row.get("department"),
                    "user_id": row.get("user_id"),
                    "title": row.get("title"),
                    "work_minutes": 0,
                    "late_minutes": 0,
                    "miss_count": 0,
                    "details": [],
                }
                people[user_name] = summary

            check_date = _as_date(row.get("check_date"))
            check_count = int(row.get("check_count") or 0)
            user_id = row.get("user_id")
            if check_date is None or check_count <= 0:
                continue

            if _uses_new_schedule(row):
                customer_row = get_customer_schedule(user_id, user_name, check_date)
                if customer_row:
                    if customer_row.shift_type in {"休", "/"}:
                        continue
                    if customer_row.shift_type in {"请假", "调休"}:
                        detail = cls._build_detail_from_segments(
                            row, check_date, check_count, []
                        )
                        detail["late_minutes"] = 0
                        detail["miss_count"] = 0
                    else:
                        detail = build_customer_detail(
                            row, check_date, check_count, customer_row
                        )
                else:
                    anchor_row = get_anchor_schedule(user_id, user_name, check_date)
                    if not anchor_row or anchor_row.mode != "shift":
                        continue
                    daily_segments = HrDpShiftScheduleService._decode_segments(
                        anchor_row.segments_json
                    )
                    if not daily_segments:
                        continue
                    detail = cls._build_detail_from_segments(
                        row, check_date, check_count, daily_segments
                    )
                    if is_leave_day(user_id, user_name, check_date):
                        detail["late_minutes"] = 0
                        detail["miss_count"] = 0
            else:
                if check_date in rest_dates_by_name.get(user_name, set()):
                    continue
                daily_segments = []
                if user_id:
                    daily_segments = legacy_by_uid_date.get((user_id, check_date), [])
                if not daily_segments:
                    daily_segments = legacy_by_name_date.get(
                        (user_name, check_date), []
                    )
                if daily_segments:
                    detail = cls._build_detail_from_segments(
                        row, check_date, check_count, daily_segments
                    )
                else:
                    detail = cls._build_range_detail(
                        row, check_date, check_count
                    )
                if is_leave_day(user_id, user_name, check_date):
                    detail["late_minutes"] = 0
                    detail["miss_count"] = 0

            summary["details"].append(detail)
            summary["work_minutes"] += detail["work_minutes"]
            summary["late_minutes"] += detail["late_minutes"]
            summary["miss_count"] += detail["miss_count"]
            processed_dates.add((user_name, check_date))

        # 客户排班优先级最高：客户工作日即使没有任何打卡，也按客户班次生成记录。
        for day_info in customer_work_days.values():
            user_name = day_info.user_name
            check_date = _as_date(day_info.schedule_date)
            if (
                not user_name
                or check_date is None
                or (user_name, check_date) in processed_dates
            ):
                continue
            summary = people.get(user_name)
            if summary is None:
                continue
            employee = employee_by_name.get(user_name)
            if employee and not _uses_new_schedule(employee):
                continue
            detail = build_customer_detail({}, check_date, 0, day_info)
            summary["details"].append(detail)
            summary["work_minutes"] += detail["work_minutes"]
            summary["late_minutes"] += detail["late_minutes"]
            summary["miss_count"] += detail["miss_count"]
            processed_dates.add((user_name, check_date))

        # 客户排班未覆盖时，使用主播排班表补漏卡。
        for day_info in anchor_work_days.values():
            user_name = day_info.get("user_name")
            check_date = day_info["date"]
            if not user_name or (user_name, check_date) in processed_dates:
                continue
            if get_customer_schedule(day_info.get("user_id"), user_name, check_date):
                continue
            summary = people.get(user_name)
            if summary is None:
                continue
            employee = employee_by_name.get(user_name)
            if employee and not _uses_new_schedule(employee):
                continue
            detail = cls._build_detail_from_segments(
                {}, check_date, 0, day_info["segments"]
            )
            if is_leave_day(day_info.get("user_id"), user_name, check_date):
                detail["late_minutes"] = 0
                detail["miss_count"] = 0
            summary["details"].append(detail)
            summary["work_minutes"] += detail["work_minutes"]
            summary["late_minutes"] += detail["late_minutes"]
            summary["miss_count"] += detail["miss_count"]
            processed_dates.add((user_name, check_date))

        # 其他人员继续使用旧按日排班与休息日期逻辑。
        for day_info in legacy_days.values():
            user_name = day_info.get("user_name")
            check_date = day_info["date"]
            if (
                not user_name
                or (user_name, check_date) in processed_dates
                or check_date in rest_dates_by_name.get(user_name, set())
            ):
                continue
            employee = employee_by_name.get(user_name)
            if employee and _uses_new_schedule(employee):
                continue
            summary = people.get(user_name)
            if summary is None:
                continue
            detail = cls._build_detail_from_segments(
                {}, check_date, 0, day_info["segments"]
            )
            if is_leave_day(day_info.get("user_id"), user_name, check_date):
                detail["late_minutes"] = 0
                detail["miss_count"] = 0
            summary["details"].append(detail)
            summary["work_minutes"] += detail["work_minutes"]
            summary["late_minutes"] += detail["late_minutes"]
            summary["miss_count"] += detail["miss_count"]
            processed_dates.add((user_name, check_date))

        result = sorted(people.values(), key=lambda item: item["user_name"] or "")
        for item in result:
            item["details"].sort(key=lambda detail: detail["check_date"])

        return {
            "start_date": parsed_start.isoformat(),
            "end_date": parsed_end.isoformat(),
            "result": result,
        }


class WorkspaceHrDpPermissionService:
    """人力行政部工作台菜单与按钮权限初始化服务（重复执行不会重复创建）。"""

    # 需要初始化的菜单定义列表；当前仅包含人力行政部工作台一个菜单。
    MENUS = [
        {
            "code": "HrDp",
            "name": "HrDp",
            "path": "/workspace/hr_dp",
            "component": "/workspace/hr_dp/index",
            "title": "menus.workspace.hr_dp",
            "icon": "&#xe608;",
            "order": 2,
            "parent": "Workspace",
        },
    ]

    # 需要初始化的按钮权限定义，每项依次为：
    # (权限编码, 多语言标题键, 显示顺序)。
    BUTTONS = [
        ("hr-dp:btn:list", "buttons.list", 1),
        ("hr-dp:btn:info", "buttons.info", 2),
        ("hr-dp:btn:add", "buttons.add", 3),
        ("hr-dp:btn:update", "buttons.update", 4),
        ("hr-dp:btn:delete", "buttons.delete", 5),
    ]

    @classmethod
    async def ensure_permissions(cls, redis=None) -> bool:
        """确保菜单、按钮权限以及管理员角色授权均已存在且内容最新。

        Args:
            redis: 可选的 Redis 客户端；有权限变更时用于清理用户路由缓存。

        Returns:
            本次执行是否创建或更新了菜单、按钮或角色授权数据。
        """
        # 延迟导入权限相关模型和缓存键配置，避免模块加载时产生循环依赖。
        from modules import SystemPermission, SystemRole, SystemRolePermission
        from utils.get_redis import RedisKeyConfig

        # 标记本次初始化是否产生了任何数据变更。
        changed = False
        # 菜单编码到数据库主键的映射，供按钮权限关联父菜单使用。
        menu_ids: dict = {}

        # menu 为当前需要初始化或同步的菜单定义。
        for menu in cls.MENUS:
            # 菜单的父级权限主键；没有父级时保持 None。
            parent_id = None
            # 定义了父级菜单时，按名称和菜单类型查询父级主键。
            if menu["parent"]:
                # 父菜单 ORM 记录；不存在时为 None。
                parent = await SystemPermission.get_or_none(
                    name=menu["parent"], menu_type=0, is_del=False
                )
                # 仅父菜单存在时记录其主键。
                parent_id = parent.id if parent else None
            # 按名称和菜单类型查询当前菜单，用于判断是新增还是同步更新。
            obj = await SystemPermission.get_or_none(
                name=menu["name"], menu_type=0, is_del=False
            )
            # 菜单不存在时创建完整菜单记录。
            if not obj:
                # 新创建后的菜单 ORM 对象会回填数据库主键。
                obj = await SystemPermission.create(
                    menu_type=0,
                    code=menu["code"],
                    parent_id=parent_id,
                    name=menu["name"],
                    path=menu["path"],
                    component=menu["component"],
                    title=menu["title"],
                    icon=menu["icon"],
                    order=menu["order"],
                )
                # 新建菜单说明初始化数据已发生变化。
                changed = True
            else:
                # field 为字段名、value 为菜单目标值；
                # 仅收集数据库现有值与目标定义不一致的字段，避免无意义更新。
                updates = {
                    field: value
                    for field, value in {
                        "parent_id": parent_id,
                        "path": menu["path"],
                        "component": menu["component"],
                        "title": menu["title"],
                        "icon": menu["icon"],
                        "order": menu["order"],
                    }.items()
                    if getattr(obj, field) != value
                }
                # 存在差异时逐字段写入 ORM 对象，并只持久化变化的字段。
                if updates:
                    # field 为字段名，value 为目标值。
                    for field, value in updates.items():
                        setattr(obj, field, value)
                    await obj.save(update_fields=list(updates.keys()))
                    # 更新菜单说明初始化数据已发生变化。
                    changed = True
            # 记录菜单编码与主键，后续按钮关联父菜单时使用。
            menu_ids[menu["code"]] = obj.id

        # 人力行政部菜单主键，是所有按钮权限的父节点。
        hr_dp_menu_id = menu_ids["HrDp"]
        # 当前已存在的菜单权限主键列表；后续会继续追加按钮权限主键。
        permission_ids = list(menu_ids.values())

        # code 为按钮权限编码，title 为多语言标题键，order 为显示顺序。
        for code, title, order in cls.BUTTONS:
            # 按权限编码和按钮类型查询现有按钮权限。
            btn = await SystemPermission.get_or_none(code=code, menu_type=1, is_del=False)
            # 按钮权限不存在时创建，并挂到人力行政部菜单下。
            if not btn:
                # 新建按钮 ORM 对象，其 id 会在创建后自动回填。
                btn = await SystemPermission.create(
                    menu_type=1,
                    code=code,
                    parent_id=hr_dp_menu_id,
                    name=code,
                    title=title,
                    order=order,
                )
                # 新建按钮权限说明初始化数据已发生变化。
                changed = True
            else:
                # field 为字段名、value 为按钮目标值；
                # 只收集父菜单、标题或排序发生变化的字段。
                updates = {
                    field: value
                    for field, value in {
                        "parent_id": hr_dp_menu_id,
                        "title": title,
                        "order": order,
                    }.items()
                    if getattr(btn, field) != value
                }
                # 存在差异时同步更新按钮权限的相应字段。
                if updates:
                    # field 为字段名，value 为目标值。
                    for field, value in updates.items():
                        setattr(btn, field, value)
                    await btn.save(update_fields=list(updates.keys()))
                    # 更新按钮权限说明初始化数据已发生变化。
                    changed = True
            # 将当前按钮权限主键加入统一授权列表。
            permission_ids.append(btn.id)

        # 查询所有未删除的管理员角色，确保它们拥有上述全部菜单和按钮权限。
        admin_roles = await SystemRole.filter(code="admin", is_del=False).all()
        # role 为当前需要补齐权限的管理员角色。
        for role in admin_roles:
            # perm_id 为当前需要检查的菜单或按钮权限主键。
            for perm_id in permission_ids:
                # 判断该角色是否已经拥有当前权限。
                exists = await SystemRolePermission.filter(
                    role_id=role.id, permission_id=perm_id, is_del=False
                ).exists()
                # 缺少授权时新增角色权限关联。
                if not exists:
                    await SystemRolePermission.create(
                        role_id=role.id, permission_id=perm_id
                    )
                    # 新增角色授权说明初始化数据已发生变化。
                    changed = True

        # 只有权限数据确实发生变化时才清理缓存，减少无谓的 Redis 操作。
        if changed and redis:
            # 查找所有已缓存的用户路由键。
            route_keys = await redis.keys(f"{RedisKeyConfig.USER_ROUTES.key}:*")
            # 存在缓存键时一次性删除，使各角色下次请求重新加载路由权限。
            if route_keys:
                await redis.delete(*route_keys)

        # 告知调用方本次初始化是否产生了变更。
        return changed
