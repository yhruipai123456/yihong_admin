# _*_ coding : UTF-8 _*_
# @File : repository.py
# @Comment : 商品部工作台数据访问层（CRUD + 批量 upsert）
from typing import Any, Dict, List, Optional, Tuple, Union

from tortoise import Tortoise
from tortoise.expressions import Q

from modules.workspace_product_dp.model import (
    ProductDpCgd,
    ProductDpDianpu,
    ProductDpJxcbb,
    ProductDpMubiao,
    ProductDpShangpin,
    ProductDpSpkcfx,
    ProductDpXsztfx,
)


class _ProductDpBaseRepository:
    """通用数据访问基类。

    注意：这三张业务表没有 is_del 软删除字段，删除操作均为物理删除。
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
        """一次性查出这些唯一键对应的已存在记录，返回 {唯一键: 记录}。

        用首个唯一键字段做 IN 预筛，再在内存里精确匹配，避免构造深层 OR 条件
        （组合唯一键用连续 | 会形成深层嵌套，超过递归上限）。
        """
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
                # 唯一键不完整，无法匹配，直接新增
                create_rows.append(it)
            else:
                key_to_item[key] = it  # 同批重复唯一键，后写覆盖

        # 一次性查出已存在的记录，避免逐条 SELECT（N+1）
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


class ShangpinRepository(_ProductDpBaseRepository):
    model = ProductDpShangpin
    unique_fields = ["shangpin_bianma"]


class DianpuRepository(_ProductDpBaseRepository):
    model = ProductDpDianpu
    unique_fields = ["dianpu_mingcheng"]


class MubiaoRepository(_ProductDpBaseRepository):
    model = ProductDpMubiao
    unique_fields = ["shangpin_bianma", "yuefen", "qudao"]


class XsztfxRepository(_ProductDpBaseRepository):
    """销售主题分析数据访问层。

    唯一键：(riqi, shangpin_bianma, dianpu)，upsert 复用基类 create。
    """

    model = ProductDpXsztfx
    unique_fields = ["riqi", "shangpin_bianma", "dianpu"]

    @classmethod
    async def search(
        cls, keyword: Optional[str], page: int, page_size: int
    ) -> Tuple[List[dict], int]:
        """按关键字模糊搜索（商品编码 或 店铺），分页返回 (列表, 总数)。"""
        query = cls.model.all()
        if keyword:
            query = query.filter(
                Q(shangpin_bianma__contains=keyword) | Q(dianpu__contains=keyword)
            )
        total = await query.count()
        items = await query.order_by("-id").offset((page - 1) * page_size).limit(page_size).values()
        return list(items), total


class SpkcfxRepository(_ProductDpBaseRepository):
    """商品库存分析数据访问层。唯一键：(shangpin_bianma, riqi)。"""

    model = ProductDpSpkcfx
    unique_fields = ["shangpin_bianma", "riqi"]


class JxcbbRepository(_ProductDpBaseRepository):
    """出入库明细数据访问层。唯一键：(shangpin_bianma, riqi)。"""

    model = ProductDpJxcbb
    unique_fields = ["shangpin_bianma", "riqi"]


class CgdRepository(_ProductDpBaseRepository):
    """采购单数据访问层。唯一键：(caigou_danhao, shangpin_bianma)。"""

    model = ProductDpCgd
    unique_fields = ["caigou_danhao", "shangpin_bianma"]


class BaobiaoXlXssxRepository:
    """销量-销售属性报表数据访问层（聚合查询）。"""

    XSSX_LIST = (
        "阿里外采", "巴拉", "常销款", "客户款", "平销款",
        "清仓款", "热销款", "外采", "新款", "TK外采",
    )

    @classmethod
    async def aggregate_by_xssx(cls, start_date, end_date) -> List[dict]:
        """按销售属性聚合实发单数/实发数量/当期实退数量（日期范围内）。"""
        literals = ", ".join(f"'{x}'" for x in cls.XSSX_LIST)
        sql = f"""
            SELECT
                sp.xiaoshou_shuxing AS xiaoshou_shuxing,
                SUM(fenxi.shifa_danshu) AS shifa_danshu,
                SUM(fenxi.shifa_shuliang) AS shifa_shuliang,
                SUM(fenxi.dangqi_shitui_shuliang) AS dangqi_shitui_shuliang
            FROM product_dp_xsztfx AS fenxi
            LEFT JOIN product_dp_shangpin AS sp
                ON fenxi.shangpin_bianma = sp.shangpin_bianma
            WHERE fenxi.riqi >= %s
              AND fenxi.riqi <= %s
              AND sp.xiaoshou_shuxing IN ({literals})
            GROUP BY sp.xiaoshou_shuxing
            ORDER BY FIELD(sp.xiaoshou_shuxing, {literals})
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(
            sql,
            [start_date.isoformat(), end_date.isoformat()],
        )


