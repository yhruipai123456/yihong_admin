# _*_ coding : UTF-8 _*_
# @File : schema.py
# @Comment : 商品部工作台参数与响应模型
from datetime import date
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ShangpinParams(BaseModel):
    """商品新增/修改参数"""

    model_config = ConfigDict()

    shangpin_bianma: Optional[str] = Field(default=None, max_length=100, description="商品编码")
    kuanshi_bianma: Optional[str] = Field(default=None, max_length=100, description="款式编码")
    yanse: Optional[str] = Field(default=None, max_length=50, description="颜色")
    xiaoshou_shuxing: Optional[str] = Field(default=None, max_length=100, description="销售属性")
    duiying_kuanhao: Optional[str] = Field(default=None, max_length=100, description="对应款号")
    duiying_banhao: Optional[str] = Field(default=None, max_length=100, description="对应板号")
    pinlei_fengge: Optional[str] = Field(default=None, max_length=100, description="品类风格")
    daxiao_hao: Optional[str] = Field(default=None, max_length=50, description="大小号")
    biaoji: Optional[str] = Field(default=None, max_length=50, description="标记")


class ShangpinInfo(BaseModel):
    """商品信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    shangpin_bianma: Optional[str] = Field(default=None, description="商品编码")
    kuanshi_bianma: Optional[str] = Field(default=None, description="款式编码")
    yanse: Optional[str] = Field(default=None, description="颜色")
    xiaoshou_shuxing: Optional[str] = Field(default=None, description="销售属性")
    duiying_kuanhao: Optional[str] = Field(default=None, description="对应款号")
    duiying_banhao: Optional[str] = Field(default=None, description="对应板号")
    pinlei_fengge: Optional[str] = Field(default=None, description="品类风格")
    daxiao_hao: Optional[str] = Field(default=None, description="大小号")
    biaoji: Optional[str] = Field(default=None, description="标记")


class DianpuParams(BaseModel):
    """店铺新增/修改参数"""

    model_config = ConfigDict()

    dianpu_mingcheng: Optional[str] = Field(default=None, max_length=100, description="店铺名称")
    qudao: Optional[str] = Field(default=None, max_length=50, description="渠道")
    bc_duan: Optional[str] = Field(default=None, max_length=20, description="B/C端")
    xianshang_xianxia_leixing: Optional[str] = Field(
        default=None, max_length=20, description="线上线下类型"
    )


class DianpuInfo(BaseModel):
    """店铺信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    dianpu_mingcheng: Optional[str] = Field(default=None, description="店铺名称")
    qudao: Optional[str] = Field(default=None, description="渠道")
    bc_duan: Optional[str] = Field(default=None, description="B/C端")
    xianshang_xianxia_leixing: Optional[str] = Field(default=None, description="线上线下类型")


class MubiaoParams(BaseModel):
    """目标新增/修改参数"""

    model_config = ConfigDict()

    shangpin_bianma: Optional[str] = Field(default=None, max_length=100, description="商品编码")
    yuefen: Optional[int] = Field(default=None, description="月份")
    qudao: Optional[str] = Field(default=None, max_length=50, description="渠道")
    mubiao: Optional[int] = Field(default=None, description="目标")
    is_zhutui: Optional[int] = Field(default=None, description="是否主推")


