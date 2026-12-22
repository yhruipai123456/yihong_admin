# _*_ coding : UTF-8 _*_
# @File : router.py
# @Comment : 人力行政部工作台接口（人员 + 打卡记录 CRUD）
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import JSONResponse

from annotation.auth import Auth, AuthController
from annotation.log import Log, OperationType
from core.common import BaseResponse, DeleteListParams
from modules.workspace_hr_dp.schema import (
    ClockRecordParams,
    CustomerScheduleDayParams,
    EmploymentParams,
    LeaveRecordParams,
    RestDayParams,
    ShiftScheduleDayParams,
    ShiftRuleParams,
)
from modules.workspace_hr_dp.service import (
    ALLOWED_DEPARTMENTS,
    EXCLUDED_TITLES,
    HrDpAttendanceService,
    HrDpClockRecordService,
    HrDpCustomerScheduleService,
    HrDpEmploymentService,
    HrDpLeaveRecordService,
    HrDpRestDayService,
    HrDpShiftScheduleService,
    HrDpShiftRuleService,
)
from utils.response import ResponseUtil

workspaceHrDpAPI = APIRouter(
    prefix="/workspace-hr-dp",
    dependencies=[Depends(AuthController.get_current_user)],
)


def _dump(params) -> dict:
    return params.model_dump(exclude_unset=True)


# ==================== 人员 ====================


@workspaceHrDpAPI.get(
    "/employment/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取人员列表",
)
@Log(title="获取人员列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_employment_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    user_name: Optional[str] = Query(default=None, description="姓名"),
    department: Optional[str] = Query(default=None, description="部门"),
    user_id: Optional[str] = Query(default=None, description="用户ID"),
    title: Optional[str] = Query(default=None, description="职位"),
    scope_users: Optional[str] = Query(default=None, description="级联选中的 user_id，逗号分隔"),
):
    filter_args = {
        f"{k}__contains": v
        for k, v in {
            "user_name": user_name,
            "department": department,
            "user_id": user_id,
            "title": title,
        }.items()
        if v
    }
    # 级联多选：勾选部门/职位时前端已展开为具体 user_id 列表
    if scope_users:
        ids = [x for x in scope_users.split(",") if x]
        if ids:
            filter_args["user_id__in"] = ids
    # 考勤模块统一部门范围（排除生产中心/市场推广中心）
    if ALLOWED_DEPARTMENTS:
        filter_args["department__in"] = list(ALLOWED_DEPARTMENTS)
    # 配置了职位排除名单时生效
    if EXCLUDED_TITLES:
        filter_args["title__not_in"] = list(EXCLUDED_TITLES)
    result, total = await HrDpEmploymentService.get_list(page, pageSize, filter_args)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceHrDpAPI.get(
    "/employment/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取人员详情",
)
@Log(title="获取人员详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:info"])
async def get_employment_info(request: Request, id: int = Path(description="人员ID")):
    data = await HrDpEmploymentService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="人员不存在")
    return ResponseUtil.success(data=data)


@workspaceHrDpAPI.post(
    "/employment/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增人员",
)
@Log(title="新增人员", operation_type=OperationType.INSERT)
@Auth(permission_list=["hr-dp:btn:add"])
async def add_employment(request: Request, params: EmploymentParams):
    await HrDpEmploymentService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceHrDpAPI.post(
    "/employment/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新人员",
)
@Log(title="批量新增/更新人员", operation_type=OperationType.INSERT)
@Auth(permission_list=["hr-dp:btn:add"])
async def batch_employment(request: Request, params: List[EmploymentParams]):
    result = await HrDpEmploymentService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceHrDpAPI.put(
    "/employment/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改人员",
)
@workspaceHrDpAPI.post(
    "/employment/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改人员",
)
@Log(title="修改人员", operation_type=OperationType.UPDATE)
@Auth(permission_list=["hr-dp:btn:update"])
async def update_employment(
    request: Request, params: EmploymentParams, id: int = Path(description="人员ID")
):
    try:
        obj = await HrDpEmploymentService.update(id, _dump(params))
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    if not obj:
        return ResponseUtil.error(msg="人员不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceHrDpAPI.delete(
    "/employment/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除人员",
)
@workspaceHrDpAPI.post(
    "/employment/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除人员",
)
@Log(title="删除人员", operation_type=OperationType.DELETE)
@Auth(permission_list=["hr-dp:btn:delete"])
async def delete_employment(request: Request, id: int = Path(description="人员ID")):
    success = await HrDpEmploymentService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="人员不存在")


@workspaceHrDpAPI.delete(
    "/employment/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除人员",
)
@workspaceHrDpAPI.post(
    "/employment/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除人员",
)
@Log(title="批量删除人员", operation_type=OperationType.DELETE)
@Auth(permission_list=["hr-dp:btn:delete"])
async def delete_employment_list(request: Request, params: DeleteListParams):
    await HrDpEmploymentService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


