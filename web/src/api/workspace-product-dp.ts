/**
 * 商品部工作台 API
 */

import request from '@/utils/http'

// ==================== 类型定义 ====================

export interface ShangpinInfo {
  id: number
  shangpin_bianma?: string | null
  kuanshi_bianma?: string | null
  yanse?: string | null
  xiaoshou_shuxing?: string | null
  duiying_kuanhao?: string | null
  duiying_banhao?: string | null
  pinlei_fengge?: string | null
  daxiao_hao?: string | null
  biaoji?: string | null
}

export interface DianpuInfo {
  id: number
  dianpu_mingcheng?: string | null
  qudao?: string | null
  bc_duan?: string | null
  xianshang_xianxia_leixing?: string | null
}

export interface MubiaoInfo {
  id: number
  shangpin_bianma?: string | null
  yuefen?: number | null
  qudao?: string | null
  mubiao?: number | null
  is_zhutui?: number | null
}

export interface OverviewData {
  shangpinTotal: number
  dianpuTotal: number
  mubiaoTotal: number
  zhutuiTotal: number
  qudaoDistribution: Array<{ name: string; value: number }>
  mubiaoByYuefen: Array<{ name: string; value: number }>
  mubiaoByQudao: Array<{ name: string; value: number }>
}

/** 销量-销售属性报表单行 */
export interface BaobiaoXlXssxItem {
  xiaoshou_shuxing: string
  shifa_danshu: number
  shifa_shuliang: number
  dangqi_shitui_shuliang: number
  shifa_jian_shitui: number
  tuihuo_lv: number
  shifa_jian_shitui_zhanbi: number
}

/** 销量-销售属性报表响应：明细行 + 总计行 */
export interface BaobiaoXlXssxResult {
  items: BaobiaoXlXssxItem[]
  total: BaobiaoXlXssxItem | null
}

export interface BaobiaoXlXssxParams {
  start_date: string
  end_date: string
}

/** 渠道维度-热销目标报表单行 */
export interface BaobiaoXlQudaoMubiaoItem {
  qudao: string
  resao_mubiao: number
  resao_shiji: number
  resao_wanchenglv: number
  zhutui_mubiao: number
  zhutui_shixiao: number
  zhutui_wanchenglv: number
  qingcang_xiaoliang: number
  xinkuan_xiaoliang: number
}

/** 渠道维度-热销目标报表响应：无总计行 */
export interface BaobiaoXlQudaoMubiaoResult {
  items: BaobiaoXlQudaoMubiaoItem[]
}

export interface BaobiaoXlQudaoMubiaoParams {
  start_date: string
  end_date: string
}

/** 销量-出入库报表单行 */
export interface BaobiaoXlChurukuItem {
  xiaoshou_shuxing: string
  qichu_shuliang: number
  qimo_shuliang: number
  shifa_jian_shitui: number
  caigou_jincang: number
  diaobo_ru: number
  diaobo_chu: number
  kucun_zengjia: number
  zengzhang_lv: number
  qichu_zhanbi: number
  qimo_zhanbi: number
  shifa_shitui_zhanbi: number
}

/** 销量-出入库报表响应：明细行 + 总计行 */
export interface BaobiaoXlChurukuResult {
  items: BaobiaoXlChurukuItem[]
  total: BaobiaoXlChurukuItem | null
}

export interface BaobiaoXlChurukuParams {
  start_date: string
  end_date: string
}

/** 新款明细报表单行 */
export interface BaobiaoXkKxItem {
  duiying_kuanhao: string
  duiying_banhao: string
  shangpin_bianma: string
  shoudan_shuliang: number
  fandan_shuliang: number
  xiadan_heji: number
  kucun: number
  zaitou: number
  kucun_jia_zaitou: number
  jin7ri_xiaoshou: number
  jin15ri_xiaoshou: number
  zong_shixiao_shuliang: number
  wanchenglv_huihuo: number
  wanchenglv_dingdan: number
  xinmeiti_shixiao: number
  tianmao_shixiao: number
  pinduoduo_shixiao: number
  jingdong_shixiao: number
  b_duan_shixiao: number
  c_duan_shixiao: number
  zong_shifa_shuliang: number
  dangqi_shitui_shuliang: number
  tuihuo_lv: number
  jin30ri_kuxiaobi: number
  kucun_chengben: number
}

/** 新款明细报表响应：各 SKU 明细行，无总计行 */
export interface BaobiaoXkKxResult {
  items: BaobiaoXkKxItem[]
}

export interface BaobiaoXkKxParams {
  start_date: string
  end_date: string
}

/** SPU 维度报表单行 */
export interface BaobiaoBySPUItem {
  spu: string
  qudao: string
  mubiao: number
  xiaoshou_shuliang: number
  wanchenglv: number
}

/** SPU 维度报表响应：各 SPU + 渠道明细行，无总计行 */
export interface BaobiaoBySPUResult {
  items: BaobiaoBySPUItem[]
}

export interface BaobiaoBySPUParams {
  start_date: string
  end_date: string
  qudao?: string
}

