/**
 * 人力行政部工作台 API
 */

import request from '@/utils/http'

// ==================== 类型定义 ====================

export interface EmploymentInfo {
  id: number
  create_time?: string | null
  user_name?: string | null
  department?: string | null
  user_id?: string | null
  title?: string | null
}

export interface ClockRecordInfo {
  id: number
  create_time?: string | null
  user_name?: string | null
  user_check_time?: string | null
  check_type?: string | null
}

export interface PageResult<T> {
  total: number
  page: number
  pageSize: number
  result: T[]
}

export interface EmploymentSearchParams {
  page?: number
  pageSize?: number
  user_name?: string
  department?: string
  user_id?: string
  title?: string
}

export interface ClockRecordSearchParams {
  page?: number
  pageSize?: number
  user_name?: string
  check_type?: string
}

export type EmploymentForm = Partial<EmploymentInfo>
export type ClockRecordForm = Partial<ClockRecordInfo>

// ==================== 班次规则 / 休息日期 / 假别记录 类型 ====================

export interface ShiftRuleInfo {
  id: number
  title?: string | null
  user_id?: string | null
  user_name?: string | null
  work_start?: string | null
  work_end?: string | null
  break_start?: string | null
  break_end?: string | null
  min_work_minutes?: number | null
}
export interface ShiftRuleSearchParams {
  user_name?: string
}
export type ShiftRuleForm = Partial<ShiftRuleInfo>

export interface RestDayInfo {
  id: number
  user_name?: string | null
  rest_date?: string | null
  reason?: string | null
}
export type RestDayForm = Partial<RestDayInfo>

export interface LeaveRecordInfo {
  id: number
  user_id?: string | null
  user_name?: string | null
  leave_date?: string | null
  leave_type?: string | null
  hours?: number | null
  remark?: string | null
}
export type LeaveRecordForm = Partial<LeaveRecordInfo>

export interface AttendanceRangeDetail {
  check_date: string
  work_start?: string | null
  work_end?: string | null
  break_start?: string | null
  break_end?: string | null
  min_work_minutes?: number | null
  check_count: number
  first_check_time?: string | null
  last_check_time?: string | null
  work_minutes: number
  late_minutes: number
  miss_count: number
  schedule_segments?: ShiftScheduleSegment[]
}

export interface AttendanceRangeItem {
  employment_id?: number | null
  user_name: string
  department?: string | null
  user_id?: string | null
  title?: string | null
  work_minutes: number
  late_minutes: number
  miss_count: number
  details: AttendanceRangeDetail[]
}

export interface AttendanceRangeResult {
  start_date: string
  end_date: string
  result: AttendanceRangeItem[]
}

export interface ShiftScheduleSegment {
  id?: number
  user_id?: string
  user_name?: string
  department?: string | null
  title?: string | null
  schedule_date?: string
  start_time: string
  end_time: string
  room_name?: string | null
  remark?: string | null
}

export interface ShiftScheduleRestDay {
  id: number
  user_name: string
  rest_date: string
  reason?: string | null
}

export interface ShiftSchedulePerson {
  user_id: string
  user_name: string
  department?: string | null
  title?: string | null
}

export interface ShiftScheduleDayListResult {
  start_date: string
  end_date: string
  schedules: ShiftScheduleSegment[]
  rests: ShiftScheduleRestDay[]
  people: ShiftSchedulePerson[]
}

export type ShiftScheduleDayMode = 'shift' | 'rest' | 'pending'

export interface ShiftScheduleDayPayload {
  user_id: string
  user_name?: string
  schedule_date: string
  mode: ShiftScheduleDayMode
  segments?: Array<{
    start_time: string
    end_time: string
    room_name?: string | null
    remark?: string | null
  }>
  reason?: string | null
}

export type CustomerShiftType = '早' | '中' | '午' | '晚' | '休' | '请假' | '调休' | '/'

