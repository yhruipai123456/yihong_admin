# _*_ coding : UTF-8 _*_
# @File : repository.py
# @Comment : 人力行政部工作台数据访问层（CRUD + 批量写入）
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

from tortoise import Tortoise

from modules.workspace_hr_dp.model import (
    HrDpClockRecord,
    HrDpCustomerSchedule,
    HrDpEmployment,
    HrDpLeaveRecord,
    HrDpRestDay,
    HrDpShiftSchedule,
    HrDpShiftRule,
)


class _HrDpBaseRepository:
    """通用数据访问基类。

    注意：这两张业务表没有 is_del 软删除字段，删除操作均为物理删除。
    """

    model = None
    # 用于 upsert 的唯一键字段（存在则更新，不存在则新增）
    unique_fields: List[str] = []

    # ---------------- 查询 ----------------

    @classmethod
    async def get_list(
        cls,
        page: int,
        page_size: int,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[List[str]] = None,
    ) -> Tuple[List[dict], int]:
        query = cls.model.all()
        if filters:
            query = query.filter(**filters)
        total = await query.count()
        query = query.order_by(*(order_by or ["-id"]))
        items = await query.offset((page - 1) * page_size).limit(page_size).values()
        return list(items), total

    @classmethod
    async def get_info(cls, record_id: int) -> Optional[dict]:
        rows = await cls.model.filter(id=record_id).values()
        return rows[0] if rows else None

    @classmethod
    async def get_by_id(cls, record_id: int):
        return await cls.model.get_or_none(id=record_id)

    # ---------------- 批量写入 ----------------

    @classmethod
    def _unique_key(cls, item: Dict[str, Any]) -> Optional[Tuple]:
        """由 item 构造唯一键元组；任一唯一键字段为空则返回 None（无法匹配）。"""
        if not cls.unique_fields:
            return None
        key = []
        for field in cls.unique_fields:
            value = item.get(field)
            if value is None:
                return None
            key.append(value)
        return tuple(key)

    @classmethod
    async def _load_existing_by_keys(cls, keys: List[Tuple]) -> Dict[Tuple, Any]:
        """一次性查出这些唯一键对应的已存在记录，返回 {唯一键: 记录}。"""
        if not keys:
            return {}
        wanted = set(keys)
        first_field = cls.unique_fields[0]
        first_values = {key[0] for key in keys}
        rows = await cls.model.filter(
            **{f"{first_field}__in": list(first_values)}
        ).all()

        result: Dict[Tuple, Any] = {}
        for row in rows:
            key = tuple(getattr(row, field) for field in cls.unique_fields)
            if key in wanted:
                result[key] = row
        return result

    @classmethod
    async def batch_create(cls, rows: List[Dict[str, Any]]) -> int:
        """批量插入，返回插入条数。"""
        if not rows:
            return 0
        await cls.model.bulk_create([cls.model(**row) for row in rows])
        return len(rows)

    @classmethod
    async def create(
        cls, data: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> Dict[str, int]:
        """批量 upsert：按唯一键存在则更新、不存在则新增。

        返回 {"created": 新增条数, "updated": 更新条数}。
        """
        if isinstance(data, dict):
            data = [data]
        items = [it for it in data if isinstance(it, dict) and it]
        if not items:
            return {"created": 0, "updated": 0}

        create_rows: List[Dict[str, Any]] = []
        key_to_item: Dict[Tuple, Dict[str, Any]] = {}
        for it in items:
            key = cls._unique_key(it)
            if key is None:
                create_rows.append(it)
            else:
                key_to_item[key] = it

        existing = await cls._load_existing_by_keys(list(key_to_item.keys()))

        update_objs = []
        update_fields = set()
        for key, it in key_to_item.items():
            obj = existing.get(key)
            if obj is None:
                create_rows.append(it)
            else:
                obj.update_from_dict(it)
                update_objs.append(obj)
                update_fields.update(it.keys())

        created = await cls.batch_create(create_rows)

        updated = 0
        if update_objs:
            await cls.model.bulk_update(update_objs, fields=list(update_fields))
            updated = len(update_objs)

        return {"created": created, "updated": updated}

    # ---------------- 单条增删改 ----------------

    @classmethod
    async def update(cls, record_id: int, data: Dict[str, Any]):
        obj = await cls.get_by_id(record_id)
        if not obj:
            return None
        await obj.update_from_dict(data).save()
        return obj

    @classmethod
    async def delete(cls, record_id: int) -> bool:
        obj = await cls.get_by_id(record_id)
        if not obj:
            return False
        await obj.delete()
        return True

    @classmethod
    async def batch_delete(cls, ids: List[int]) -> Tuple[int, int]:
        """返回 (实际删除数, 未找到数)"""
        if not ids:
            return 0, 0
        existing_ids = set(
            await cls.model.filter(id__in=ids).values_list("id", flat=True)
        )
        if existing_ids:
            await cls.model.filter(id__in=list(existing_ids)).delete()
        return len(existing_ids), len(ids) - len(existing_ids)


class HrDpEmploymentRepository(_HrDpBaseRepository):
    """人员数据访问层。唯一键：user_name（表上有 UNIQUE 约束）。"""

    model = HrDpEmployment
    unique_fields = ["user_name"]


class HrDpClockRecordRepository(_HrDpBaseRepository):
    """打卡记录数据访问层。无唯一键，新增走纯批量插入。"""

    model = HrDpClockRecord
    unique_fields = []


class HrDpShiftRuleRepository(_HrDpBaseRepository):
    """班次规则数据访问层。唯一键：user_id（每人一条规则）。"""

    model = HrDpShiftRule
    unique_fields = ["user_id"]


class HrDpShiftScheduleRepository(_HrDpBaseRepository):
    """主播按日排班数据访问层。唯一键：user_id + schedule_date。"""

    model = HrDpShiftSchedule
    unique_fields = ["user_id", "schedule_date"]

    @classmethod
    async def delete_by_user_date(cls, user_id: str, schedule_date: date) -> int:
        """删除某个人员某一天的排班记录，返回删除条数。"""
        return await cls.model.filter(
            user_id=user_id, schedule_date=schedule_date
        ).delete()


class HrDpCustomerScheduleRepository(_HrDpBaseRepository):
    """客户排班数据访问层。唯一键：user_id + schedule_date。"""

    model = HrDpCustomerSchedule
    unique_fields = ["user_id", "schedule_date"]


class HrDpRestDayRepository(_HrDpBaseRepository):
    """员工个人休息日期数据访问层。唯一键：(user_name, rest_date)。"""

    model = HrDpRestDay
    unique_fields = ["user_name", "rest_date"]


class HrDpLeaveRecordRepository(_HrDpBaseRepository):
    """假别记录数据访问层。无唯一键，纯新增。"""

    model = HrDpLeaveRecord
    unique_fields = []


class HrDpAttendanceDetailRepository:
    """人员班次与每日打卡明细数据访问层（原生 SQL 联表查询）。"""

    DB_CONNECTION = "product_dp"

    @classmethod
    async def get_daily_attendance(
        cls,
        start_date: Union[date, str],
        end_date: Union[date, str],
    ) -> List[dict]:
        """查询日期区间内全部人员的班次规则及每日首末打卡时间。

        Args:
            start_date: 开始日期（含），支持 date 或 YYYY-MM-DD 字符串。
            end_date: 结束日期（含），支持 date 或 YYYY-MM-DD 字符串。

        Returns:
            人员、班次规则与当日打卡汇总组成的字典列表，按姓名升序排列。
        """
        if isinstance(start_date, str):
            start_date = date.fromisoformat(start_date)
        if isinstance(end_date, str):
            end_date = date.fromisoformat(end_date)
        if (
            not isinstance(start_date, date)
            or isinstance(start_date, datetime)
            or not isinstance(end_date, date)
            or isinstance(end_date, datetime)
        ):
            raise ValueError("start_date 和 end_date 必须为 date 或 YYYY-MM-DD 字符串")
        if start_date > end_date:
            raise ValueError("start_date 不能晚于 end_date")

        range_start = datetime.combine(start_date, time.min)
        range_end = datetime.combine(end_date + timedelta(days=1), time.min)
        sql = """
            SELECT
                e.id AS employment_id,
                e.user_name,
                e.department,
                e.user_id,
                e.title,
                s.work_start,
                s.work_end,
                s.break_start,
                s.break_end,
                s.min_work_minutes,
                c.check_count,
                c.check_date,
                c.first_check_time,
                c.last_check_time
            FROM hr_dp_employment e
            LEFT JOIN hr_dp_shift_rule s
                ON s.user_name = e.user_name
            LEFT JOIN (
                SELECT
                    user_name,
                    DATE(user_check_time) AS check_date,
                    MIN(user_check_time) AS first_check_time,
                    MAX(user_check_time) AS last_check_time,
                    COUNT(*) AS check_count
                FROM hr_dp_clock_record
                WHERE user_check_time >= %s
                  AND user_check_time < %s
                GROUP BY user_name, DATE(user_check_time)
            ) c
                ON c.user_name = e.user_name
            ORDER BY e.user_name, c.check_date
        """
        conn = Tortoise.get_connection(cls.DB_CONNECTION)
        return await conn.execute_query_dict(
            sql, [range_start, range_end]
        )