class MubiaoInfo(BaseModel):
    """目标信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    shangpin_bianma: Optional[str] = Field(default=None, description="商品编码")
    yuefen: Optional[int] = Field(default=None, description="月份")
    qudao: Optional[str] = Field(default=None, description="渠道")
    mubiao: Optional[int] = Field(default=None, description="目标")
    is_zhutui: Optional[int] = Field(default=None, description="是否主推")


class XsztfxParams(BaseModel):
    """销售主题分析新增/修改参数"""

    model_config = ConfigDict()

    shangpin_bianma: Optional[str] = Field(default=None, max_length=100, description="商品编码")
    dianpu: Optional[str] = Field(default=None, max_length=100, description="店铺")
    qita_jiage_4: Optional[Decimal] = Field(default=None, description="其它价格4")
    huodong_zuidi_xianjia: Optional[Decimal] = Field(default=None, description="活动最低限价")
    jiben_shoujia: Optional[Decimal] = Field(default=None, description="基本售价")
    shichang_diaopai_jia: Optional[Decimal] = Field(default=None, description="市场吊牌价")
    xiaoshou_danshu: Optional[int] = Field(default=None, description="销售单数")
    xiaoshou_shuliang: Optional[int] = Field(default=None, description="销售数量")
    shifa_danshu: Optional[int] = Field(default=None, description="实发单数")
    dangqi_tuihuo_danshu: Optional[int] = Field(default=None, description="当期退货单数")
    shifa_shuliang: Optional[int] = Field(default=None, description="实发数量")
    shifa_jine: Optional[Decimal] = Field(default=None, description="实发金额")
    xiaoshou_jine: Optional[Decimal] = Field(default=None, description="销售金额")
    dangqi_tuihuo_shuliang: Optional[int] = Field(default=None, description="当期退货数量")
    dangqi_shitui_shuliang: Optional[int] = Field(default=None, description="当期实退数量")
    dangqi_tuihuo_jine: Optional[Decimal] = Field(default=None, description="当期退货金额")
    dangqi_shitui_jine: Optional[Decimal] = Field(default=None, description="当期实退金额")
    yifu_jine: Optional[Decimal] = Field(default=None, description="已付金额")
    youhui_jine: Optional[Decimal] = Field(default=None, description="优惠金额")
    yunfei_shouru: Optional[Decimal] = Field(default=None, description="运费收入")
    riqi: Optional[date] = Field(default=None, description="日期")


class XsztfxInfo(BaseModel):
    """销售主题分析信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    shangpin_bianma: Optional[str] = Field(default=None, description="商品编码")
    dianpu: Optional[str] = Field(default=None, description="店铺")
    qita_jiage_4: Optional[Decimal] = Field(default=None, description="其它价格4")
    huodong_zuidi_xianjia: Optional[Decimal] = Field(default=None, description="活动最低限价")
    jiben_shoujia: Optional[Decimal] = Field(default=None, description="基本售价")
    shichang_diaopai_jia: Optional[Decimal] = Field(default=None, description="市场吊牌价")
    xiaoshou_danshu: Optional[int] = Field(default=None, description="销售单数")
    xiaoshou_shuliang: Optional[int] = Field(default=None, description="销售数量")
    shifa_danshu: Optional[int] = Field(default=None, description="实发单数")
    dangqi_tuihuo_danshu: Optional[int] = Field(default=None, description="当期退货单数")
    shifa_shuliang: Optional[int] = Field(default=None, description="实发数量")
    shifa_jine: Optional[Decimal] = Field(default=None, description="实发金额")
    xiaoshou_jine: Optional[Decimal] = Field(default=None, description="销售金额")
    dangqi_tuihuo_shuliang: Optional[int] = Field(default=None, description="当期退货数量")
    dangqi_shitui_shuliang: Optional[int] = Field(default=None, description="当期实退数量")
    dangqi_tuihuo_jine: Optional[Decimal] = Field(default=None, description="当期退货金额")
    dangqi_shitui_jine: Optional[Decimal] = Field(default=None, description="当期实退金额")
    yifu_jine: Optional[Decimal] = Field(default=None, description="已付金额")
    youhui_jine: Optional[Decimal] = Field(default=None, description="优惠金额")
    yunfei_shouru: Optional[Decimal] = Field(default=None, description="运费收入")
    riqi: Optional[date] = Field(default=None, description="日期")