class BaobiaoBySPU:
    """按 SPU（款式编码）+ 渠道聚合报表数据访问层。"""

    @classmethod
    async def aggregate_by_spu(
        cls, start_date, end_date, qudao: Optional[str] = None
    ) -> List[dict]:
        """按 (SPU, 渠道) 汇总目标与销售数量，输出 4 列。

        1. 销售侧：区间内按 SPU + 渠道汇总销售数量（实发 - 当期实退）；
        2. 目标侧：起始日期所在月按 SPU + 渠道汇总目标（mubiao）；
        3. 以 (SPU, 渠道) 求并集，缺失按 0 补齐。
        qudao 为空统计全部固定渠道；指定时仅统计该渠道（须在固定渠道内）。
        """
        qudao_order = BaobiaoXlQudaoMubiaoRepository.QUDAO_ORDER
        if qudao:
            qudao = qudao.strip()
            if qudao not in qudao_order:
                return []
            sales_filter = "AND dianpu.qudao = %s"
            mubiao_filter = "AND mubiao.qudao = %s"
            qudao_params = [qudao]
        else:
            literals = BaobiaoXlQudaoMubiaoRepository._qudao_literals()
            sales_filter = f"AND dianpu.qudao IN ({literals})"
            mubiao_filter = f"AND mubiao.qudao IN ({literals})"
            qudao_params = []
        start = start_date.isoformat()
        end = end_date.isoformat()

        # 1. 销售侧：不区分销售属性，销售数量 = 实发 - 当期实退
        sales_sql = f"""
            SELECT
                sp.kuanshi_bianma AS spu,
                dianpu.qudao AS qudao,
                SUM(COALESCE(fenxi.shifa_shuliang, 0)
                    - COALESCE(fenxi.dangqi_shitui_shuliang, 0)) AS xiaoshou_shuliang
            FROM product_dp_xsztfx AS fenxi
            LEFT JOIN product_dp_shangpin AS sp
                ON fenxi.shangpin_bianma = sp.shangpin_bianma
            LEFT JOIN product_dp_dianpu AS dianpu
                ON fenxi.dianpu = dianpu.dianpu_mingcheng
            WHERE fenxi.riqi >= %s
              AND fenxi.riqi <= %s
              {sales_filter}
            GROUP BY sp.kuanshi_bianma, dianpu.qudao
        """

        # 2. 目标侧：起始日期所在月的目标之和
        mubiao_sql = f"""
            SELECT
                sp.kuanshi_bianma AS spu,
                mubiao.qudao AS qudao,
                SUM(COALESCE(mubiao.mubiao, 0)) AS mubiao
            FROM product_dp_mubiao AS mubiao
            LEFT JOIN product_dp_shangpin AS sp
                ON mubiao.shangpin_bianma = sp.shangpin_bianma
            WHERE mubiao.yuefen = %s
              {mubiao_filter}
            GROUP BY sp.kuanshi_bianma, mubiao.qudao
        """

        conn = Tortoise.get_connection("product_dp")
        sales_rows = await conn.execute_query_dict(
            sales_sql, [start, end] + qudao_params
        )
        mubiao_rows = await conn.execute_query_dict(
            mubiao_sql, [start_date.month] + qudao_params
        )

        # 3. 合并两侧结果，按 (SPU, 渠道) 求并集
        merged: Dict[Tuple[str, str], Dict[str, int]] = {}

        def _key(row: dict) -> Tuple[str, str]:
            return (row.get("spu") or "").strip(), (row.get("qudao") or "").strip()

        for row in sales_rows + mubiao_rows:
            spu, qudao = _key(row)
            if not spu or not qudao:
                continue
            agg = merged.setdefault((spu, qudao), {"mubiao": 0, "xiaoshou_shuliang": 0})
            agg["mubiao"] += int(row.get("mubiao") or 0)
            agg["xiaoshou_shuliang"] += int(row.get("xiaoshou_shuliang") or 0)

        qudao_rank = {
            q: idx
            for idx, q in enumerate(BaobiaoXlQudaoMubiaoRepository.QUDAO_ORDER)
        }
        items: List[dict] = [
            {
                "spu": spu,
                "qudao": qudao,
                "mubiao": agg["mubiao"],
                "xiaoshou_shuliang": agg["xiaoshou_shuliang"],
            }
            for (spu, qudao), agg in merged.items()
        ]
        items.sort(key=lambda x: (x["spu"], qudao_rank.get(x["qudao"], 999)))
        return items