export interface PageResult<T> {
  total: number
  page: number
  pageSize: number
  result: T[]
}

export interface ShangpinSearchParams {
  page?: number
  pageSize?: number
  shangpin_bianma?: string
  kuanshi_bianma?: string
  yanse?: string
  pinlei_fengge?: string
}

export interface DianpuSearchParams {
  page?: number
  pageSize?: number
  dianpu_mingcheng?: string
  qudao?: string
  bc_duan?: string
  xianshang_xianxia_leixing?: string
}

export interface MubiaoSearchParams {
  page?: number
  pageSize?: number
  shangpin_bianma?: string
  yuefen?: number
  qudao?: string
  is_zhutui?: number
}

export type ShangpinForm = Partial<ShangpinInfo>
export type DianpuForm = Partial<DianpuInfo>
export type MubiaoForm = Partial<MubiaoInfo>

// ==================== 工作台统计概览 ====================

export const fetchOverview = () =>
  request.get<OverviewData>({
    url: '/api/workspace-product-dp/overview'
  })

// ==================== 销量-销售属性报表 ====================

export const fetchBaobiaoXlXssx = (params: BaobiaoXlXssxParams) =>
  request.get<BaobiaoXlXssxResult>({
    url: '/api/workspace-product-dp/baobiao/xl-xssx',
    params
  })

export const fetchBaobiaoXlQudaoMubiao = (params: BaobiaoXlQudaoMubiaoParams) =>
  request.get<BaobiaoXlQudaoMubiaoResult>({
    url: '/api/workspace-product-dp/baobiao/xl-qudao-mubiao',
    params
  })

export const fetchBaobiaoXlChuruku = (params: BaobiaoXlChurukuParams) =>
  request.get<BaobiaoXlChurukuResult>({
    url: '/api/workspace-product-dp/baobiao/xl-churuku',
    params
  })

export const fetchBaobiaoXkKx = (params: BaobiaoXkKxParams) =>
  request.get<BaobiaoXkKxResult>({
    url: '/api/workspace-product-dp/baobiao/xk-kx',
    params
  })

export const fetchBaobiaoBySPU = (params: BaobiaoBySPUParams) =>
  request.get<BaobiaoBySPUResult>({
    url: '/api/workspace-product-dp/baobiao/by-spu',
    params
  })

// ==================== 商品信息 ====================

export const fetchShangpinList = (params: ShangpinSearchParams) =>
  request.get<PageResult<ShangpinInfo>>({
    url: '/api/workspace-product-dp/shangpin/list',
    params
  })

export const fetchAddShangpin = (data: ShangpinForm) =>
  request.post<null>({
    url: '/api/workspace-product-dp/shangpin/add',
    data
  })

export const fetchUpdateShangpin = (id: number, data: ShangpinForm) =>
  request.put<null>({
    url: `/api/workspace-product-dp/shangpin/update/${id}`,
    data
  })

export const fetchDeleteShangpin = (id: number) =>
  request.delete<null>({
    url: `/api/workspace-product-dp/shangpin/delete/${id}`
  })

export const fetchDeleteShangpinList = (ids: number[]) =>
  request.post<null>({
    url: '/api/workspace-product-dp/shangpin/deleteList',
    data: { ids }
  })

// ==================== 店铺信息 ====================

export const fetchDianpuList = (params: DianpuSearchParams) =>
  request.get<PageResult<DianpuInfo>>({
    url: '/api/workspace-product-dp/dianpu/list',
    params
  })

export const fetchAddDianpu = (data: DianpuForm) =>
  request.post<null>({
    url: '/api/workspace-product-dp/dianpu/add',
    data
  })

export const fetchUpdateDianpu = (id: number, data: DianpuForm) =>
  request.put<null>({
    url: `/api/workspace-product-dp/dianpu/update/${id}`,
    data
  })

export const fetchDeleteDianpu = (id: number) =>
  request.delete<null>({
    url: `/api/workspace-product-dp/dianpu/delete/${id}`
  })

export const fetchDeleteDianpuList = (ids: number[]) =>
  request.post<null>({
    url: '/api/workspace-product-dp/dianpu/deleteList',
    data: { ids }
  })

// ==================== 目标管理 ====================

export const fetchMubiaoList = (params: MubiaoSearchParams) =>
  request.get<PageResult<MubiaoInfo>>({
    url: '/api/workspace-product-dp/mubiao/list',
    params
  })

export const fetchAddMubiao = (data: MubiaoForm) =>
  request.post<null>({
    url: '/api/workspace-product-dp/mubiao/add',
    data
  })

export const fetchUpdateMubiao = (id: number, data: MubiaoForm) =>
  request.put<null>({
    url: `/api/workspace-product-dp/mubiao/update/${id}`,
    data
  })

export const fetchDeleteMubiao = (id: number) =>
  request.delete<null>({
    url: `/api/workspace-product-dp/mubiao/delete/${id}`
  })

export const fetchDeleteMubiaoList = (ids: number[]) =>
  request.post<null>({
    url: '/api/workspace-product-dp/mubiao/deleteList',
    data: { ids }
  })