@workspaceHrDpAPI.get(
    "/employment/tree",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取部门-职位-人员级联树",
)
@Log(title="获取人员级联树", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_employment_tree(request: Request):
    tree = await HrDpEmploymentService.build_scope_tree()
    return ResponseUtil.success(data={"tree": tree})


# ==================== 打卡记录 ====================


@workspaceHrDpAPI.get(
    "/clock-record/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取打卡记录列表",
)
@Log(title="获取打卡记录列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_clock_record_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    user_name: Optional[str] = Query(default=None, description="姓名"),
    check_type: Optional[str] = Query(default=None, description="打卡类型"),
):
    filter_args = {
        f"{k}__contains": v
        for k, v in {
            "user_name": user_name,
            "check_type": check_type,
        }.items()
        if v
    }
    result, total = await HrDpClockRecordService.get_list(page, pageSize, filter_args)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceHrDpAPI.get(
    "/clock-record/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取打卡记录详情",
)
@Log(title="获取打卡记录详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:info"])
async def get_clock_record_info(request: Request, id: int = Path(description="记录ID")):
    data = await HrDpClockRecordService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(data=data)


@workspaceHrDpAPI.post(
    "/clock-record/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增打卡记录",
)
@Log(title="新增打卡记录", operation_type=OperationType.INSERT)
@Auth(permission_list=["hr-dp:btn:add"])
async def add_clock_record(request: Request, params: ClockRecordParams):
    await HrDpClockRecordService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceHrDpAPI.post(
    "/clock-record/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增打卡记录",
)
@Log(title="批量新增打卡记录", operation_type=OperationType.INSERT)
@Auth(permission_list=["hr-dp:btn:add"])
async def batch_clock_record(request: Request, params: List[ClockRecordParams]):
    result = await HrDpClockRecordService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceHrDpAPI.put(
    "/clock-record/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改打卡记录",
)
@workspaceHrDpAPI.post(
    "/clock-record/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改打卡记录",
)
@Log(title="修改打卡记录", operation_type=OperationType.UPDATE)
@Auth(permission_list=["hr-dp:btn:update"])
async def update_clock_record(
    request: Request, params: ClockRecordParams, id: int = Path(description="记录ID")
):
    obj = await HrDpClockRecordService.update(id, _dump(params))
    if not obj:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceHrDpAPI.delete(
    "/clock-record/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除打卡记录",
)
@workspaceHrDpAPI.post(
    "/clock-record/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除打卡记录",
)
@Log(title="删除打卡记录", operation_type=OperationType.DELETE)
@Auth(permission_list=["hr-dp:btn:delete"])
async def delete_clock_record(request: Request, id: int = Path(description="记录ID")):
    success = await HrDpClockRecordService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="记录不存在")


@workspaceHrDpAPI.delete(
    "/clock-record/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除打卡记录",
)
@workspaceHrDpAPI.post(
    "/clock-record/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除打卡记录",
)
@Log(title="批量删除打卡记录", operation_type=OperationType.DELETE)
@Auth(permission_list=["hr-dp:btn:delete"])
async def delete_clock_record_list(request: Request, params: DeleteListParams):
    await HrDpClockRecordService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


# ==================== 班次规则 ====================


@workspaceHrDpAPI.get(
    "/shift-rule/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取班次规则列表",
)
@Log(title="获取班次规则列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_shift_rule_list(
    request: Request,
    user_name: Optional[str] = Query(default=None, description="姓名"),
):
    filters = {}
    if user_name and user_name.strip():
        filters["user_name__contains"] = user_name.strip()
    rules = await HrDpShiftRuleService.list_formatted(filters)
    return ResponseUtil.success(data={"result": rules})


@workspaceHrDpAPI.post(
    "/shift-rule/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新班次规则",
)
@Log(title="批量新增/更新班次规则", operation_type=OperationType.INSERT)
@Auth(permission_list=["hr-dp:btn:add"])
async def batch_shift_rule(request: Request, params: List[ShiftRuleParams]):
    result = await HrDpShiftRuleService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceHrDpAPI.post(
    "/shift-rule/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改班次规则",
)
@workspaceHrDpAPI.put(
    "/shift-rule/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改班次规则",
)
@Log(title="修改班次规则", operation_type=OperationType.UPDATE)
@Auth(permission_list=["hr-dp:btn:update"])
async def update_shift_rule(request: Request, params: ShiftRuleParams, id: int = Path(description="规则ID")):
    obj = await HrDpShiftRuleService.update(id, _dump(params))
    return ResponseUtil.success(msg="修改成功") if obj else ResponseUtil.error(msg="规则不存在")


