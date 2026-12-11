# _*_ coding : UTF-8 _*_
# @File : model.py
# @Comment : 商品部工作台数据模型（映射已存在的三张基础表）
from tortoise import fields, models


class ProductDpShangpin(models.Model):
    """商品信息表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    shangpin_bianma = fields.CharField(
        max_length=100, null=True, description="商品编码", source_field="shangpin_bianma"
    )
    kuanshi_bianma = fields.CharField(
        max_length=100, null=True, description="款式编码", source_field="kuanshi_bianma"
    )
    yanse = fields.CharField(
        max_length=50, null=True, description="颜色", source_field="yanse"
    )
    xiaoshou_shuxing = fields.CharField(
        max_length=100, null=True, description="销售属性", source_field="xiaoshou_shuxing"
    )
    duiying_kuanhao = fields.CharField(
        max_length=100, null=True, description="对应款号", source_field="duiying_kuanhao"
    )
    duiying_banhao = fields.CharField(
        max_length=100, null=True, description="对应板号", source_field="duiying_banhao"
    )
    pinlei_fengge = fields.CharField(
        max_length=100, null=True, description="品类风格", source_field="pinlei_fengge"
    )
    daxiao_hao = fields.CharField(
        max_length=50, null=True, description="大小号", source_field="daxiao_hao"
    )
    biaoji = fields.CharField(
        max_length=50, null=True, description="标记", source_field="biaoji"
    )

    class Meta:
        app = "product_dp"
        table = "product_dp_shangpin"
        table_description = "商品信息表"
        ordering = ["id"]


class ProductDpDianpu(models.Model):
    """店铺信息表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    dianpu_mingcheng = fields.CharField(
        max_length=100, description="店铺名称", source_field="dianpu_mingcheng"
    )
    qudao = fields.CharField(
        max_length=50, null=True, description="渠道", source_field="qudao"
    )
    bc_duan = fields.CharField(
        max_length=20, null=True, description="B/C端", source_field="bc_duan"
    )
    xianshang_xianxia_leixing = fields.CharField(
        max_length=20, null=True, description="线上线下类型",
        source_field="xianshang_xianxia_leixing",
    )

    class Meta:
        app = "product_dp"
        table = "product_dp_dianpu"
        table_description = "店铺信息表"
        ordering = ["id"]


class ProductDpMubiao(models.Model):
    """目标表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    shangpin_bianma = fields.CharField(
        max_length=100, null=True, description="商品编码", source_field="shangpin_bianma"
    )
    yuefen = fields.IntField(null=True, description="月份", source_field="yuefen")
    qudao = fields.CharField(
        max_length=50, null=True, description="渠道", source_field="qudao"
    )
    mubiao = fields.IntField(null=True, description="目标", source_field="mubiao")
    is_zhutui = fields.IntField(
        null=True, description="是否主推", source_field="is_zhutui"
    )

    class Meta:
        app = "product_dp"
        table = "product_dp_mubiao"
        table_description = "目标表"
        ordering = ["id"]


class ProductDpXsztfx(models.Model):
    """销售主题分析表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    shangpin_bianma = fields.CharField(
        max_length=100, null=True, description="商品编码", source_field="shangpin_bianma"
    )
    dianpu = fields.CharField(
        max_length=100, null=True, description="店铺", source_field="dianpu"
    )
    qita_jiage_4 = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="其它价格4",
        source_field="qita_jiage_4",
    )
    huodong_zuidi_xianjia = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="活动最低限价",
        source_field="huodong_zuidi_xianjia",
    )
    jiben_shoujia = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="基本售价",
        source_field="jiben_shoujia",
    )
    shichang_diaopai_jia = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="市场吊牌价",
        source_field="shichang_diaopai_jia",
    )
    xiaoshou_danshu = fields.IntField(
        null=True, description="销售单数", source_field="xiaoshou_danshu"
    )
    xiaoshou_shuliang = fields.IntField(
        null=True, description="销售数量", source_field="xiaoshou_shuliang"
    )
    shifa_danshu = fields.IntField(
        null=True, description="实发单数", source_field="shifa_danshu"
    )
    dangqi_tuihuo_danshu = fields.IntField(
        null=True, description="当期退货单数", source_field="dangqi_tuihuo_danshu"
    )
    shifa_shuliang = fields.IntField(
        null=True, description="实发数量", source_field="shifa_shuliang"
    )
    shifa_jine = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="实发金额",
        source_field="shifa_jine",
    )
    xiaoshou_jine = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="销售金额",
        source_field="xiaoshou_jine",
    )
    dangqi_tuihuo_shuliang = fields.IntField(
        null=True, description="当期退货数量", source_field="dangqi_tuihuo_shuliang"
    )
    dangqi_shitui_shuliang = fields.IntField(
        null=True, description="当期实退数量", source_field="dangqi_shitui_shuliang"
    )
    dangqi_tuihuo_jine = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="当期退货金额",
        source_field="dangqi_tuihuo_jine",
    )
    dangqi_shitui_jine = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="当期实退金额",
        source_field="dangqi_shitui_jine",
    )
    yifu_jine = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="已付金额",
        source_field="yifu_jine",
    )
    youhui_jine = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="优惠金额",
        source_field="youhui_jine",
    )
    yunfei_shouru = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="运费收入",
        source_field="yunfei_shouru",
    )
    riqi = fields.DateField(null=True, description="日期", source_field="riqi")

    class Meta:
        app = "product_dp"
        table = "product_dp_xsztfx"
        table_description = "销售主题分析表"
        ordering = ["id"]


