# _*_ coding : UTF-8 _*_
# @File : model.py
# @Comment : 人力行政部工作台数据模型
from datetime import time

from tortoise import fields, models


class HrDpEmployment(models.Model):
    """人员表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    create_time = fields.DatetimeField(
        null=True, description="创建时间", source_field="create_time"
    )
    user_name = fields.CharField(
        max_length=255, null=True, unique=True, description="姓名", source_field="user_name"
    )
    department = fields.CharField(
        max_length=255, null=True, description="部门", source_field="department"
    )
    user_id = fields.CharField(
        max_length=255, null=True, description="用户ID", source_field="user_id"
    )
    title = fields.CharField(
        max_length=255, null=True, description="职位", source_field="title"
    )

    class Meta:
        app = "hr_dp"
        table = "hr_dp_employment"
        table_description = "人员表"
        ordering = ["id"]


class HrDpClockRecord(models.Model):
    """打卡记录表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    create_time = fields.DatetimeField(
        null=True, description="创建时间", source_field="create_time"
    )
    user_name = fields.CharField(
        max_length=255, null=True, description="姓名", source_field="user_name"
    )
    user_check_time = fields.DatetimeField(
        null=True, description="打卡时间", source_field="user_check_time"
    )
    check_type = fields.CharField(
        max_length=255, null=True, description="打卡类型", source_field="check_type"
    )

    class Meta:
        app = "hr_dp"
        table = "hr_dp_clock_record"
        table_description = "打卡记录表"
        ordering = ["id"]


class HrDpShiftRule(models.Model):
    """班次规则表：一个职位一套打卡规则"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    title = fields.CharField(
        max_length=255, null=True, description="职位", source_field="title"
    )
    user_id = fields.CharField(
        max_length=255, null=True, unique=True, description="钉钉userid（每人一条规则）",
        source_field="user_id"
    )
    user_name = fields.CharField(
        max_length=255, null=True, description="姓名", source_field="user_name"
    )
    work_start = fields.TimeField(
        null=False, default=time(8, 30), description="规定上班时间，默认08:30",
        source_field="work_start"
    )
    work_end = fields.TimeField(
        null=False, default=time(18, 0), description="规定下班时间，默认18:00",
        source_field="work_end"
    )
    break_start = fields.TimeField(
        null=True, default=time(12, 0), description="午休开始，默认12:00",
        source_field="break_start"
    )
    break_end = fields.TimeField(
        null=True, default=time(13, 30), description="午休结束，默认13:30",
        source_field="break_end"
    )
    min_work_minutes = fields.IntField(
        default=480, description="规定工时（分钟）", source_field="min_work_minutes"
    )

    class Meta:
        app = "hr_dp"
        table = "hr_dp_shift_rule"
        table_description = "班次规则表"
        ordering = ["id"]


class HrDpShiftSchedule(models.Model):
    """主播按日排班表：每位人员每天一条记录，包含多个工作时段。"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    user_id = fields.CharField(
        max_length=255, null=False, description="钉钉userid", source_field="user_id"
    )
    user_name = fields.CharField(
        max_length=255, null=False, description="姓名", source_field="user_name"
    )
    schedule_date = fields.DateField(
        null=False, description="排班日期", source_field="schedule_date"
    )
    mode = fields.CharField(
        max_length=20,
        default="shift",
        description="排班状态：shift / rest / pending",
        source_field="mode",
    )
    segments_json = fields.TextField(
        null=True, description="工作时段 JSON", source_field="segments_json"
    )
    reason = fields.CharField(
        max_length=200, null=True, description="休息或待排原因", source_field="reason"
    )
    source_file = fields.CharField(
        max_length=255, null=True, description="来源文件", source_field="source_file"
    )

    class Meta:
        app = "hr_dp"
        table = "hr_dp_anchor_schedule"
        table_description = "主播按日排班表"
        ordering = ["schedule_date", "user_name", "id"]
        unique_together = (("user_id", "schedule_date"),)