class BaobiaoXlQudaoMubiaoRepository:
    """渠道维度-热销目标报表数据访问层（4 条聚合查询）。"""

    # 渠道固定顺序，同时作为 SQL IN / FIELD 的取值来源
    QUDAO_ORDER = ("新媒体", "天猫", "拼多多", "京东", "TK", "B端")

    @classmethod
    def _qudao_literals(cls) -> str:
        return ", ".join(f"'{q}'" for q in cls.QUDAO_ORDER)

    @classmethod
    async def aggregate_by_qudao(cls, start_date, end_date) -> List[dict]:
        """销售侧：渠道 -> 热销实际 / 清仓销量 / 新款销量（均为实发-实退）。"""
        literals = cls._qudao_literals()
        sql = f"""
            SELECT
                dianpu.qudao AS qudao,
                SUM(CASE WHEN sp.xiaoshou_shuxing = '热销款'
                    THEN COALESCE(fenxi.shifa_shuliang, 0)
                       - COALESCE(fenxi.dangqi_shitui_shuliang, 0)
                    ELSE 0 END) AS resao_shiji,
                SUM(CASE WHEN sp.xiaoshou_shuxing = '清仓款'
                    THEN COALESCE(fenxi.shifa_shuliang, 0)
                       - COALESCE(fenxi.dangqi_shitui_shuliang, 0)
                    ELSE 0 END) AS qingcang_xiaoliang,
                SUM(CASE WHEN sp.xiaoshou_shuxing = '新款'
                    THEN COALESCE(fenxi.shifa_shuliang, 0)
                       - COALESCE(fenxi.dangqi_shitui_shuliang, 0)
                    ELSE 0 END) AS xinkuan_xiaoliang
            FROM product_dp_xsztfx AS fenxi
            LEFT JOIN product_dp_shangpin AS sp
                ON fenxi.shangpin_bianma = sp.shangpin_bianma
            LEFT JOIN product_dp_dianpu AS dianpu
                ON fenxi.dianpu = dianpu.dianpu_mingcheng
            WHERE fenxi.riqi >= %s
              AND fenxi.riqi <= %s
              AND dianpu.qudao IN ({literals})
            GROUP BY dianpu.qudao
            ORDER BY FIELD(dianpu.qudao, {literals})
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(
            sql, [start_date.isoformat(), end_date.isoformat()]
        )

    @classmethod
    async def aggregate_mubiao_by_qudao(cls, yuefen: int) -> List[dict]:
        """目标侧：渠道 -> 热销款目标之和（按商品表过滤销售属性=热销款）。"""
        literals = cls._qudao_literals()
        sql = f"""
            SELECT
                mubiao.qudao AS qudao,
                SUM(mubiao.mubiao) AS resao_mubiao
            FROM product_dp_mubiao AS mubiao
            LEFT JOIN product_dp_shangpin AS sp
                ON mubiao.shangpin_bianma = sp.shangpin_bianma
            WHERE mubiao.yuefen = %s
              AND sp.xiaoshou_shuxing = '热销款'
              AND mubiao.qudao IN ({literals})
            GROUP BY mubiao.qudao
            ORDER BY FIELD(mubiao.qudao, {literals})
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(sql, [yuefen])

    @classmethod
    async def aggregate_zhutui_mubiao_by_qudao(cls, yuefen: int) -> List[dict]:
        """目标侧：渠道 -> 主推款目标之和（is_zhutui = 1）。"""
        literals = cls._qudao_literals()
        sql = f"""
            SELECT
                mubiao.qudao AS qudao,
                SUM(mubiao.mubiao) AS zhutui_mubiao
            FROM product_dp_mubiao AS mubiao
            WHERE mubiao.yuefen = %s
              AND mubiao.is_zhutui = 1
              AND mubiao.qudao IN ({literals})
            GROUP BY mubiao.qudao
            ORDER BY FIELD(mubiao.qudao, {literals})
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(sql, [yuefen])

    @classmethod
    async def aggregate_zhutui_shixiao_by_qudao(
        cls, start_date, end_date
    ) -> List[dict]:
        """销售侧：渠道 -> 主推款实销（实发-实退，按月份与渠道匹配目标表）。"""
        literals = cls._qudao_literals()
        start = start_date.isoformat()
        end = end_date.isoformat()
        sql = f"""
            SELECT
                dianpu.qudao AS qudao,
                SUM(COALESCE(fenxi.shifa_shuliang, 0)
                    - COALESCE(fenxi.dangqi_shitui_shuliang, 0)) AS zhutui_shixiao
            FROM product_dp_xsztfx AS fenxi
            INNER JOIN product_dp_dianpu AS dianpu
                ON fenxi.dianpu = dianpu.dianpu_mingcheng
            INNER JOIN product_dp_mubiao AS mubiao
                ON mubiao.shangpin_bianma = fenxi.shangpin_bianma
               AND mubiao.qudao = dianpu.qudao
               AND mubiao.yuefen = MONTH(%s)
               AND mubiao.is_zhutui = 1
            WHERE fenxi.riqi >= %s
              AND fenxi.riqi <= %s
              AND dianpu.qudao IN ({literals})
            GROUP BY dianpu.qudao
            ORDER BY FIELD(dianpu.qudao, {literals})
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(sql, [start, start, end])