class SpkcfxParams(BaseModel):
    """商品库存分析新增/修改参数"""

    model_config = ConfigDict()

    shangpin_bianma: Optional[str] = Field(default=None, max_length=100, description="商品编码")
    jin3ri_shifa: Optional[int] = Field(default=None, description="近3日实发")
    jin3ri_shitui: Optional[int] = Field(default=None, description="近3日实退")
    jin7ri_shifa: Optional[int] = Field(default=None, description="近7日实发")
    jin7ri_shitui: Optional[int] = Field(default=None, description="近7日实退")
    jin15ri_shifa: Optional[int] = Field(default=None, description="近15日实发")
    jin15ri_shitui: Optional[int] = Field(default=None, description="近15日实退")
    jin30ri_shifa: Optional[int] = Field(default=None, description="近30日实发")
    jin30ri_shitui: Optional[int] = Field(default=None, description="近30日实退")
    jin60ri_shifa: Optional[int] = Field(default=None, description="近60日实发")
    jin60ri_shitui: Optional[int] = Field(default=None, description="近60日实退")
    keyong_shu: Optional[int] = Field(default=None, description="可用数")
    caigou_zaitou: Optional[int] = Field(default=None, description="采购在途")
    dingdan_zhanyou_shu: Optional[int] = Field(default=None, description="订单占有数")
    zhucang_fencang_shiji_kucun: Optional[int] = Field(default=None, description="主仓/分仓实际库存")
    riqi: Optional[date] = Field(default=None, description="日期")
    chengbenjia: Optional[Decimal] = Field(default=None, description="成本价")


class SpkcfxInfo(BaseModel):
    """商品库存分析信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    shangpin_bianma: Optional[str] = Field(default=None, description="商品编码")
    jin3ri_shifa: Optional[int] = Field(default=None, description="近3日实发")
    jin3ri_shitui: Optional[int] = Field(default=None, description="近3日实退")
    jin7ri_shifa: Optional[int] = Field(default=None, description="近7日实发")
    jin7ri_shitui: Optional[int] = Field(default=None, description="近7日实退")
    jin15ri_shifa: Optional[int] = Field(default=None, description="近15日实发")
    jin15ri_shitui: Optional[int] = Field(default=None, description="近15日实退")
    jin30ri_shifa: Optional[int] = Field(default=None, description="近30日实发")
    jin30ri_shitui: Optional[int] = Field(default=None, description="近30日实退")
    jin60ri_shifa: Optional[int] = Field(default=None, description="近60日实发")
    jin60ri_shitui: Optional[int] = Field(default=None, description="近60日实退")
    keyong_shu: Optional[int] = Field(default=None, description="可用数")
    caigou_zaitou: Optional[int] = Field(default=None, description="采购在途")
    dingdan_zhanyou_shu: Optional[int] = Field(default=None, description="订单占有数")
    zhucang_fencang_shiji_kucun: Optional[int] = Field(default=None, description="主仓/分仓实际库存")
    riqi: Optional[date] = Field(default=None, description="日期")
    chengbenjia: Optional[Decimal] = Field(default=None, description="成本价")


class JxcbbParams(BaseModel):
    """出入库明细新增/修改参数"""

    model_config = ConfigDict()

    shangpin_bianma: Optional[str] = Field(default=None, max_length=100, description="商品编码")
    churuku: Optional[str] = Field(default=None, max_length=20, description="出入库")
    qichu_shuliang: Optional[int] = Field(default=None, description="期初数量")
    jiagong_jincang: Optional[int] = Field(default=None, description="加工进仓")
    caigou_tuihuo: Optional[int] = Field(default=None, description="采购退货")
    caigou_jincang: Optional[int] = Field(default=None, description="采购进仓")
    qita_jincang: Optional[int] = Field(default=None, description="其它进仓")
    qita_tuihuo: Optional[int] = Field(default=None, description="其它退货")
    xiaoshou_chucang: Optional[int] = Field(default=None, description="销售出仓")
    pandian: Optional[int] = Field(default=None, description="盘点")
    jiagong_chucang: Optional[int] = Field(default=None, description="加工出仓")
    diaobo_chu: Optional[int] = Field(default=None, description="调拨出")
    xiaoshou_tuihuo: Optional[int] = Field(default=None, description="销售退货")
    diaobo_ru: Optional[int] = Field(default=None, description="调拨入")
    qichu: Optional[int] = Field(default=None, description="期初")
    qita_chuku: Optional[int] = Field(default=None, description="其它出库")
    qimo_shuliang: Optional[int] = Field(default=None, description="期末数量")
    kucun_zhuanzhou_tianshu: Optional[int] = Field(default=None, description="库存周转天数")
    riqi: Optional[date] = Field(default=None, description="日期")


class JxcbbInfo(BaseModel):
    """出入库明细信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    shangpin_bianma: Optional[str] = Field(default=None, description="商品编码")
    churuku: Optional[str] = Field(default=None, description="出入库")
    qichu_shuliang: Optional[int] = Field(default=None, description="期初数量")
    jiagong_jincang: Optional[int] = Field(default=None, description="加工进仓")
    caigou_tuihuo: Optional[int] = Field(default=None, description="采购退货")
    caigou_jincang: Optional[int] = Field(default=None, description="采购进仓")
    qita_jincang: Optional[int] = Field(default=None, description="其它进仓")
    qita_tuihuo: Optional[int] = Field(default=None, description="其它退货")
    xiaoshou_chucang: Optional[int] = Field(default=None, description="销售出仓")
    pandian: Optional[int] = Field(default=None, description="盘点")
    jiagong_chucang: Optional[int] = Field(default=None, description="加工出仓")
    diaobo_chu: Optional[int] = Field(default=None, description="调拨出")
    xiaoshou_tuihuo: Optional[int] = Field(default=None, description="销售退货")
    diaobo_ru: Optional[int] = Field(default=None, description="调拨入")
    qichu: Optional[int] = Field(default=None, description="期初")
    qita_chuku: Optional[int] = Field(default=None, description="其它出库")
    qimo_shuliang: Optional[int] = Field(default=None, description="期末数量")
    kucun_zhuanzhou_tianshu: Optional[int] = Field(default=None, description="库存周转天数")
    riqi: Optional[date] = Field(default=None, description="日期")


