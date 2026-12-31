# _*_ coding : UTF-8 _*_
# @File : router.py
# @Comment : 商品部工作台接口（统计概览 + 六表 CRUD + 销售属性报表）
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import JSONResponse

from annotation.auth import Auth, AuthController
from annotation.log import Log, OperationType
from core.common import BaseResponse, DeleteListParams
from modules.workspace_product_dp.schema import (
    BaobiaoBySPUQuery,
    BaobiaoXkKxQuery,
    BaobiaoXlChurukuQuery,
    BaobiaoXlQudaoMubiaoQuery,
    BaobiaoXlXssxQuery,
    CgdParams,
    DianpuParams,
    JxcbbParams,
    MubiaoParams,
    ShangpinParams,
    SpkcfxParams,
    XsztfxParams,
)
from modules.workspace_product_dp.service import (
    BaobiaoBySPUService,
    BaobiaoXkKxService,
    BaobiaoXlChurukuService,
    BaobiaoXlQudaoMubiaoService,
    BaobiaoXlXssxService,
    CgdService,
    DianpuService,
    JxcbbService,
    MubiaoService,
    ProductDpWorkbenchService,
    ShangpinService,
    SpkcfxService,
    XsztfxService,
)
from utils.response import ResponseUtil

workspaceProductDpAPI = APIRouter(
    prefix="/workspace-product-dp",
    dependencies=[Depends(AuthController.get_current_user)],
)


def _dump(params) -> dict:
    return params.model_dump(exclude_unset=True)


# ==================== 工作台统计概览 ====================


@workspaceProductDpAPI.get(
    "/overview",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取商品部工作台统计概览",
)
@Log(title="获取商品部工作台统计概览", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_overview(request: Request):
    data = await ProductDpWorkbenchService.get_overview()
    return ResponseUtil.success(data=data)


# ==================== 商品信息 ====================


@workspaceProductDpAPI.get(
    "/shangpin/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取商品列表",
)
@Log(title="获取商品列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_shangpin_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    shangpin_bianma: Optional[str] = Query(default=None, description="商品编码"),
    kuanshi_bianma: Optional[str] = Query(default=None, description="款式编码"),
    yanse: Optional[str] = Query(default=None, description="颜色"),
    pinlei_fengge: Optional[str] = Query(default=None, description="品类风格"),
):
    filter_args = {
        f"{k}__contains": v
        for k, v in {
            "shangpin_bianma": shangpin_bianma,
            "kuanshi_bianma": kuanshi_bianma,
            "yanse": yanse,
            "pinlei_fengge": pinlei_fengge,
        }.items()
        if v
    }
    result, total = await ShangpinService.get_list(page, pageSize, filter_args)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceProductDpAPI.get(
    "/shangpin/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取商品详情",
)
@Log(title="获取商品详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:info"])
async def get_shangpin_info(request: Request, id: int = Path(description="商品ID")):
    data = await ShangpinService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="商品不存在")
    return ResponseUtil.success(data=data)