class BaobiaoXlChurukuRepository:
    """销量-出入库报表数据访问层（销售聚合 + 库存时点/流量聚合）。"""

    XSSX_ORDER = ("常销款", "平销款", "清仓款", "热销款", "新款")

    @classmethod
    def _xssx_literals(cls) -> str:
        return ", ".join(f"'{x}'" for x in cls.XSSX_ORDER)

    @staticmethod
    def _to_date_str(value) -> str:
        """MySQL DATE 可能返回 date 对象或字符串，统一成 YYYY-MM-DD。"""
        if value is None:
            return ""
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return str(value)

    @classmethod
    async def aggregate_sales_by_xssx(cls, start_date, end_date) -> List[dict]:
        """销售侧：按销售属性聚合实发-实退。"""
        literals = cls._xssx_literals()
        sql = f"""
            SELECT
                sp.xiaoshou_shuxing AS xiaoshou_shuxing,
                SUM(COALESCE(fenxi.shifa_shuliang, 0)
                    - COALESCE(fenxi.dangqi_shitui_shuliang, 0)) AS shifa_jian_shitui
            FROM product_dp_xsztfx AS fenxi
            LEFT JOIN product_dp_shangpin AS sp
                ON fenxi.shangpin_bianma = sp.shangpin_bianma
            WHERE fenxi.riqi >= %s
              AND fenxi.riqi <= %s
              AND sp.xiaoshou_shuxing IN ({literals})
            GROUP BY sp.xiaoshou_shuxing
            ORDER BY FIELD(sp.xiaoshou_shuxing, {literals})
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(
            sql, [start_date.isoformat(), end_date.isoformat()]
        )

    @classmethod
    async def _get_snapshot_date(cls, bound_date) -> str:
        """取 <= 指定日期的最近一个有库存快照的日期。"""
        conn = Tortoise.get_connection("product_dp")
        rows = await conn.execute_query_dict(
            """
            SELECT MAX(riqi) AS riqi
            FROM product_dp_jxcbb
            WHERE riqi <= %s
            """,
            [bound_date.isoformat()],
        )
        return cls._to_date_str(rows[0].get("riqi") if rows else None)

    @classmethod
    async def aggregate_kucun_by_xssx(cls, start_date, end_date) -> List[dict]:
        """期初/期末时点快照 + 区间累计流量，按销售属性聚合。"""
        qichu_riqi = await cls._get_snapshot_date(start_date)
        qimo_riqi = await cls._get_snapshot_date(end_date)
        literals = cls._xssx_literals()
        start = start_date.isoformat()
        end = end_date.isoformat()
        # 9 个占位符顺序：期初日、期末日、采购(起止)、调拨入(起止)、调拨出(起止)、期末日
        sql = f"""
            SELECT
                sp.xiaoshou_shuxing AS xiaoshou_shuxing,
                SUM(CASE WHEN m.riqi = %s
                    THEN m.qichu_shuliang ELSE 0 END) AS qichu_shuliang,
                SUM(CASE WHEN m.riqi = %s
                    THEN m.qimo_shuliang ELSE 0 END) AS qimo_shuliang,
                SUM(CASE WHEN m.riqi BETWEEN %s AND %s
                    THEN m.caigou_jincang ELSE 0 END) AS caigou_jincang,
                SUM(CASE WHEN m.riqi BETWEEN %s AND %s
                    THEN m.diaobo_ru ELSE 0 END) AS diaobo_ru,
                SUM(CASE WHEN m.riqi BETWEEN %s AND %s
                    THEN m.diaobo_chu ELSE 0 END) AS diaobo_chu
            FROM product_dp_jxcbb AS m
            LEFT JOIN product_dp_shangpin AS sp
                ON m.shangpin_bianma = sp.shangpin_bianma
            WHERE m.riqi <= %s
              AND sp.xiaoshou_shuxing IN ({literals})
            GROUP BY sp.xiaoshou_shuxing
            ORDER BY FIELD(sp.xiaoshou_shuxing, {literals})
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(
            sql,
            [
                qichu_riqi,
                qimo_riqi,
                start,
                end,
                start,
                end,
                start,
                end,
                qimo_riqi,
            ],
        )