class CgdParams(BaseModel):
    """采购单新增/修改参数"""

    model_config = ConfigDict()

    shangpin_bianma: Optional[str] = Field(default=None, max_length=100, description="商品编码")
    caigou_danhao: Optional[str] = Field(default=None, max_length=100, description="采购单号")
    caigou_riqi: Optional[date] = Field(default=None, description="采购日期")
    shuliang: Optional[int] = Field(default=None, description="数量")
    yiruku_shuliang: Optional[int] = Field(default=None, description="已入库数量")


class CgdInfo(BaseModel):
    """采购单信息"""

    model_config = ConfigDict()

    id: Optional[int] = Field(default=None, description="主键")
    shangpin_bianma: Optional[str] = Field(default=None, description="商品编码")
    caigou_danhao: Optional[str] = Field(default=None, description="采购单号")
    caigou_riqi: Optional[date] = Field(default=None, description="采购日期")
    shuliang: Optional[int] = Field(default=None, description="数量")
    yiruku_shuliang: Optional[int] = Field(default=None, description="已入库数量")


class BaobiaoXlXssxQuery(BaseModel):
    """销量-销售属性报表查询参数"""

    model_config = ConfigDict()

    start_date: date = Field(..., description="开始日期（含）")
    end_date: date = Field(..., description="结束日期（含）")


class BaobiaoXlXssxItem(BaseModel):
    """单个销售属性维度的聚合行"""

    model_config = ConfigDict()

    xiaoshou_shuxing: str = Field(..., description="销售属性")
    shifa_danshu: int = Field(0, description="实发单数（求和）")
    shifa_shuliang: int = Field(0, description="实发数量（求和）")
    dangqi_shitui_shuliang: int = Field(0, description="当期实退数量（求和）")
    shifa_jian_shitui: int = Field(0, description="实发-实退 = 实发数量 - 当期实退数量")
    tuihuo_lv: float = Field(
        0.0, description="退货率 = 当期实退数量 / 实发数量，实发数量为 0 时为 0"
    )
    shifa_jian_shitui_zhanbi: float = Field(
        0.0, description="实发-实退占比 = (实发-实退) / 总计(实发-实退)，总计为 0 时为 0"
    )