@workspaceHrDpAPI.post(
    "/shift-rule/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除班次规则",
)
@workspaceHrDpAPI.delete(
    "/shift-rule/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除班次规则",
)
@Log(title="删除班次规则", operation_type=OperationType.DELETE)
@Auth(permission_list=["hr-dp:btn:delete"])
async def delete_shift_rule(request: Request, id: int = Path(description="规则ID")):
    success = await HrDpShiftRuleService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="规则不存在")


# ==================== 按日排班 ====================


@workspaceHrDpAPI.get(
    "/shift-schedule/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="分页获取按日排班时段",
)
@Log(title="获取按日排班列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_shift_schedule_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=50, description="每页数量"),
    start_date: Optional[date] = Query(default=None, description="开始日期"),
    end_date: Optional[date] = Query(default=None, description="结束日期"),
    user_id: Optional[str] = Query(default=None, description="钉钉userid"),
    user_name: Optional[str] = Query(default=None, description="姓名"),
):
    filters: dict = {}
    if start_date:
        filters["schedule_date__gte"] = start_date
    if end_date:
        filters["schedule_date__lte"] = end_date
    if user_id:
        filters["user_id"] = user_id
    if user_name:
        filters["user_name__contains"] = user_name
    result, total = await HrDpShiftScheduleService.get_list(page, pageSize, filters)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceHrDpAPI.get(
    "/shift-schedule/day-list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取日期区间内的按日排班与休息状态",
)
@Log(title="获取按日排班月历数据", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_shift_schedule_day_list(
    request: Request,
    start_date: date = Query(..., description="开始日期（含）"),
    end_date: date = Query(..., description="结束日期（含）"),
    scope_users: Optional[str] = Query(default=None, description="人员 user_id 列表，逗号分隔"),
    user_name: Optional[str] = Query(default=None, description="姓名"),
):
    try:
        scope_user_list = (
            [item for item in scope_users.split(",") if item]
            if scope_users
            else None
        )
        result = await HrDpShiftScheduleService.get_day_list(
            start_date, end_date, scope_user_list, user_name
        )
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=result)


@workspaceHrDpAPI.post(
    "/shift-schedule/day",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="保存单个人员某一天的排班/休息/待排状态",
)
@Log(title="保存按日排班", operation_type=OperationType.UPDATE)
@Auth(
    permission_list=[
        "hr-dp:btn:add",
        "hr-dp:btn:update",
        "hr-dp:btn:delete",
    ]
)
async def save_shift_schedule_day(
    request: Request, params: ShiftScheduleDayParams
):
    try:
        result = await HrDpShiftScheduleService.save_day(params)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=result, msg="排班已保存")


@workspaceHrDpAPI.post(
    "/shift-schedule/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量导入主播排班",
)
@Log(title="批量导入主播排班", operation_type=OperationType.IMPORT)
@Auth(permission_list=["hr-dp:btn:add", "hr-dp:btn:update", "hr-dp:btn:delete"])
async def batch_shift_schedule(
    request: Request, params: List[ShiftScheduleDayParams]
):
    try:
        result = await HrDpShiftScheduleService.batch_save_days(params)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=result, msg="主播排班导入完成")


# ==================== 客户排班 ====================


@workspaceHrDpAPI.get(
    "/customer-schedule/day-list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取客户排班月历数据",
)
@Log(title="获取客户排班月历数据", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_customer_schedule_day_list(
    request: Request,
    start_date: date = Query(..., description="开始日期（含）"),
    end_date: date = Query(..., description="结束日期（含）"),
    scope_users: Optional[str] = Query(default=None, description="人员 user_id 列表，逗号分隔"),
    user_name: Optional[str] = Query(default=None, description="姓名"),
):
    try:
        scope_user_list = (
            [item for item in scope_users.split(",") if item]
            if scope_users
            else None
        )
        result = await HrDpCustomerScheduleService.get_day_list(
            start_date, end_date, scope_user_list, user_name
        )
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=result)


@workspaceHrDpAPI.post(
    "/customer-schedule/day",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="保存单个人员某天的客户排班",
)
@Log(title="保存客户排班", operation_type=OperationType.UPDATE)
@Auth(
    permission_list=[
        "hr-dp:btn:add",
        "hr-dp:btn:update",
        "hr-dp:btn:delete",
    ]
)
async def save_customer_schedule_day(
    request: Request, params: CustomerScheduleDayParams
):
    try:
        result = await HrDpCustomerScheduleService.save_day(params)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=result, msg="客户排班已保存")


@workspaceHrDpAPI.post(
    "/customer-schedule/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量导入客户排班",
)
@Log(title="批量导入客户排班", operation_type=OperationType.IMPORT)
@Auth(permission_list=["hr-dp:btn:add", "hr-dp:btn:update"])
async def batch_customer_schedule(
    request: Request, params: List[CustomerScheduleDayParams]
):
    try:
        result = await HrDpCustomerScheduleService.batch_save(params)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=result, msg="客户排班导入完成")