class ProductDpSpkcfx(models.Model):
    """商品库存分析表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    shangpin_bianma = fields.CharField(
        max_length=100, null=True, description="商品编码", source_field="shangpin_bianma"
    )
    jin3ri_shifa = fields.IntField(null=True, description="近3日实发", source_field="jin3ri_shifa")
    jin3ri_shitui = fields.IntField(null=True, description="近3日实退", source_field="jin3ri_shitui")
    jin7ri_shifa = fields.IntField(null=True, description="近7日实发", source_field="jin7ri_shifa")
    jin7ri_shitui = fields.IntField(null=True, description="近7日实退", source_field="jin7ri_shitui")
    jin15ri_shifa = fields.IntField(null=True, description="近15日实发", source_field="jin15ri_shifa")
    jin15ri_shitui = fields.IntField(null=True, description="近15日实退", source_field="jin15ri_shitui")
    jin30ri_shifa = fields.IntField(null=True, description="近30日实发", source_field="jin30ri_shifa")
    jin30ri_shitui = fields.IntField(null=True, description="近30日实退", source_field="jin30ri_shitui")
    jin60ri_shifa = fields.IntField(null=True, description="近60日实发", source_field="jin60ri_shifa")
    jin60ri_shitui = fields.IntField(null=True, description="近60日实退", source_field="jin60ri_shitui")
    keyong_shu = fields.IntField(null=True, description="可用数", source_field="keyong_shu")
    caigou_zaitou = fields.IntField(null=True, description="采购在途", source_field="caigou_zaitou")
    dingdan_zhanyou_shu = fields.IntField(
        null=True, description="订单占有数", source_field="dingdan_zhanyou_shu"
    )
    zhucang_fencang_shiji_kucun = fields.IntField(
        null=True, description="主仓/分仓实际库存", source_field="zhucang_fencang_shiji_kucun"
    )
    riqi = fields.DateField(null=True, description="日期", source_field="riqi")
    chengbenjia = fields.DecimalField(
        max_digits=12, decimal_places=2, null=True, description="成本价",
        source_field="chengbenjia",
    )

    class Meta:
        app = "product_dp"
        table = "product_dp_spkcfx"
        table_description = "商品库存分析表"
        ordering = ["id"]


class ProductDpJxcbb(models.Model):
    """出入库明细表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    shangpin_bianma = fields.CharField(
        max_length=100, null=True, description="商品编码", source_field="shangpin_bianma"
    )
    churuku = fields.CharField(max_length=20, null=True, description="出入库", source_field="churuku")
    qichu_shuliang = fields.IntField(null=True, description="期初数量", source_field="qichu_shuliang")
    jiagong_jincang = fields.IntField(null=True, description="加工进仓", source_field="jiagong_jincang")
    caigou_tuihuo = fields.IntField(null=True, description="采购退货", source_field="caigou_tuihuo")
    caigou_jincang = fields.IntField(null=True, description="采购进仓", source_field="caigou_jincang")
    qita_jincang = fields.IntField(null=True, description="其它进仓", source_field="qita_jincang")
    qita_tuihuo = fields.IntField(null=True, description="其它退货", source_field="qita_tuihuo")
    xiaoshou_chucang = fields.IntField(null=True, description="销售出仓", source_field="xiaoshou_chucang")
    pandian = fields.IntField(null=True, description="盘点", source_field="pandian")
    jiagong_chucang = fields.IntField(null=True, description="加工出仓", source_field="jiagong_chucang")
    diaobo_chu = fields.IntField(null=True, description="调拨出", source_field="diaobo_chu")
    xiaoshou_tuihuo = fields.IntField(null=True, description="销售退货", source_field="xiaoshou_tuihuo")
    diaobo_ru = fields.IntField(null=True, description="调拨入", source_field="diaobo_ru")
    qichu = fields.IntField(null=True, description="期初", source_field="qichu")
    qita_chuku = fields.IntField(null=True, description="其它出库", source_field="qita_chuku")
    qimo_shuliang = fields.IntField(null=True, description="期末数量", source_field="qimo_shuliang")
    kucun_zhuanzhou_tianshu = fields.IntField(
        null=True, description="库存周转天数", source_field="kucun_zhuanzhou_tianshu"
    )
    riqi = fields.DateField(null=True, description="日期", source_field="riqi")

    class Meta:
        app = "product_dp"
        table = "product_dp_jxcbb"
        table_description = "出入库明细表"
        ordering = ["id"]


class ProductDpCgd(models.Model):
    """采购单表"""

    id = fields.IntField(pk=True, description="主键", source_field="id")
    shangpin_bianma = fields.CharField(
        max_length=100, null=True, description="商品编码", source_field="shangpin_bianma"
    )
    caigou_danhao = fields.CharField(
        max_length=100, null=True, description="采购单号", source_field="caigou_danhao"
    )
    caigou_riqi = fields.DateField(null=True, description="采购日期", source_field="caigou_riqi")
    shuliang = fields.IntField(null=True, description="数量", source_field="shuliang")
    yiruku_shuliang = fields.IntField(
        null=True, description="已入库数量", source_field="yiruku_shuliang"
    )

    class Meta:
        app = "product_dp"
        table = "product_dp_cgd"
        table_description = "采购单表"
        ordering = ["id"]