class BaobiaoXlXssxResult(BaseModel):
    """销量-销售属性报表响应：明细行 + 总计行"""

    model_config = ConfigDict()

    items: List[BaobiaoXlXssxItem] = Field(default_factory=list, description="各销售属性明细")
    total: Optional[BaobiaoXlXssxItem] = Field(None, description="总计行")


class BaobiaoXlQudaoMubiaoQuery(BaseModel):
    """渠道维度-热销目标报表查询参数"""

    model_config = ConfigDict()

    start_date: date = Field(..., description="开始日期（含）")
    end_date: date = Field(..., description="结束日期（含）")


class BaobiaoXlQudaoMubiaoItem(BaseModel):
    """单个渠道维度的聚合行"""

    model_config = ConfigDict()

    qudao: str = Field(..., description="渠道")
    resao_mubiao: int = Field(0, description="热销目标（起始月该渠道目标之和）")
    resao_shiji: int = Field(0, description="热销实际 = 热销款(实发-实退)之和")
    resao_wanchenglv: float = Field(
        0.0, description="热销完成率 = 热销实际 / 热销目标，目标为 0 时为 0"
    )
    zhutui_mubiao: int = Field(0, description="主推目标 = 起始月 is_zhutui=1 的目标之和")
    zhutui_shixiao: int = Field(0, description="主推款实销 = 主推商品(实发-实退)之和")
    zhutui_wanchenglv: float = Field(
        0.0, description="主推完成率 = 主推款实销 / 主推目标，目标为 0 时为 0"
    )
    qingcang_xiaoliang: int = Field(0, description="清仓销量 = 清仓款(实发-实退)之和")
    xinkuan_xiaoliang: int = Field(0, description="新款销量 = 新款(实发-实退)之和")


class BaobiaoXlQudaoMubiaoResult(BaseModel):
    """渠道维度-热销目标报表响应：各渠道明细行（无总计行）"""

    model_config = ConfigDict()

    items: List[BaobiaoXlQudaoMubiaoItem] = Field(
        default_factory=list, description="各渠道明细"
    )


class BaobiaoXlChurukuQuery(BaseModel):
    """销量-出入库报表查询参数"""

    model_config = ConfigDict()

    start_date: date = Field(..., description="开始日期（含）")
    end_date: date = Field(..., description="结束日期（含）")


class BaobiaoXlChurukuItem(BaseModel):
    """单个销售属性维度的聚合行"""

    model_config = ConfigDict()

    xiaoshou_shuxing: str = Field(..., description="销售属性")
    qichu_shuliang: int = Field(0, description="期初数量（<= 开始日期最近一天的时点快照）")
    qimo_shuliang: int = Field(0, description="期末数量（<= 结束日期最近一天的时点快照）")
    shifa_jian_shitui: int = Field(0, description="实发-实退 = 实发数量 - 当期实退数量")
    caigou_jincang: int = Field(0, description="采购进仓（区间累计）")
    diaobo_ru: int = Field(0, description="调拨入仓（区间累计）")
    diaobo_chu: int = Field(0, description="调拨出仓（区间累计）")
    kucun_zengjia: int = Field(0, description="库存增加 = 期末数量 - 期初数量")
    zengzhang_lv: float = Field(
        0.0, description="增长率 = 库存增加 / 期初数量，期初为 0 时为 0"
    )
    qichu_zhanbi: float = Field(0.0, description="期初库存占比 = 期初数量 / 总计期初数量")
    qimo_zhanbi: float = Field(0.0, description="期末库存占比 = 期末数量 / 总计期末数量")
    shifa_shitui_zhanbi: float = Field(
        0.0, description="实发-实退占比 = 实发-实退 / 总计实发-实退"
    )


class BaobiaoXlChurukuResult(BaseModel):
    """销量-出入库报表响应：明细行 + 总计行"""

    model_config = ConfigDict()

    items: List[BaobiaoXlChurukuItem] = Field(
        default_factory=list, description="各销售属性明细"
    )
    total: Optional[BaobiaoXlChurukuItem] = Field(None, description="总计行")


class BaobiaoXkKxQuery(BaseModel):
    """新款明细报表查询参数"""

    model_config = ConfigDict()

    start_date: date = Field(..., description="开始日期（含）")
    end_date: date = Field(..., description="结束日期（含）")