@workspaceHrDpAPI.post(
    "/customer-schedule/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除客户排班",
)
@workspaceHrDpAPI.delete(
    "/customer-schedule/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除客户排班",
)
@Log(title="删除客户排班", operation_type=OperationType.DELETE)
@Auth(permission_list=["hr-dp:btn:delete"])
async def delete_customer_schedule(request: Request, id: int = Path(description="排班ID")):
    success = await HrDpCustomerScheduleService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="排班不存在")


# ==================== 休息日期 ====================


@workspaceHrDpAPI.get(
    "/rest-day/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取休息日期列表",
)
@Log(title="获取休息日期列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_rest_day_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=100, description="每页数量"),
    user_name: Optional[str] = Query(default=None, description="员工姓名"),
    rest_date: Optional[date] = Query(default=None, description="休息日期"),
):
    filters = {}
    if user_name:
        filters["user_name__contains"] = user_name
    if rest_date:
        filters["rest_date"] = rest_date
    result, total = await HrDpRestDayService.get_list(page, pageSize, filters)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceHrDpAPI.post(
    "/rest-day/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增休息日期",
)
@Log(title="批量新增休息日期", operation_type=OperationType.INSERT)
@Auth(permission_list=["hr-dp:btn:add"])
async def batch_rest_day(request: Request, params: List[RestDayParams]):
    result = await HrDpRestDayService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceHrDpAPI.post(
    "/rest-day/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除休息日期",
)
@workspaceHrDpAPI.delete(
    "/rest-day/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除休息日期",
)
@Log(title="删除休息日期", operation_type=OperationType.DELETE)
@Auth(permission_list=["hr-dp:btn:delete"])
async def delete_rest_day(request: Request, id: int = Path(description="记录ID")):
    success = await HrDpRestDayService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="记录不存在")


# ==================== 假别记录 ====================


@workspaceHrDpAPI.get(
    "/leave-record/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取假别记录列表",
)
@Log(title="获取假别记录列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_leave_record_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=20, description="每页数量"),
    user_name: Optional[str] = Query(default=None, description="姓名"),
):
    filters = {}
    if user_name:
        filters["user_name__contains"] = user_name
    result, total = await HrDpLeaveRecordService.get_list(page, pageSize, filters)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceHrDpAPI.post(
    "/leave-record/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增假别记录",
)
@Log(title="新增假别记录", operation_type=OperationType.INSERT)
@Auth(permission_list=["hr-dp:btn:add"])
async def add_leave_record(request: Request, params: LeaveRecordParams):
    await HrDpLeaveRecordService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceHrDpAPI.post(
    "/leave-record/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增假别记录",
)
@Log(title="批量新增假别记录", operation_type=OperationType.INSERT)
@Auth(permission_list=["hr-dp:btn:add"])
async def batch_leave_record(request: Request, params: List[LeaveRecordParams]):
    result = await HrDpLeaveRecordService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg=f"批量处理完成，新增{result.get('created', 0)}条")


@workspaceHrDpAPI.post(
    "/leave-record/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改假别记录",
)
@workspaceHrDpAPI.put(
    "/leave-record/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改假别记录",
)
@Log(title="修改假别记录", operation_type=OperationType.UPDATE)
@Auth(permission_list=["hr-dp:btn:update"])
async def update_leave_record(request: Request, params: LeaveRecordParams, id: int = Path(description="记录ID")):
    obj = await HrDpLeaveRecordService.update(id, _dump(params))
    return ResponseUtil.success(msg="修改成功") if obj else ResponseUtil.error(msg="记录不存在")


@workspaceHrDpAPI.post(
    "/leave-record/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除假别记录",
)
@workspaceHrDpAPI.delete(
    "/leave-record/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除假别记录",
)
@Log(title="删除假别记录", operation_type=OperationType.DELETE)
@Auth(permission_list=["hr-dp:btn:delete"])
async def delete_leave_record(request: Request, id: int = Path(description="记录ID")):
    success = await HrDpLeaveRecordService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="记录不存在")


# ==================== 区间考勤汇总（实时计算，不落库） ====================


@workspaceHrDpAPI.get(
    "/attendance-range",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="日期区间考勤汇总",
)
@Log(title="日期区间考勤汇总", operation_type=OperationType.SELECT)
@Auth(permission_list=["hr-dp:btn:list"])
async def get_attendance_range(
    request: Request,
    start_date: date = Query(..., description="开始日期（含），如 2026-12-01"),
    end_date: date = Query(..., description="结束日期（含），如 2026-12-18"),
):
    try:
        result = await HrDpAttendanceService.range_summary(start_date, end_date)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=result)
