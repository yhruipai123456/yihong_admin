# _*_ coding : UTF-8 _*_
# @File : schema.py
# @Comment : 人力行政部工作台参数与响应模型
from datetime import date, datetime, time
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class EmploymentParams(BaseModel):
    """人员新增/修改参数"""

    model_config = ConfigDict()

    user_name: Optional[str] = Field(default=None, max_length=255, description="姓名")
    department: Optional[str] = Field(default=None, max_length=255, description="部门")
    user_id: Optional[str] = Field(default=None, max_length=255, description="用户ID")
    title: Optional[str] = Field(default=None, max_length=255, description="职位")


class EmploymentInfo(BaseModel):
    """人员信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    create_time: Optional[datetime] = Field(default=None, description="创建时间")
    user_name: Optional[str] = Field(default=None, description="姓名")
    department: Optional[str] = Field(default=None, description="部门")
    user_id: Optional[str] = Field(default=None, description="用户ID")
    title: Optional[str] = Field(default=None, description="职位")


class ClockRecordParams(BaseModel):
    """打卡记录新增/修改参数"""

    model_config = ConfigDict()

    user_name: Optional[str] = Field(default=None, max_length=255, description="姓名")
    user_check_time: Optional[datetime] = Field(default=None, description="打卡时间")
    check_type: Optional[str] = Field(default=None, max_length=255, description="打卡类型")


class ClockRecordInfo(BaseModel):
    """打卡记录信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    create_time: Optional[datetime] = Field(default=None, description="创建时间")
    user_name: Optional[str] = Field(default=None, description="姓名")
    user_check_time: Optional[datetime] = Field(default=None, description="打卡时间")
    check_type: Optional[str] = Field(default=None, description="打卡类型")


# ==================== 班次规则 ====================


class ShiftRuleParams(BaseModel):
    """班次规则新增/修改参数"""

    model_config = ConfigDict()

    title: Optional[str] = Field(default=None, max_length=255, description="职位")
    user_id: Optional[str] = Field(default=None, max_length=255, description="钉钉userid")
    user_name: Optional[str] = Field(default=None, max_length=255, description="姓名")
    work_start: Optional[time] = Field(default=None, description="规定上班时间")
    work_end: Optional[time] = Field(default=None, description="规定下班时间")
    break_start: Optional[time] = Field(default=None, description="午休开始")
    break_end: Optional[time] = Field(default=None, description="午休结束")
    min_work_minutes: Optional[int] = Field(default=None, description="规定工时（分钟）")


class ShiftRuleInfo(BaseModel):
    """班次规则信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    title: Optional[str] = Field(default=None, description="职位")
    user_id: Optional[str] = Field(default=None, description="钉钉userid")
    user_name: Optional[str] = Field(default=None, description="姓名")
    work_start: Optional[time] = Field(default=None, description="规定上班时间")
    work_end: Optional[time] = Field(default=None, description="规定下班时间")
    break_start: Optional[time] = Field(default=None, description="午休开始")
    break_end: Optional[time] = Field(default=None, description="午休结束")
    min_work_minutes: Optional[int] = Field(default=None, description="规定工时（分钟）")


# ==================== 按日排班 ====================


class ShiftScheduleSegmentParams(BaseModel):
    """单个工作时段参数"""

    model_config = ConfigDict()

    start_time: time = Field(..., description="开始时间")
    end_time: time = Field(..., description="结束时间")
    room_name: Optional[str] = Field(default=None, max_length=100, description="直播间或岗位")
    remark: Optional[str] = Field(default=None, max_length=200, description="备注")


class ShiftScheduleDayParams(BaseModel):
    """按人按天保存排班参数：排班 / 休息 / 待排。"""

    model_config = ConfigDict()

    user_id: str = Field(..., max_length=255, description="钉钉userid")
    user_name: Optional[str] = Field(default=None, max_length=255, description="姓名")
    schedule_date: date = Field(..., description="排班日期")
    mode: Literal["shift", "rest", "pending"] = Field(
        default="shift", description="排班状态：shift 排班，rest 休息，pending 待排"
    )
    segments: List[ShiftScheduleSegmentParams] = Field(
        default_factory=list, description="工作时段列表"
    )
    reason: Optional[str] = Field(default=None, max_length=100, description="休息原因")


class ShiftScheduleInfo(BaseModel):
    """按日排班时段信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    user_id: Optional[str] = Field(default=None, description="钉钉userid")
    user_name: Optional[str] = Field(default=None, description="姓名")
    schedule_date: Optional[date] = Field(default=None, description="排班日期")
    start_time: Optional[time] = Field(default=None, description="开始时间")
    end_time: Optional[time] = Field(default=None, description="结束时间")
    room_name: Optional[str] = Field(default=None, description="直播间或岗位")
    remark: Optional[str] = Field(default=None, description="备注")


# ==================== 客户排班 ====================

CustomerShiftType = Literal["早", "中", "午", "晚", "休", "请假", "调休", "/"]


class CustomerScheduleDayParams(BaseModel):
    """客户每日排班保存参数。"""

    model_config = ConfigDict()

    user_id: Optional[str] = Field(default=None, max_length=255, description="钉钉userid")
    user_name: Optional[str] = Field(default=None, max_length=255, description="姓名")
    schedule_date: date = Field(..., description="排班日期")
    shift_type: CustomerShiftType = Field(..., description="客户排班班次")
    remark: Optional[str] = Field(default=None, max_length=200, description="备注")
    source_file: Optional[str] = Field(default=None, max_length=255, description="来源文件")


# ==================== 休息日期 ====================


class RestDayParams(BaseModel):
    """休息日期新增参数"""

    model_config = ConfigDict()

    user_name: Optional[str] = Field(default=None, max_length=255, description="员工姓名")
    rest_date: Optional[date] = Field(default=None, description="休息日期")
    reason: Optional[str] = Field(default=None, max_length=100, description="原因")


class RestDayInfo(BaseModel):
    """休息日期信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    user_name: Optional[str] = Field(default=None, description="员工姓名")
    rest_date: Optional[date] = Field(default=None, description="休息日期")
    reason: Optional[str] = Field(default=None, description="原因")


# ==================== 假别记录 ====================

LeaveRecordType = Literal["请假", "调休"]


class LeaveRecordParams(BaseModel):
    """假别记录新增/修改参数"""

    model_config = ConfigDict()

    user_id: Optional[str] = Field(default=None, max_length=255, description="钉钉userid")
    user_name: Optional[str] = Field(default=None, max_length=255, description="姓名")
    leave_date: Optional[date] = Field(default=None, description="发生日期")
    leave_type: Optional[LeaveRecordType] = Field(
        default=None, max_length=20, description="类型：请假或调休"
    )
    hours: Optional[float] = Field(default=None, description="小时数")
    remark: Optional[str] = Field(default=None, max_length=200, description="备注")


class LeaveRecordInfo(BaseModel):
    """假别记录信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    user_id: Optional[str] = Field(default=None, description="钉钉userid")
    user_name: Optional[str] = Field(default=None, description="姓名")
    leave_date: Optional[date] = Field(default=None, description="发生日期")
    leave_type: Optional[str] = Field(default=None, description="类型")
    hours: Optional[float] = Field(default=None, description="小时数")
    remark: Optional[str] = Field(default=None, description="备注")