class BaobiaoXkKxItem(BaseModel):
    """新款明细报表单个 SKU 维度的明细行"""

    model_config = ConfigDict()

    duiying_kuanhao: str = Field("", description="对应款号")
    duiying_banhao: str = Field("", description="对应板号")
    shangpin_bianma: str = Field(..., description="商品编码（SKU）")
    shoudan_shuliang: int = Field(0, description="首单数量（最早采购日期的采购数量）")
    fandan_shuliang: int = Field(0, description="翻单数量 = 下单合计 - 首单数量")
    xiadan_heji: int = Field(0, description="下单合计（采购数量合计）")
    kucun: int = Field(0, description="库存（主仓/分仓实际库存）")
    zaitou: int = Field(0, description="在途（采购在途）")
    kucun_jia_zaitou: int = Field(0, description="库存 + 在途")
    jin7ri_xiaoshou: int = Field(0, description="近7天销售（实发-实退）")
    jin15ri_xiaoshou: int = Field(0, description="近15天销售（实发-实退）")
    zong_shixiao_shuliang: int = Field(0, description="总实销数量（实发-实退）")
    wanchenglv_huihuo: float = Field(
        0.0, description="完成率（回货）= 总实销数量 / 已入库数量，已入库为 0 时为 0"
    )
    wanchenglv_dingdan: float = Field(
        0.0, description="完成率（订单）= 总实销数量 / 下单合计，下单合计为 0 时为 0"
    )
    xinmeiti_shixiao: int = Field(0, description="新媒体实销（实发-实退）")
    tianmao_shixiao: int = Field(0, description="天猫实销（实发-实退）")
    pinduoduo_shixiao: int = Field(0, description="拼多多实销（实发-实退）")
    jingdong_shixiao: int = Field(0, description="京东实销（实发-实退）")
    b_duan_shixiao: int = Field(0, description="B端实销（实发-实退）")
    c_duan_shixiao: int = Field(0, description="C端实销（实发-实退）")
    zong_shifa_shuliang: int = Field(0, description="总实发数量")
    dangqi_shitui_shuliang: int = Field(0, description="当期实退数量")
    tuihuo_lv: float = Field(
        0.0, description="退货率 = 当期实退数量 / 总实发数量，总实发为 0 时为 0"
    )
    jin30ri_kuxiaobi: float = Field(
        0.0, description="近30天库销比 = 库存 / 近30天净实发，净实发为 0 时为 0"
    )
    kucun_chengben: float = Field(0.0, description="库存成本（成本价）")


class BaobiaoXkKxResult(BaseModel):
    """新款明细报表响应：各 SKU 明细行（无总计行）"""

    model_config = ConfigDict()

    items: List[BaobiaoXkKxItem] = Field(default_factory=list, description="SKU 明细")


class BaobiaoBySPUQuery(BaseModel):
    """SPU 维度报表查询参数"""

    model_config = ConfigDict()

    start_date: date = Field(..., description="开始日期（含）")
    end_date: date = Field(..., description="结束日期（含）")
    qudao: Optional[str] = Field(
        default=None, description="渠道（可选，如 天猫；不传则统计全部渠道）"
    )


class BaobiaoBySPUItem(BaseModel):
    """SPU + 渠道维度的聚合行"""

    model_config = ConfigDict()

    spu: str = Field(..., description="SPU（款式编码）")
    qudao: str = Field(..., description="渠道")
    mubiao: int = Field(0, description="目标（起始月该 SPU 该渠道目标之和）")
    xiaoshou_shuliang: int = Field(0, description="销售数量 = 实发 - 当期实退")
    wanchenglv: float = Field(
        0.0, description="完成率 = 销售数量 / 目标，目标为 0 时为 0"
    )


class BaobiaoBySPUResult(BaseModel):
    """SPU 维度报表响应：各 SPU + 渠道明细行（无总计行）"""

    model_config = ConfigDict()

    items: List[BaobiaoBySPUItem] = Field(
        default_factory=list, description="SPU + 渠道明细"
    )
