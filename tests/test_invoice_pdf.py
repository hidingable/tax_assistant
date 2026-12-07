"""电子税务局 PDF 版式发票解析测试（v1.59）。"""

from __future__ import annotations

from ingest.invoice_parser import _extract_pdf_fields


def test_layout_pdf_fields_with_labels_separated():
    text = """电子发票（增值税专用发票） 发票号码：
开票日期：
购
买
方
信
息 统一社会信用代码/纳税人识别号：
销
售
方
信
息 统一社会信用代码/纳税人识别号：
名称： 名称：
项目名称 规格型号 单 位 数 量 单 价 金 额 税率/征收率 税 额
合 计
价税合计（大写） （小写）
备
注
开票人：
26532000002150445391
2026年12月07日
湖南省烟草公司郴州市公司
914310001877608186
昆明霖尚科技有限公司
91530111316372134F
¥44554.46 ¥445.54
肆万伍仟圆整 ¥45000.00
沙能智
沙能智
*计算机网络设备*定级设
备租赁
450 1%台 44554.46 445.5444554.45544554461
收款人:李小红;    复核人:赵仙书
"""
    fields = _extract_pdf_fields(text)
    assert fields["invoice_no"] == "26532000002150445391"
    assert fields["seller"] == "昆明霖尚科技有限公司"
    assert fields["buyer"] == "湖南省烟草公司郴州市公司"
    assert fields["total_inclusive"] == "45000.00"
    assert fields["amount_exclusive"] == "44554.46"
    assert fields["tax_amount"] == "445.54"
