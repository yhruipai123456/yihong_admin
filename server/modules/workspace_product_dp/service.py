# _*_ coding : UTF-8 _*_
# @File : service.py
# @Comment : 商品部工作台服务层（业务规则 + 统计，数据访问委托 repository）
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple, Union

from modules.workspace_product_dp.model import (
    ProductDpDianpu,
    ProductDpMubiao,
    ProductDpShangpin,
)
from modules.workspace_product_dp.repository import (
    BaobiaoBySPU,
    BaobiaoXkKxRepository,
    BaobiaoXlChurukuRepository,
    BaobiaoXlQudaoMubiaoRepository,
    BaobiaoXlXssxRepository,
    CgdRepository,
    DianpuRepository,
    JxcbbRepository,
    MubiaoRepository,
    ShangpinRepository,
    SpkcfxRepository,
    XsztfxRepository,
)
from modules.workspace_product_dp.schema import (
    BaobiaoBySPUItem,
    BaobiaoBySPUQuery,
    BaobiaoBySPUResult,
    BaobiaoXkKxItem,
    BaobiaoXkKxQuery,
    BaobiaoXkKxResult,
    BaobiaoXlChurukuItem,
    BaobiaoXlChurukuQuery,
    BaobiaoXlChurukuResult,
    BaobiaoXlQudaoMubiaoItem,
    BaobiaoXlQudaoMubiaoQuery,
    BaobiaoXlQudaoMubiaoResult,
    BaobiaoXlXssxItem,
    BaobiaoXlXssxQuery,
    BaobiaoXlXssxResult,
)