class HrDpLegacyShiftSchedule(models.Model):
    """其他人员的旧按日排班时段表，仅供区间考勤兼容读取。"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    user_id = fields.CharField(
        max_length=255, null=False, description="钉钉userid", source_field="user_id"
    )
    user_name = fields.CharField(
        max_length=255, null=False, description="姓名", source_field="user_name"
    )
    schedule_date = fields.DateField(
        null=False, description="排班日期", source_field="schedule_date"
    )
    start_time = fields.TimeField(
        null=False, description="上班时间", source_field="start_time"
    )
    end_time = fields.TimeField(
        null=False, description="下班时间", source_field="end_time"
    )
    room_name = fields.CharField(
        max_length=100, null=True, description="直播间或岗位", source_field="room_name"
    )
    remark = fields.CharField(
        max_length=200, null=True, description="备注", source_field="remark"
    )

    class Meta:
        app = "hr_dp"
        table = "hr_dp_shift_schedule"
        table_description = "其他人员旧按日排班时段表"
        ordering = ["schedule_date", "start_time", "id"]
        unique_together = (("user_id", "schedule_date", "start_time"),)


class HrDpCustomerSchedule(models.Model):
    """客户排班表：每位人员每天一条客户确认的班次。"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    user_id = fields.CharField(
        max_length=255, null=False, description="钉钉userid", source_field="user_id"
    )
    user_name = fields.CharField(
        max_length=255, null=False, description="姓名", source_field="user_name"
    )
    schedule_date = fields.DateField(
        null=False, description="排班日期", source_field="schedule_date"
    )
    shift_type = fields.CharField(
        max_length=20, null=False, description="标准班次：早/中/午/晚/休/请假/调休/待排",
        source_field="shift_type"
    )
    shift_code = fields.CharField(
        max_length=50, null=False, description="客户原始班次标记", source_field="shift_code"
    )
    start_time = fields.TimeField(
        null=True, description="上班时间", source_field="start_time"
    )
    end_time = fields.TimeField(
        null=True, description="下班时间", source_field="end_time"
    )
    break_start = fields.TimeField(
        null=True, description="固定休息开始", source_field="break_start"
    )
    break_end = fields.TimeField(
        null=True, description="固定休息结束", source_field="break_end"
    )
    break_minutes = fields.IntField(
        default=0, description="班次内用餐扣减分钟", source_field="break_minutes"
    )
    remark = fields.CharField(
        max_length=200, null=True, description="备注", source_field="remark"
    )
    source_file = fields.CharField(
        max_length=255, null=True, description="来源文件", source_field="source_file"
    )

    class Meta:
        app = "hr_dp"
        table = "hr_dp_customer_schedule"
        table_description = "客户排班表"
        ordering = ["schedule_date", "user_name", "id"]
        unique_together = (("user_id", "schedule_date"),)


class HrDpRestDay(models.Model):
    """员工个人休息日期表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    user_name = fields.CharField(
        max_length=255, null=False, description="员工姓名", source_field="user_name"
    )
    rest_date = fields.DateField(
        null=False, description="休息日期", source_field="rest_date"
    )
    reason = fields.CharField(
        max_length=100, null=True, description="原因", source_field="reason"
    )

    class Meta:
        app = "hr_dp"
        table = "hr_dp_rest_day"
        table_description = "员工个人休息日期表"
        ordering = ["user_name", "-rest_date"]
        unique_together = (("user_name", "rest_date"),)


class HrDpLeaveRecord(models.Model):
    """假别记录表：请假/调休"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    user_id = fields.CharField(
        max_length=255, null=False, description="钉钉userid", source_field="user_id"
    )
    user_name = fields.CharField(
        max_length=255, null=True, description="姓名", source_field="user_name"
    )
    leave_date = fields.DateField(
        null=False, description="发生日期", source_field="leave_date"
    )
    leave_type = fields.CharField(
        max_length=20, null=False, description="类型：请假或调休",
        source_field="leave_type"
    )
    hours = fields.DecimalField(
        max_digits=5, decimal_places=2, null=False, description="小时数",
        source_field="hours"
    )
    remark = fields.CharField(
        max_length=200, null=True, description="备注", source_field="remark"
    )

    class Meta:
        app = "hr_dp"
        table = "hr_dp_leave_record"
        table_description = "假别记录表"
        ordering = ["-leave_date", "id"]