export interface CustomerScheduleItem {
  id: number
  user_id: string
  user_name: string
  department?: string | null
  title?: string | null
  schedule_date: string
  shift_type: CustomerShiftType
  shift_code: string
  start_time?: string | null
  end_time?: string | null
  break_start?: string | null
  break_end?: string | null
  break_minutes: number
  remark?: string | null
  source_file?: string | null
}

export interface CustomerScheduleDayListResult {
  start_date: string
  end_date: string
  schedules: CustomerScheduleItem[]
  people: ShiftSchedulePerson[]
}

export interface CustomerScheduleDayPayload {
  user_id?: string
  user_name?: string
  schedule_date: string
  shift_type: CustomerShiftType
  remark?: string | null
  source_file?: string | null
}

// ==================== 人员 ====================

export const fetchEmploymentList = (params: EmploymentSearchParams) =>
  request.get<PageResult<EmploymentInfo>>({
    url: '/api/workspace-hr-dp/employment/list',
    params
  })

export const fetchAddEmployment = (data: EmploymentForm) =>
  request.post<null>({
    url: '/api/workspace-hr-dp/employment/add',
    data
  })

export const fetchBatchEmployment = (data: EmploymentForm[]) =>
  request.post<{ created: number; updated: number }>({
    url: '/api/workspace-hr-dp/employment/batch',
    data
  })

export const fetchUpdateEmployment = (id: number, data: EmploymentForm) =>
  request.put<null>({
    url: `/api/workspace-hr-dp/employment/update/${id}`,
    data
  })

export const fetchDeleteEmployment = (id: number) =>
  request.delete<null>({
    url: `/api/workspace-hr-dp/employment/delete/${id}`
  })

export const fetchDeleteEmploymentList = (ids: number[]) =>
  request.post<null>({
    url: '/api/workspace-hr-dp/employment/deleteList',
    data: { ids }
  })

// ==================== 打卡记录 ====================

export const fetchClockRecordList = (params: ClockRecordSearchParams) =>
  request.get<PageResult<ClockRecordInfo>>({
    url: '/api/workspace-hr-dp/clock-record/list',
    params
  })

export const fetchAddClockRecord = (data: ClockRecordForm) =>
  request.post<null>({
    url: '/api/workspace-hr-dp/clock-record/add',
    data
  })

export const fetchBatchClockRecord = (data: ClockRecordForm[]) =>
  request.post<{ created: number; updated: number }>({
    url: '/api/workspace-hr-dp/clock-record/batch',
    data
  })

export const fetchUpdateClockRecord = (id: number, data: ClockRecordForm) =>
  request.put<null>({
    url: `/api/workspace-hr-dp/clock-record/update/${id}`,
    data
  })

export const fetchDeleteClockRecord = (id: number) =>
  request.delete<null>({
    url: `/api/workspace-hr-dp/clock-record/delete/${id}`
  })

export const fetchDeleteClockRecordList = (ids: number[]) =>
  request.post<null>({
    url: '/api/workspace-hr-dp/clock-record/deleteList',
    data: { ids }
  })

// ==================== 班次规则 ====================

export const fetchShiftRuleList = (params: ShiftRuleSearchParams = {}) =>
  request.get<{ result: ShiftRuleInfo[] }>({
    url: '/api/workspace-hr-dp/shift-rule/list',
    params
  })

export const fetchBatchShiftRule = (data: ShiftRuleForm[]) =>
  request.post<{ created: number; updated: number }>({
    url: '/api/workspace-hr-dp/shift-rule/batch',
    data
  })

export const fetchUpdateShiftRule = (id: number, data: ShiftRuleForm) =>
  request.put<null>({ url: `/api/workspace-hr-dp/shift-rule/update/${id}`, data })

export const fetchDeleteShiftRule = (id: number) =>
  request.post<null>({ url: `/api/workspace-hr-dp/shift-rule/delete/${id}` })

// ==================== 按日排班 ====================

export const fetchShiftScheduleList = (params: {
  page?: number
  pageSize?: number
  start_date?: string
  end_date?: string
  user_id?: string
  user_name?: string
}) =>
  request.get<PageResult<ShiftScheduleSegment>>({
    url: '/api/workspace-hr-dp/shift-schedule/list',
    params
  })