@workspaceProductDpAPI.post(
    "/shangpin/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增商品",
)
@Log(title="新增商品", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def add_shangpin(request: Request, params: ShangpinParams):
    await ShangpinService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceProductDpAPI.post(
    "/shangpin/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新商品",
)
@Log(title="批量新增/更新商品", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def batch_shangpin(request: Request, params: List[ShangpinParams]):
    result = await ShangpinService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceProductDpAPI.put(
    "/shangpin/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改商品",
)
@workspaceProductDpAPI.post(
    "/shangpin/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改商品",
)
@Log(title="修改商品", operation_type=OperationType.UPDATE)
@Auth(permission_list=["product-dp:btn:update"])
async def update_shangpin(
    request: Request, params: ShangpinParams, id: int = Path(description="商品ID")
):
    try:
        obj = await ShangpinService.update(id, _dump(params))
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    if not obj:
        return ResponseUtil.error(msg="商品不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceProductDpAPI.delete(
    "/shangpin/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除商品",
)
@workspaceProductDpAPI.post(
    "/shangpin/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除商品",
)
@Log(title="删除商品", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_shangpin(request: Request, id: int = Path(description="商品ID")):
    success = await ShangpinService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="商品不存在")


@workspaceProductDpAPI.delete(
    "/shangpin/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除商品",
)
@workspaceProductDpAPI.post(
    "/shangpin/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除商品",
)
@Log(title="批量删除商品", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_shangpin_list(request: Request, params: DeleteListParams):
    await ShangpinService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


# ==================== 店铺信息 ====================


@workspaceProductDpAPI.get(
    "/dianpu/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取店铺列表",
)
@Log(title="获取店铺列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_dianpu_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    dianpu_mingcheng: Optional[str] = Query(default=None, description="店铺名称"),
    qudao: Optional[str] = Query(default=None, description="渠道"),
    bc_duan: Optional[str] = Query(default=None, description="B/C端"),
    xianshang_xianxia_leixing: Optional[str] = Query(default=None, description="线上线下类型"),
):
    filter_args = {
        f"{k}__contains": v
        for k, v in {"dianpu_mingcheng": dianpu_mingcheng}.items()
        if v
    }
    if qudao:
        filter_args["qudao"] = qudao
    if bc_duan:
        filter_args["bc_duan"] = bc_duan
    if xianshang_xianxia_leixing:
        filter_args["xianshang_xianxia_leixing"] = xianshang_xianxia_leixing
    result, total = await DianpuService.get_list(page, pageSize, filter_args)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceProductDpAPI.get(
    "/dianpu/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取店铺详情",
)
@Log(title="获取店铺详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:info"])
async def get_dianpu_info(request: Request, id: int = Path(description="店铺ID")):
    data = await DianpuService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="店铺不存在")
    return ResponseUtil.success(data=data)


@workspaceProductDpAPI.post(
    "/dianpu/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增店铺",
)
@Log(title="新增店铺", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def add_dianpu(request: Request, params: DianpuParams):
    await DianpuService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceProductDpAPI.post(
    "/dianpu/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新店铺",
)
@Log(title="批量新增/更新店铺", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def batch_dianpu(request: Request, params: List[DianpuParams]):
    result = await DianpuService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceProductDpAPI.put(
    "/dianpu/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改店铺",
)
@workspaceProductDpAPI.post(
    "/dianpu/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改店铺",
)
@Log(title="修改店铺", operation_type=OperationType.UPDATE)
@Auth(permission_list=["product-dp:btn:update"])
async def update_dianpu(
    request: Request, params: DianpuParams, id: int = Path(description="店铺ID")
):
    obj = await DianpuService.update(id, _dump(params))
    if not obj:
        return ResponseUtil.error(msg="店铺不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceProductDpAPI.delete(
    "/dianpu/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除店铺",
)
@workspaceProductDpAPI.post(
    "/dianpu/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除店铺",
)
@Log(title="删除店铺", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_dianpu(request: Request, id: int = Path(description="店铺ID")):
    success = await DianpuService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="店铺不存在")


@workspaceProductDpAPI.delete(
    "/dianpu/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除店铺",
)
@workspaceProductDpAPI.post(
    "/dianpu/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除店铺",
)
@Log(title="批量删除店铺", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_dianpu_list(request: Request, params: DeleteListParams):
    await DianpuService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


# ==================== 目标管理 ====================


@workspaceProductDpAPI.get(
    "/mubiao/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取目标列表",
)
@Log(title="获取目标列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_mubiao_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    shangpin_bianma: Optional[str] = Query(default=None, description="商品编码"),
    yuefen: Optional[int] = Query(default=None, description="月份"),
    qudao: Optional[str] = Query(default=None, description="渠道"),
    is_zhutui: Optional[int] = Query(default=None, description="是否主推"),
):
    filter_args = {}
    if shangpin_bianma:
        filter_args["shangpin_bianma__contains"] = shangpin_bianma
    if yuefen is not None:
        filter_args["yuefen"] = yuefen
    if qudao:
        filter_args["qudao"] = qudao
    if is_zhutui is not None:
        filter_args["is_zhutui"] = is_zhutui
    result, total = await MubiaoService.get_list(page, pageSize, filter_args)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceProductDpAPI.get(
    "/mubiao/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取目标详情",
)
@Log(title="获取目标详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:info"])
async def get_mubiao_info(request: Request, id: int = Path(description="目标ID")):
    data = await MubiaoService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="目标不存在")
    return ResponseUtil.success(data=data)


@workspaceProductDpAPI.post(
    "/mubiao/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增目标",
)
@Log(title="新增目标", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def add_mubiao(request: Request, params: MubiaoParams):
    await MubiaoService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceProductDpAPI.post(
    "/mubiao/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新目标",
)
@Log(title="批量新增/更新目标", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def batch_mubiao(request: Request, params: List[MubiaoParams]):
    result = await MubiaoService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceProductDpAPI.put(
    "/mubiao/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改目标",
)
@workspaceProductDpAPI.post(
    "/mubiao/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改目标",
)
@Log(title="修改目标", operation_type=OperationType.UPDATE)
@Auth(permission_list=["product-dp:btn:update"])
async def update_mubiao(
    request: Request, params: MubiaoParams, id: int = Path(description="目标ID")
):
    obj = await MubiaoService.update(id, _dump(params))
    if not obj:
        return ResponseUtil.error(msg="目标不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceProductDpAPI.delete(
    "/mubiao/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除目标",
)
@workspaceProductDpAPI.post(
    "/mubiao/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除目标",
)
@Log(title="删除目标", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_mubiao(request: Request, id: int = Path(description="目标ID")):
    success = await MubiaoService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="目标不存在")


@workspaceProductDpAPI.delete(
    "/mubiao/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除目标",
)
@workspaceProductDpAPI.post(
    "/mubiao/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除目标",
)
@Log(title="批量删除目标", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_mubiao_list(request: Request, params: DeleteListParams):
    await MubiaoService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


# ==================== 销售主题分析 ====================


@workspaceProductDpAPI.get(
    "/xsztfx/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取销售主题分析列表",
)
@Log(title="获取销售主题分析列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_xsztfx_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    keyword: Optional[str] = Query(default=None, description="关键字（商品编码/店铺）"),
):
    result, total = await XsztfxService.search(keyword, page, pageSize)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceProductDpAPI.get(
    "/xsztfx/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取销售主题分析详情",
)
@Log(title="获取销售主题分析详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:info"])
async def get_xsztfx_info(request: Request, id: int = Path(description="记录ID")):
    data = await XsztfxService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(data=data)


@workspaceProductDpAPI.post(
    "/xsztfx/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增销售主题分析",
)
@Log(title="新增销售主题分析", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def add_xsztfx(request: Request, params: XsztfxParams):
    await XsztfxService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceProductDpAPI.post(
    "/xsztfx/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新销售主题分析",
)
@Log(title="批量新增/更新销售主题分析", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def batch_xsztfx(request: Request, params: List[XsztfxParams]):
    result = await XsztfxService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceProductDpAPI.put(
    "/xsztfx/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改销售主题分析",
)
@workspaceProductDpAPI.post(
    "/xsztfx/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改销售主题分析",
)
@Log(title="修改销售主题分析", operation_type=OperationType.UPDATE)
@Auth(permission_list=["product-dp:btn:update"])
async def update_xsztfx(
    request: Request, params: XsztfxParams, id: int = Path(description="记录ID")
):
    obj = await XsztfxService.update(id, _dump(params))
    if not obj:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceProductDpAPI.delete(
    "/xsztfx/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除销售主题分析",
)
@workspaceProductDpAPI.post(
    "/xsztfx/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除销售主题分析",
)
@Log(title="删除销售主题分析", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_xsztfx(request: Request, id: int = Path(description="记录ID")):
    success = await XsztfxService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="记录不存在")


@workspaceProductDpAPI.delete(
    "/xsztfx/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除销售主题分析",
)
@workspaceProductDpAPI.post(
    "/xsztfx/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除销售主题分析",
)
@Log(title="批量删除销售主题分析", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_xsztfx_list(request: Request, params: DeleteListParams):
    await XsztfxService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


# ==================== 商品库存分析 ====================


@workspaceProductDpAPI.get(
    "/spkcfx/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取商品库存分析列表",
)
@Log(title="获取商品库存分析列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_spkcfx_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    shangpin_bianma: Optional[str] = Query(default=None, description="商品编码"),
    riqi: Optional[str] = Query(default=None, description="日期"),
):
    filter_args = {}
    if shangpin_bianma:
        filter_args["shangpin_bianma__contains"] = shangpin_bianma
    if riqi:
        filter_args["riqi"] = riqi
    result, total = await SpkcfxService.get_list(page, pageSize, filter_args)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceProductDpAPI.get(
    "/spkcfx/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取商品库存分析详情",
)
@Log(title="获取商品库存分析详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:info"])
async def get_spkcfx_info(request: Request, id: int = Path(description="记录ID")):
    data = await SpkcfxService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(data=data)


@workspaceProductDpAPI.post(
    "/spkcfx/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增商品库存分析",
)
@Log(title="新增商品库存分析", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def add_spkcfx(request: Request, params: SpkcfxParams):
    await SpkcfxService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceProductDpAPI.post(
    "/spkcfx/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新商品库存分析",
)
@Log(title="批量新增/更新商品库存分析", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def batch_spkcfx(request: Request, params: List[SpkcfxParams]):
    result = await SpkcfxService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceProductDpAPI.put(
    "/spkcfx/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改商品库存分析",
)
@workspaceProductDpAPI.post(
    "/spkcfx/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改商品库存分析",
)
@Log(title="修改商品库存分析", operation_type=OperationType.UPDATE)
@Auth(permission_list=["product-dp:btn:update"])
async def update_spkcfx(
    request: Request, params: SpkcfxParams, id: int = Path(description="记录ID")
):
    obj = await SpkcfxService.update(id, _dump(params))
    if not obj:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceProductDpAPI.delete(
    "/spkcfx/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除商品库存分析",
)
@workspaceProductDpAPI.post(
    "/spkcfx/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除商品库存分析",
)
@Log(title="删除商品库存分析", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_spkcfx(request: Request, id: int = Path(description="记录ID")):
    success = await SpkcfxService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="记录不存在")


@workspaceProductDpAPI.delete(
    "/spkcfx/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除商品库存分析",
)
@workspaceProductDpAPI.post(
    "/spkcfx/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除商品库存分析",
)
@Log(title="批量删除商品库存分析", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_spkcfx_list(request: Request, params: DeleteListParams):
    await SpkcfxService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


# ==================== 出入库明细 ====================


@workspaceProductDpAPI.get(
    "/jxcbb/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取出入库明细列表",
)
@Log(title="获取出入库明细列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_jxcbb_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    shangpin_bianma: Optional[str] = Query(default=None, description="商品编码"),
    churuku: Optional[str] = Query(default=None, description="出入库"),
    riqi: Optional[str] = Query(default=None, description="日期"),
):
    filter_args = {}
    if shangpin_bianma:
        filter_args["shangpin_bianma__contains"] = shangpin_bianma
    if churuku:
        filter_args["churuku"] = churuku
    if riqi:
        filter_args["riqi"] = riqi
    result, total = await JxcbbService.get_list(page, pageSize, filter_args)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceProductDpAPI.get(
    "/jxcbb/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取出入库明细详情",
)
@Log(title="获取出入库明细详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:info"])
async def get_jxcbb_info(request: Request, id: int = Path(description="记录ID")):
    data = await JxcbbService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(data=data)


@workspaceProductDpAPI.post(
    "/jxcbb/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增出入库明细",
)
@Log(title="新增出入库明细", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def add_jxcbb(request: Request, params: JxcbbParams):
    await JxcbbService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceProductDpAPI.post(
    "/jxcbb/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新出入库明细",
)
@Log(title="批量新增/更新出入库明细", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def batch_jxcbb(request: Request, params: List[JxcbbParams]):
    result = await JxcbbService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceProductDpAPI.put(
    "/jxcbb/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改出入库明细",
)
@workspaceProductDpAPI.post(
    "/jxcbb/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改出入库明细",
)
@Log(title="修改出入库明细", operation_type=OperationType.UPDATE)
@Auth(permission_list=["product-dp:btn:update"])
async def update_jxcbb(
    request: Request, params: JxcbbParams, id: int = Path(description="记录ID")
):
    obj = await JxcbbService.update(id, _dump(params))
    if not obj:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceProductDpAPI.delete(
    "/jxcbb/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除出入库明细",
)
@workspaceProductDpAPI.post(
    "/jxcbb/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除出入库明细",
)
@Log(title="删除出入库明细", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_jxcbb(request: Request, id: int = Path(description="记录ID")):
    success = await JxcbbService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="记录不存在")


@workspaceProductDpAPI.delete(
    "/jxcbb/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除出入库明细",
)
@workspaceProductDpAPI.post(
    "/jxcbb/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除出入库明细",
)
@Log(title="批量删除出入库明细", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_jxcbb_list(request: Request, params: DeleteListParams):
    await JxcbbService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


# ==================== 采购单 ====================


@workspaceProductDpAPI.get(
    "/cgd/list",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取采购单列表",
)
@Log(title="获取采购单列表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_cgd_list(
    request: Request,
    page: int = Query(default=1, description="页码"),
    pageSize: int = Query(default=10, description="每页数量"),
    shangpin_bianma: Optional[str] = Query(default=None, description="商品编码"),
    caigou_danhao: Optional[str] = Query(default=None, description="采购单号"),
    caigou_riqi: Optional[str] = Query(default=None, description="采购日期"),
):
    filter_args = {}
    if shangpin_bianma:
        filter_args["shangpin_bianma__contains"] = shangpin_bianma
    if caigou_danhao:
        filter_args["caigou_danhao__contains"] = caigou_danhao
    if caigou_riqi:
        filter_args["caigou_riqi"] = caigou_riqi
    result, total = await CgdService.get_list(page, pageSize, filter_args)
    return ResponseUtil.success(
        data={"total": total, "result": result, "page": page, "pageSize": pageSize}
    )


@workspaceProductDpAPI.get(
    "/cgd/info/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="获取采购单详情",
)
@Log(title="获取采购单详情", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:info"])
async def get_cgd_info(request: Request, id: int = Path(description="记录ID")):
    data = await CgdService.get_info(id)
    if not data:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(data=data)


@workspaceProductDpAPI.post(
    "/cgd/add",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新增采购单",
)
@Log(title="新增采购单", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def add_cgd(request: Request, params: CgdParams):
    await CgdService.create([_dump(params)])
    return ResponseUtil.success(msg="新增成功")


@workspaceProductDpAPI.post(
    "/cgd/batch",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量新增/更新采购单",
)
@Log(title="批量新增/更新采购单", operation_type=OperationType.INSERT)
@Auth(permission_list=["product-dp:btn:add"])
async def batch_cgd(request: Request, params: List[CgdParams]):
    result = await CgdService.create([_dump(p) for p in params])
    return ResponseUtil.success(data=result, msg="批量处理完成")


@workspaceProductDpAPI.put(
    "/cgd/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改采购单",
)
@workspaceProductDpAPI.post(
    "/cgd/update/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="修改采购单",
)
@Log(title="修改采购单", operation_type=OperationType.UPDATE)
@Auth(permission_list=["product-dp:btn:update"])
async def update_cgd(
    request: Request, params: CgdParams, id: int = Path(description="记录ID")
):
    obj = await CgdService.update(id, _dump(params))
    if not obj:
        return ResponseUtil.error(msg="记录不存在")
    return ResponseUtil.success(msg="修改成功")


@workspaceProductDpAPI.delete(
    "/cgd/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除采购单",
)
@workspaceProductDpAPI.post(
    "/cgd/delete/{id}",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="删除采购单",
)
@Log(title="删除采购单", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_cgd(request: Request, id: int = Path(description="记录ID")):
    success = await CgdService.delete(id)
    return ResponseUtil.success(msg="删除成功") if success else ResponseUtil.error(msg="记录不存在")


@workspaceProductDpAPI.delete(
    "/cgd/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除采购单",
)
@workspaceProductDpAPI.post(
    "/cgd/deleteList",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="批量删除采购单",
)
@Log(title="批量删除采购单", operation_type=OperationType.DELETE)
@Auth(permission_list=["product-dp:btn:delete"])
async def delete_cgd_list(request: Request, params: DeleteListParams):
    await CgdService.batch_delete(params.ids)
    return ResponseUtil.success(msg="删除成功")


# ==================== 销量-销售属性报表 ====================


@workspaceProductDpAPI.get(
    "/baobiao/xl-xssx",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="销量-销售属性报表",
    description="按销售属性汇总实发单数/实发数量/当期实退数量，返回明细行与总计行。",
)
@Log(title="销量-销售属性报表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_baobiao_xl_xssx(
    request: Request,
    start_date: date = Query(..., description="开始日期（含），如 2026-01-01"),
    end_date: date = Query(..., description="结束日期（含），如 2026-01-31"),
):
    """日期格式 YYYY-MM-DD；结束日期不得早于开始日期。"""
    query = BaobiaoXlXssxQuery(start_date=start_date, end_date=end_date)
    try:
        data = await BaobiaoXlXssxService.report(query)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=data)


# ==================== 渠道维度-热销目标报表 ====================


@workspaceProductDpAPI.get(
    "/baobiao/xl-qudao-mubiao",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="渠道维度-热销目标报表",
    description="按渠道汇总热销目标/实际、主推目标/实销、清仓与新款销量，目标取起始月。",
)
@Log(title="渠道维度-热销目标报表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_baobiao_xl_qudao_mubiao(
    request: Request,
    start_date: date = Query(..., description="开始日期（含），如 2026-01-01"),
    end_date: date = Query(..., description="结束日期（含），如 2026-01-31"),
):
    """日期格式 YYYY-MM-DD；结束日期不得早于开始日期。"""
    query = BaobiaoXlQudaoMubiaoQuery(start_date=start_date, end_date=end_date)
    try:
        data = await BaobiaoXlQudaoMubiaoService.report(query)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=data)


# ==================== 销量-出入库报表 ====================


@workspaceProductDpAPI.get(
    "/baobiao/xl-churuku",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="销量-出入库报表",
    description="按销售属性汇总期初/期末库存快照、实发-实退、采购进仓与调拨，含总计行。",
)
@Log(title="销量-出入库报表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_baobiao_xl_churuku(
    request: Request,
    start_date: date = Query(..., description="开始日期（含），如 2026-01-01"),
    end_date: date = Query(..., description="结束日期（含），如 2026-01-31"),
):
    """日期格式 YYYY-MM-DD；结束日期不得早于开始日期。"""
    query = BaobiaoXlChurukuQuery(start_date=start_date, end_date=end_date)
    try:
        data = await BaobiaoXlChurukuService.report(query)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=data)


# ==================== 新款明细报表 ====================


@workspaceProductDpAPI.get(
    "/baobiao/xk-kx",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="新款明细报表",
    description="按 SKU 汇总新款采购（首单/翻单/下单/入库）、库存、渠道实销等指标。",
)
@Log(title="新款明细报表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_baobiao_xk_kx(
    request: Request,
    start_date: date = Query(..., description="开始日期（含），如 2026-01-01"),
    end_date: date = Query(..., description="结束日期（含），如 2026-01-31"),
):
    """日期格式 YYYY-MM-DD；结束日期不得早于开始日期。库存取 end_date 快照。"""
    query = BaobiaoXkKxQuery(start_date=start_date, end_date=end_date)
    try:
        data = await BaobiaoXkKxService.report(query)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=data)


# ==================== SPU 维度报表 ====================


@workspaceProductDpAPI.get(
    "/baobiao/by-spu",
    response_class=JSONResponse,
    response_model=BaseResponse,
    summary="SPU 维度报表",
    description="按 SPU + 渠道汇总目标与销售数量（实发-实退），目标取起始月。",
)
@Log(title="SPU 维度报表", operation_type=OperationType.SELECT)
@Auth(permission_list=["product-dp:btn:list"])
async def get_baobiao_by_spu(
    request: Request,
    start_date: date = Query(..., description="开始日期（含），如 2026-01-01"),
    end_date: date = Query(..., description="结束日期（含），如 2026-01-31"),
    qudao: Optional[str] = Query(
        default=None, description="渠道（可选，如 天猫；不传则统计全部渠道）"
    ),
):
    """日期格式 YYYY-MM-DD；结束日期不得早于开始日期。"""
    query = BaobiaoBySPUQuery(start_date=start_date, end_date=end_date, qudao=qudao)
    try:
        data = await BaobiaoBySPUService.report(query)
    except ValueError as exc:
        return ResponseUtil.failure(msg=str(exc))
    return ResponseUtil.success(data=data)