class BaobiaoXkKxRepository:
    """新款明细报表数据访问层：采购 / 库存 / 销售三个来源的聚合查询。"""

    @classmethod
    async def aggregate_xinkuan(cls) -> List[dict]:
        """采购侧：新款商品的款号/板号、首单数量、下单合计、已入库数量。"""
        sql = """
            SELECT
                sp.shangpin_bianma AS shangpin_bianma,
                sp.duiying_kuanhao AS duiying_kuanhao,
                sp.duiying_banhao AS duiying_banhao,
                SUM(cg.shuliang) AS shuliang,
                SUM(cg.yiruku_shuliang) AS yiruku_shuliang,
                (
                    SELECT cd.shuliang
                    FROM product_dp_cgd AS cd
                    WHERE cd.shangpin_bianma = sp.shangpin_bianma
                    ORDER BY cd.caigou_riqi ASC, cd.id ASC
                    LIMIT 1
                ) AS shoudan_shuliang
            FROM product_dp_cgd AS cg
            LEFT JOIN product_dp_shangpin AS sp
                ON cg.shangpin_bianma = sp.shangpin_bianma
            WHERE sp.xiaoshou_shuxing = '新款'
            GROUP BY
                sp.shangpin_bianma,
                sp.duiying_kuanhao,
                sp.duiying_banhao
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(sql)

    @classmethod
    async def aggregate_kucun(cls, end_date) -> List[dict]:
        """库存侧：截至 end_date 的近7/15/30日净实发、库存、在途、成本价。"""
        sql = """
            SELECT
                k.shangpin_bianma AS shangpin_bianma,
                SUM(k.jin7ri_shifa) - SUM(k.jin7ri_shitui)
                    AS jin7ri_shifa_jian_shitui,
                SUM(k.jin15ri_shifa) - SUM(k.jin15ri_shitui)
                    AS jin15ri_shifa_jian_shitui,
                SUM(k.zhucang_fencang_shiji_kucun) AS zhucang_fencang_shiji_kucun,
                SUM(k.caigou_zaitou) AS caigou_zaitou,
                SUM(k.jin30ri_shifa) - SUM(k.jin30ri_shitui)
                    AS jin30ri_shifa_jian_shitui,
                SUM(k.chengbenjia) AS chengbenjia
            FROM product_dp_spkcfx AS k
            LEFT JOIN product_dp_shangpin AS sp
                ON k.shangpin_bianma = sp.shangpin_bianma
            WHERE sp.xiaoshou_shuxing = '新款'
              AND k.riqi = %s
            GROUP BY k.shangpin_bianma
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(sql, [end_date.isoformat()])

    @classmethod
    async def aggregate_xiaoshou(cls, start_date, end_date) -> List[dict]:
        """销售侧：区间内净实发、实发/实退、分渠道与分 B/C 端。"""
        sql = """
            WITH j AS (
                SELECT
                    f.shangpin_bianma,
                    f.shifa_shuliang,
                    f.dangqi_shitui_shuliang,
                    d.qudao,
                    d.bc_duan,
                    COALESCE(f.shifa_shuliang, 0)
                        - COALESCE(f.dangqi_shitui_shuliang, 0) AS jing
                FROM product_dp_xsztfx AS f
                LEFT JOIN product_dp_shangpin AS sp
                    ON f.shangpin_bianma = sp.shangpin_bianma
                LEFT JOIN product_dp_dianpu AS d
                    ON f.dianpu = d.dianpu_mingcheng
                WHERE sp.xiaoshou_shuxing = '新款'
                  AND f.riqi >= %s
                  AND f.riqi <= %s
            )
            SELECT
                shangpin_bianma,
                SUM(shifa_shuliang) AS shifa_shuliang,
                SUM(jing) AS shifa_jian_shitui,
                SUM(dangqi_shitui_shuliang) AS dangqi_shitui_shuliang,
                SUM(CASE WHEN qudao = '新媒体' THEN jing ELSE 0 END)
                    AS xinmeiti_shifa_jian_shitui,
                SUM(CASE WHEN qudao = '天猫' THEN jing ELSE 0 END)
                    AS tianmao_shifa_jian_shitui,
                SUM(CASE WHEN qudao = '拼多多' THEN jing ELSE 0 END)
                    AS pinduoduo_shifa_jian_shitui,
                SUM(CASE WHEN qudao = '京东' THEN jing ELSE 0 END)
                    AS jingdong_shifa_jian_shitui,
                SUM(CASE WHEN bc_duan = 'B端' THEN jing ELSE 0 END)
                    AS b_duan_shifa_jian_shitui,
                SUM(CASE WHEN bc_duan = 'C端' THEN jing ELSE 0 END)
                    AS c_duan_shifa_jian_shitui
            FROM j
            GROUP BY shangpin_bianma
        """
        conn = Tortoise.get_connection("product_dp")
        return await conn.execute_query_dict(
            sql, [start_date.isoformat(), end_date.isoformat()]
        )