export const fetchShiftScheduleDayList = (params: {
  start_date: string
  end_date: string
  scope_users?: string
  user_name?: string
}) =>
  request.get<ShiftScheduleDayListResult>({
    url: '/api/workspace-hr-dp/shift-schedule/day-list',
    params
  })

export const fetchSaveShiftScheduleDay = (data: ShiftScheduleDayPayload) =>
  request.post<{
    mode: ShiftScheduleDayMode
    user_id?: string
    user_name?: string
    schedule_date?: string
    segment_count: number
  }>({
    url: '/api/workspace-hr-dp/shift-schedule/day',
    data
  })

export const fetchBatchShiftScheduleDays = (data: ShiftScheduleDayPayload[]) =>
  request.post<{ count: number }>({
    url: '/api/workspace-hr-dp/shift-schedule/batch',
    data
  })

// ==================== 客户排班 ====================

export const fetchCustomerScheduleDayList = (params: {
  start_date: string
  end_date: string
  scope_users?: string
  user_name?: string
}) =>
  request.get<CustomerScheduleDayListResult>({
    url: '/api/workspace-hr-dp/customer-schedule/day-list',
    params
  })

export const fetchSaveCustomerScheduleDay = (data: CustomerScheduleDayPayload) =>
  request.post<CustomerScheduleItem>({
    url: '/api/workspace-hr-dp/customer-schedule/day',
    data
  })

export const fetchBatchCustomerSchedule = (data: CustomerScheduleDayPayload[]) =>
  request.post<{ count: number; result: CustomerScheduleItem[] }>({
    url: '/api/workspace-hr-dp/customer-schedule/batch',
    data
  })

export const fetchDeleteCustomerSchedule = (id: number) =>
  request.post<null>({ url: `/api/workspace-hr-dp/customer-schedule/delete/${id}` })

// ==================== 休息日期 ====================

export const fetchRestDayList = (params: { page?: number; pageSize?: number }) =>
  request.get<PageResult<RestDayInfo>>({
    url: '/api/workspace-hr-dp/rest-day/list',
    params
  })

export const fetchBatchRestDay = (data: RestDayForm[]) =>
  request.post<{ created: number; updated: number }>({
    url: '/api/workspace-hr-dp/rest-day/batch',
    data
  })

export const fetchDeleteRestDay = (id: number) =>
  request.post<null>({ url: `/api/workspace-hr-dp/rest-day/delete/${id}` })

// ==================== 假别记录 ====================

export const fetchLeaveRecordList = (params: { page?: number; pageSize?: number; user_name?: string }) =>
  request.get<PageResult<LeaveRecordInfo>>({
    url: '/api/workspace-hr-dp/leave-record/list',
    params
  })

export const fetchAddLeaveRecord = (data: LeaveRecordForm) =>
  request.post<null>({ url: '/api/workspace-hr-dp/leave-record/add', data })

export const fetchUpdateLeaveRecord = (id: number, data: LeaveRecordForm) =>
  request.put<null>({ url: `/api/workspace-hr-dp/leave-record/update/${id}`, data })

export const fetchDeleteLeaveRecord = (id: number) =>
  request.post<null>({ url: `/api/workspace-hr-dp/leave-record/delete/${id}` })

// ==================== 考勤与公共查询 ====================

export const fetchEmploymentTree = () =>
  request.get<{ tree: any[] }>({
    url: '/api/workspace-hr-dp/employment/tree'
  })

export const fetchBatchLeaveRecord = (data: LeaveRecordForm[]) =>
  request.post<{ created: number; updated: number }>({
    url: '/api/workspace-hr-dp/leave-record/batch',
    data
  })

export const fetchAttendanceRange = (params: { start_date: string; end_date: string }) =>
  request.get<AttendanceRangeResult>({
    url: '/api/workspace-hr-dp/attendance-range',
    params
  })