class _ProductDpBaseService:
    """基础服务：把通用 CRUD 转发给对应的 Repository。"""

    repository = None

    @classmethod
    async def get_list(
        cls,
        page: int,
        page_size: int,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[List[str]] = None,
    ) -> Tuple[List[dict], int]:
        return await cls.repository.get_list(page, page_size, filters, order_by)

    @classmethod
    async def get_info(cls, record_id: int) -> Optional[dict]:
        return await cls.repository.get_info(record_id)

    @classmethod
    async def create(
        cls, data: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> Dict[str, int]:
        return await cls.repository.create(data)

    @classmethod
    async def update(cls, record_id: int, data: Dict[str, Any]):
        return await cls.repository.update(record_id, data)

    @classmethod
    async def delete(cls, record_id: int) -> bool:
        return await cls.repository.delete(record_id)

    @classmethod
    async def batch_delete(cls, ids: List[int]) -> Tuple[int, int]:
        return await cls.repository.batch_delete(ids)


class ShangpinService(_ProductDpBaseService):
    repository = ShangpinRepository

    @classmethod
    async def update(cls, record_id: int, data: Dict[str, Any]):
        bianma = data.get("shangpin_bianma")
        if bianma:
            existing = await ProductDpShangpin.get_or_none(shangpin_bianma=bianma)
            if existing and int(existing.id) != int(record_id):
                raise ValueError("商品编码已存在")
        return await super().update(record_id, data)


class DianpuService(_ProductDpBaseService):
    repository = DianpuRepository


class MubiaoService(_ProductDpBaseService):
    repository = MubiaoRepository


class XsztfxService(_ProductDpBaseService):
    repository = XsztfxRepository

    @classmethod
    async def search(
        cls, keyword: Optional[str], page: int, page_size: int
    ) -> Tuple[List[dict], int]:
        return await cls.repository.search(keyword, page, page_size)


class SpkcfxService(_ProductDpBaseService):
    repository = SpkcfxRepository


class JxcbbService(_ProductDpBaseService):
    repository = JxcbbRepository


class CgdService(_ProductDpBaseService):
    repository = CgdRepository


class BaobiaoXlXssxService:
    """销量-销售属性报表业务服务。"""

    @classmethod
    async def report(cls, query: BaobiaoXlXssxQuery) -> BaobiaoXlXssxResult:
        """按销售属性汇总实发/实退，并计算退货率与占比。"""
        if query.start_date > query.end_date:
            raise ValueError("开始日期不能晚于结束日期")

        rows = await BaobiaoXlXssxRepository.aggregate_by_xssx(
            query.start_date, query.end_date
        )

        raw_items: List[Tuple[str, int, int, int]] = []
        total_danshu = total_shuliang = total_shitui = 0
        for row in rows:
            xssx = row.get("xiaoshou_shuxing") or ""
            danshu = int(row.get("shifa_danshu") or 0)
            shuliang = int(row.get("shifa_shuliang") or 0)
            shitui = int(row.get("dangqi_shitui_shuliang") or 0)
            total_danshu += danshu
            total_shuliang += shuliang
            total_shitui += shitui
            raw_items.append((xssx, danshu, shuliang, shitui))

        # 总计净发货（实发-实退），作为占比的分母
        total_jian = total_shuliang - total_shitui

        items = [
            cls._build_item(xssx, danshu, shuliang, shitui, total_jian)
            for xssx, danshu, shuliang, shitui in raw_items
        ]
        total = cls._build_item(
            "总计", total_danshu, total_shuliang, total_shitui, total_jian
        )
        return BaobiaoXlXssxResult(items=items, total=total)

    @staticmethod
    def _build_item(
        xssx: str, danshu: int, shuliang: int, shitui: int, total_jian: int
    ) -> BaobiaoXlXssxItem:
        jian = shuliang - shitui
        tuihuo_lv = (shitui / shuliang) if shuliang else 0.0
        zhanbi = (jian / total_jian) if total_jian else 0.0
        return BaobiaoXlXssxItem(
            xiaoshou_shuxing=xssx,
            shifa_danshu=danshu,
            shifa_shuliang=shuliang,
            dangqi_shitui_shuliang=shitui,
            shifa_jian_shitui=jian,
            tuihuo_lv=round(tuihuo_lv, 4),
            shifa_jian_shitui_zhanbi=round(zhanbi, 4),
        )


class BaobiaoXlQudaoMubiaoService:
    """渠道维度-热销目标报表业务服务。"""

    @classmethod
    async def report(
        cls, query: BaobiaoXlQudaoMubiaoQuery
    ) -> BaobiaoXlQudaoMubiaoResult:
        if query.start_date > query.end_date:
            raise ValueError("开始日期不能晚于结束日期")

        # 目标取起始日期所在月（mubiao.yuefen 存整数月 1~12）
        yuefen = query.start_date.month

        sales_rows = await BaobiaoXlQudaoMubiaoRepository.aggregate_by_qudao(
            query.start_date, query.end_date
        )
        mubiao_rows = await BaobiaoXlQudaoMubiaoRepository.aggregate_mubiao_by_qudao(
            yuefen
        )
        zhutui_mubiao_rows = (
            await BaobiaoXlQudaoMubiaoRepository.aggregate_zhutui_mubiao_by_qudao(
                yuefen
            )
        )
        zhutui_shixiao_rows = (
            await BaobiaoXlQudaoMubiaoRepository.aggregate_zhutui_shixiao_by_qudao(
                query.start_date, query.end_date
            )
        )

        # 销售侧：渠道 -> 热销实际 / 清仓销量 / 新款销量
        sales_map: Dict[str, Dict[str, int]] = {
            (row.get("qudao") or "").strip(): {
                "resao_shiji": int(row.get("resao_shiji") or 0),
                "qingcang_xiaoliang": int(row.get("qingcang_xiaoliang") or 0),
                "xinkuan_xiaoliang": int(row.get("xinkuan_xiaoliang") or 0),
            }
            for row in sales_rows
        }
        # 目标侧：渠道 -> 热销目标 / 主推目标 / 主推款实销
        resao_mubiao_map: Dict[str, int] = {
            (row.get("qudao") or "").strip(): int(row.get("resao_mubiao") or 0)
            for row in mubiao_rows
        }
        zhutui_mubiao_map: Dict[str, int] = {
            (row.get("qudao") or "").strip(): int(row.get("zhutui_mubiao") or 0)
            for row in zhutui_mubiao_rows
        }
        zhutui_shixiao_map: Dict[str, int] = {
            (row.get("qudao") or "").strip(): int(row.get("zhutui_shixiao") or 0)
            for row in zhutui_shixiao_rows
        }

        # 以固定渠道全集为行驱动，保证 6 个渠道固定齐全显示（缺失按 0 处理）
        items: List[BaobiaoXlQudaoMubiaoItem] = []
        for qudao in BaobiaoXlQudaoMubiaoRepository.QUDAO_ORDER:
            sales = sales_map.get(qudao, {})
            resao_mubiao = resao_mubiao_map.get(qudao, 0)
            resao_shiji = sales.get("resao_shiji", 0)
            zhutui_mubiao = zhutui_mubiao_map.get(qudao, 0)
            zhutui_shixiao = zhutui_shixiao_map.get(qudao, 0)
            resao_wanchenglv = (
                resao_shiji / resao_mubiao if resao_mubiao else 0.0
            )
            zhutui_wanchenglv = (
                zhutui_shixiao / zhutui_mubiao if zhutui_mubiao else 0.0
            )
            items.append(
                BaobiaoXlQudaoMubiaoItem(
                    qudao=qudao,
                    resao_mubiao=resao_mubiao,
                    resao_shiji=resao_shiji,
                    resao_wanchenglv=round(resao_wanchenglv, 4),
                    zhutui_mubiao=zhutui_mubiao,
                    zhutui_shixiao=zhutui_shixiao,
                    zhutui_wanchenglv=round(zhutui_wanchenglv, 4),
                    qingcang_xiaoliang=sales.get("qingcang_xiaoliang", 0),
                    xinkuan_xiaoliang=sales.get("xinkuan_xiaoliang", 0),
                )
            )
        return BaobiaoXlQudaoMubiaoResult(items=items)


class BaobiaoXlChurukuService:
    """销量-出入库报表业务服务。"""

    @classmethod
    async def report(cls, query: BaobiaoXlChurukuQuery) -> BaobiaoXlChurukuResult:
        if query.start_date > query.end_date:
            raise ValueError("开始日期不能晚于结束日期")

        sales_rows = await BaobiaoXlChurukuRepository.aggregate_sales_by_xssx(
            query.start_date, query.end_date
        )
        kucun_rows = await BaobiaoXlChurukuRepository.aggregate_kucun_by_xssx(
            query.start_date, query.end_date
        )

        # 销售侧：销售属性 -> 实发-实退
        sales_map: Dict[str, int] = {
            (row.get("xiaoshou_shuxing") or "").strip(): int(
                row.get("shifa_jian_shitui") or 0
            )
            for row in sales_rows
        }
        # 出入库侧：销售属性 -> 五个库存/流量指标
        kucun_map: Dict[str, Dict[str, int]] = {}
        for row in kucun_rows:
            kucun_map[(row.get("xiaoshou_shuxing") or "").strip()] = {
                "qichu": int(row.get("qichu_shuliang") or 0),
                "qimo": int(row.get("qimo_shuliang") or 0),
                "caigou": int(row.get("caigou_jincang") or 0),
                "diaobo_ru": int(row.get("diaobo_ru") or 0),
                "diaobo_chu": int(row.get("diaobo_chu") or 0),
            }

        # 以两个来源的并集为最终行，按固定顺序排序（未知属性排在最后）
        order_map = {
            name: idx
            for idx, name in enumerate(BaobiaoXlChurukuRepository.XSSX_ORDER)
        }
        xssx_list = sorted(
            set(sales_map) | set(kucun_map),
            key=lambda x: order_map.get(x, len(order_map)),
        )

        total_qichu = sum(v["qichu"] for v in kucun_map.values())
        total_qimo = sum(v["qimo"] for v in kucun_map.values())
        total_caigou = sum(v["caigou"] for v in kucun_map.values())
        total_diaobo_ru = sum(v["diaobo_ru"] for v in kucun_map.values())
        total_diaobo_chu = sum(v["diaobo_chu"] for v in kucun_map.values())
        total_shifa_jian_shitui = sum(sales_map.values())

        items: List[BaobiaoXlChurukuItem] = []
        for xssx in xssx_list:
            k = kucun_map.get(xssx, {})
            items.append(
                cls._make_item(
                    xssx,
                    k.get("qichu", 0),
                    k.get("qimo", 0),
                    sales_map.get(xssx, 0),
                    k.get("caigou", 0),
                    k.get("diaobo_ru", 0),
                    k.get("diaobo_chu", 0),
                    total_qichu,
                    total_qimo,
                    total_shifa_jian_shitui,
                )
            )
        # 总计行的占比分母用总计自身，因此占比为 1（分母为 0 时为 0）
        total = cls._make_item(
            "总计",
            total_qichu,
            total_qimo,
            total_shifa_jian_shitui,
            total_caigou,
            total_diaobo_ru,
            total_diaobo_chu,
            total_qichu,
            total_qimo,
            total_shifa_jian_shitui,
        )
        return BaobiaoXlChurukuResult(items=items, total=total)

    @staticmethod
    def _make_item(
        xssx: str,
        qichu: int,
        qimo: int,
        shifa_jian_shitui: int,
        caigou: int,
        diaobo_ru: int,
        diaobo_chu: int,
        total_qichu: int,
        total_qimo: int,
        total_shifa_jian_shitui: int,
    ) -> BaobiaoXlChurukuItem:
        kucun_zengjia = qimo - qichu
        zengzhang_lv = (kucun_zengjia / qichu) if qichu else 0.0
        qichu_zhanbi = (qichu / total_qichu) if total_qichu else 0.0
        qimo_zhanbi = (qimo / total_qimo) if total_qimo else 0.0
        shifa_shitui_zhanbi = (
            (shifa_jian_shitui / total_shifa_jian_shitui)
            if total_shifa_jian_shitui
            else 0.0
        )
        return BaobiaoXlChurukuItem(
            xiaoshou_shuxing=xssx,
            qichu_shuliang=qichu,
            qimo_shuliang=qimo,
            shifa_jian_shitui=shifa_jian_shitui,
            caigou_jincang=caigou,
            diaobo_ru=diaobo_ru,
            diaobo_chu=diaobo_chu,
            kucun_zengjia=kucun_zengjia,
            zengzhang_lv=round(zengzhang_lv, 4),
            qichu_zhanbi=round(qichu_zhanbi, 4),
            qimo_zhanbi=round(qimo_zhanbi, 4),
            shifa_shitui_zhanbi=round(shifa_shitui_zhanbi, 4),
        )


class BaobiaoXkKxService:
    """新款明细报表业务服务。"""

    @classmethod
    async def report(cls, query: BaobiaoXkKxQuery) -> BaobiaoXkKxResult:
        if query.start_date > query.end_date:
            raise ValueError("开始日期不能晚于结束日期")

        caigou_rows = await BaobiaoXkKxRepository.aggregate_xinkuan()
        kucun_rows = await BaobiaoXkKxRepository.aggregate_kucun(query.end_date)
        xiaoshou_rows = await BaobiaoXkKxRepository.aggregate_xiaoshou(
            query.start_date, query.end_date
        )

        # 采购侧：商品编码 -> 款号/板号/首单/下单合计/已入库
        caigou_map: Dict[str, Dict[str, Any]] = {}
        for row in caigou_rows:
            bianma = (row.get("shangpin_bianma") or "").strip()
            caigou_map[bianma] = {
                "duiying_kuanhao": row.get("duiying_kuanhao") or "",
                "duiying_banhao": row.get("duiying_banhao") or "",
                "shoudan_shuliang": int(row.get("shoudan_shuliang") or 0),
                "xiadan_heji": int(row.get("shuliang") or 0),
                "yiruku_shuliang": int(row.get("yiruku_shuliang") or 0),
            }

        # 库存侧：商品编码 -> 近7/15/30日净实发、库存、在途、成本价
        kucun_map: Dict[str, Dict[str, Any]] = {}
        for row in kucun_rows:
            bianma = (row.get("shangpin_bianma") or "").strip()
            kucun_map[bianma] = {
                "jin7ri_xiaoshou": int(row.get("jin7ri_shifa_jian_shitui") or 0),
                "jin15ri_xiaoshou": int(row.get("jin15ri_shifa_jian_shitui") or 0),
                "jin30ri_shifa_jian_shitui": int(
                    row.get("jin30ri_shifa_jian_shitui") or 0
                ),
                "kucun": int(row.get("zhucang_fencang_shiji_kucun") or 0),
                "zaitou": int(row.get("caigou_zaitou") or 0),
                "kucun_chengben": float(row.get("chengbenjia") or 0),
            }

        # 销售侧：商品编码 -> 实发/实退/净实发及分渠道、分 B/C 端
        xiaoshou_map: Dict[str, Dict[str, Any]] = {}
        for row in xiaoshou_rows:
            bianma = (row.get("shangpin_bianma") or "").strip()
            xiaoshou_map[bianma] = {
                "zong_shifa_shuliang": int(row.get("shifa_shuliang") or 0),
                "zong_shixiao_shuliang": int(row.get("shifa_jian_shitui") or 0),
                "dangqi_shitui_shuliang": int(
                    row.get("dangqi_shitui_shuliang") or 0
                ),
                "xinmeiti_shixiao": int(
                    row.get("xinmeiti_shifa_jian_shitui") or 0
                ),
                "tianmao_shixiao": int(row.get("tianmao_shifa_jian_shitui") or 0),
                "pinduoduo_shixiao": int(
                    row.get("pinduoduo_shifa_jian_shitui") or 0
                ),
                "jingdong_shixiao": int(row.get("jingdong_shifa_jian_shitui") or 0),
                "b_duan_shixiao": int(row.get("b_duan_shifa_jian_shitui") or 0),
                "c_duan_shixiao": int(row.get("c_duan_shifa_jian_shitui") or 0),
            }

        # 三个来源取并集，按商品编码排序，保证每个 SKU 都出一行
        bianma_set = set(caigou_map) | set(kucun_map) | set(xiaoshou_map)

        items: List[BaobiaoXkKxItem] = []
        for bianma in sorted(bianma_set):
            c = caigou_map.get(bianma, {})
            k = kucun_map.get(bianma, {})
            x = xiaoshou_map.get(bianma, {})

            shoudan = c.get("shoudan_shuliang", 0)
            xiadan = c.get("xiadan_heji", 0)
            yiruku = c.get("yiruku_shuliang", 0)
            kucun = k.get("kucun", 0)
            zaitou = k.get("zaitou", 0)
            zong_shixiao = x.get("zong_shixiao_shuliang", 0)
            zong_shifa = x.get("zong_shifa_shuliang", 0)
            dangqi_shitui = x.get("dangqi_shitui_shuliang", 0)
            jin30ri_jing = k.get("jin30ri_shifa_jian_shitui", 0)

            # 完成率按参考代码：总实销 / 已入库（或下单合计）
            wanchenglv_huihuo = (zong_shixiao / yiruku) if yiruku else 0.0
            wanchenglv_dingdan = (zong_shixiao / xiadan) if xiadan else 0.0
            tuihuo_lv = (dangqi_shitui / zong_shifa) if zong_shifa else 0.0
            jin30ri_kuxiaobi = (kucun / jin30ri_jing) if jin30ri_jing else 0.0

            items.append(
                BaobiaoXkKxItem(
                    duiying_kuanhao=c.get("duiying_kuanhao", ""),
                    duiying_banhao=c.get("duiying_banhao", ""),
                    shangpin_bianma=bianma,
                    shoudan_shuliang=shoudan,
                    fandan_shuliang=xiadan - shoudan,
                    xiadan_heji=xiadan,
                    kucun=kucun,
                    zaitou=zaitou,
                    kucun_jia_zaitou=kucun + zaitou,
                    jin7ri_xiaoshou=k.get("jin7ri_xiaoshou", 0),
                    jin15ri_xiaoshou=k.get("jin15ri_xiaoshou", 0),
                    zong_shixiao_shuliang=zong_shixiao,
                    wanchenglv_huihuo=round(wanchenglv_huihuo, 4),
                    wanchenglv_dingdan=round(wanchenglv_dingdan, 4),
                    xinmeiti_shixiao=x.get("xinmeiti_shixiao", 0),
                    tianmao_shixiao=x.get("tianmao_shixiao", 0),
                    pinduoduo_shixiao=x.get("pinduoduo_shixiao", 0),
                    jingdong_shixiao=x.get("jingdong_shixiao", 0),
                    b_duan_shixiao=x.get("b_duan_shixiao", 0),
                    c_duan_shixiao=x.get("c_duan_shixiao", 0),
                    zong_shifa_shuliang=zong_shifa,
                    dangqi_shitui_shuliang=dangqi_shitui,
                    tuihuo_lv=round(tuihuo_lv, 4),
                    jin30ri_kuxiaobi=round(jin30ri_kuxiaobi, 4),
                    kucun_chengben=k.get("kucun_chengben", 0.0),
                )
            )

        return BaobiaoXkKxResult(items=items)


class ProductDpWorkbenchService:
    """商品部工作台统计服务。"""

    @staticmethod
    def _format_distribution(
        counter: Counter, *, limit: int = 10, empty_label: str = "未知"
    ) -> List[Dict[str, Any]]:
        return [
            {"name": name or empty_label, "value": value}
            for name, value in counter.most_common(limit)
        ]

    @classmethod
    async def get_overview(cls) -> Dict[str, Any]:
        shangpin_total = await ProductDpShangpin.all().count()
        dianpu_total = await ProductDpDianpu.all().count()
        mubiao_total = await ProductDpMubiao.all().count()

        zhutui_rows = await ProductDpMubiao.filter(is_zhutui=1).values("shangpin_bianma")
        zhutui_total = len({
            row.get("shangpin_bianma") for row in zhutui_rows
            if row.get("shangpin_bianma")
        })

        dianpu_rows = await ProductDpDianpu.all().values("qudao")
        qudao_counter: Counter[str] = Counter()
        for row in dianpu_rows:
            qudao_counter[row.get("qudao") or "未知渠道"] += 1

        mubiao_rows = await ProductDpMubiao.all().values("yuefen", "qudao", "mubiao")
        yuefen_counter: Counter[str] = Counter()
        qudao_mubiao_counter: Counter[str] = Counter()
        for row in mubiao_rows:
            yuefen = row.get("yuefen")
            qudao = row.get("qudao") or "未知渠道"
            mubiao = row.get("mubiao") or 0
            yuefen_counter[str(yuefen) if yuefen is not None else "未知月份"] += mubiao
            qudao_mubiao_counter[qudao] += mubiao

        return {
            "shangpinTotal": shangpin_total,
            "dianpuTotal": dianpu_total,
            "mubiaoTotal": mubiao_total,
            "zhutuiTotal": zhutui_total,
            "qudaoDistribution": cls._format_distribution(qudao_counter),
            "mubiaoByYuefen": cls._format_distribution(yuefen_counter, limit=12),
            "mubiaoByQudao": cls._format_distribution(qudao_mubiao_counter),
        }


class WorkspaceProductDpPermissionService:
    """商品部工作台菜单与按钮权限初始化（幂等）。"""

    MENUS = [
        {
            "code": "Workspace",
            "name": "Workspace",
            "path": "/workspace",
            "component": "/index/index",
            "title": "menus.workspace.title",
            "icon": "&#xe742;",
            "order": 4,
            "parent": None,
        },
        {
            "code": "ProductDp",
            "name": "ProductDp",
            "path": "/workspace/product_dp",
            "component": "/workspace/product_dp/index",
            "title": "menus.workspace.product_dp",
            "icon": "&#xe775;",
            "order": 1,
            "parent": "Workspace",
        },
    ]

    BUTTONS = [
        ("product-dp:btn:list", "buttons.list", 1),
        ("product-dp:btn:info", "buttons.info", 2),
        ("product-dp:btn:add", "buttons.add", 3),
        ("product-dp:btn:update", "buttons.update", 4),
        ("product-dp:btn:delete", "buttons.delete", 5),
    ]

    @classmethod
    async def ensure_permissions(cls, redis=None) -> bool:
        from modules import SystemPermission, SystemRole, SystemRolePermission
        from utils.get_redis import RedisKeyConfig

        changed = False
        menu_ids: dict = {}

        for menu in cls.MENUS:
            parent_id = menu_ids.get(menu["parent"]) if menu["parent"] else None
            obj = await SystemPermission.get_or_none(
                name=menu["name"], menu_type=0, is_del=False
            )
            if not obj:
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
                changed = True
            else:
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
                if updates:
                    for field, value in updates.items():
                        setattr(obj, field, value)
                    await obj.save(update_fields=list(updates.keys()))
                    changed = True
            menu_ids[menu["code"]] = obj.id

        product_dp_menu_id = menu_ids["ProductDp"]
        permission_ids = list(menu_ids.values())

        for code, title, order in cls.BUTTONS:
            btn = await SystemPermission.get_or_none(code=code, menu_type=1, is_del=False)
            if not btn:
                btn = await SystemPermission.create(
                    menu_type=1,
                    code=code,
                    parent_id=product_dp_menu_id,
                    name=code,
                    title=title,
                    order=order,
                )
                changed = True
            else:
                updates = {
                    field: value
                    for field, value in {
                        "parent_id": product_dp_menu_id,
                        "title": title,
                        "order": order,
                    }.items()
                    if getattr(btn, field) != value
                }
                if updates:
                    for field, value in updates.items():
                        setattr(btn, field, value)
                    await btn.save(update_fields=list(updates.keys()))
                    changed = True
            permission_ids.append(btn.id)

        admin_roles = await SystemRole.filter(code="admin", is_del=False).all()
        for role in admin_roles:
            for perm_id in permission_ids:
                exists = await SystemRolePermission.filter(
                    role_id=role.id, permission_id=perm_id, is_del=False
                ).exists()
                if not exists:
                    await SystemRolePermission.create(
                        role_id=role.id, permission_id=perm_id
                    )
                    changed = True

        if changed and redis:
            route_keys = await redis.keys(f"{RedisKeyConfig.USER_ROUTES.key}:*")
            if route_keys:
                await redis.delete(*route_keys)

        return changed


class BaobiaoBySPUService:
    """SPU 维度报表业务服务。"""

    @classmethod
    async def report(cls, query: BaobiaoBySPUQuery) -> BaobiaoBySPUResult:
        if query.start_date > query.end_date:
            raise ValueError("开始日期不能晚于结束日期")

        rows = await BaobiaoBySPU.aggregate_by_spu(
            query.start_date,
            query.end_date,
            query.qudao.strip() if query.qudao else None,
        )
        items: List[BaobiaoBySPUItem] = []
        for row in rows:
            mubiao = int(row.get("mubiao") or 0)
            xiaoshou_shuliang = int(row.get("xiaoshou_shuliang") or 0)
            items.append(
                BaobiaoBySPUItem(
                    spu=(row.get("spu") or "").strip(),
                    qudao=(row.get("qudao") or "").strip(),
                    mubiao=mubiao,
                    xiaoshou_shuliang=xiaoshou_shuliang,
                    wanchenglv=round(xiaoshou_shuliang / mubiao, 4)
                    if mubiao
                    else 0.0,
                )
            )
        return BaobiaoBySPUResult(items=items)
