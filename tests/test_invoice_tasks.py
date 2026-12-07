"""发票待办：直接入账与忽略状态测试（v1.41）。"""

from __future__ import annotations

from ingest import invoice_tasks, matcher
from ledger import store


def test_post_invoice_direct_income():
    invoice = store.table("invoices").append({
        "invoice_no": "TASKPOST001", "invoice_date": "2026-05-01", "direction": "销项",
        "seller": "本公司", "buyer": "客户A", "total_inclusive": 500, "invoice_type": "普票", "status": "待匹配",
    })
    result = matcher.post_invoice_direct(str(invoice["id"]))
    assert result["ok"] is True
    assert result["ledger"]["kind"] == "收入"
    assert store.table("invoices").get(str(invoice["id"]))["status"] == "已入账"
    assert any(row.get("invoice_no") == "TASKPOST001" for row in store.table("income").read())


def test_ignore_and_restore():
    invoice_tasks.ignore("INV|TEST", note="冲突")
    assert "INV|TEST" in invoice_tasks.ignored_keys()
    invoice_tasks.restore("INV|TEST")
    assert "INV|TEST" not in invoice_tasks.ignored_keys()


def test_direct_post_unpaid_uses_receivable_and_paid_uses_bank():
    from ledger import store

    invoice = store.table("invoices").append({
        "invoice_no": "TASKSETTLE001", "invoice_date": "2026-06-01", "direction": "销项",
        "seller": "本公司", "buyer": "客户", "total_inclusive": 1000, "status": "待匹配",
    })
    result = matcher.post_invoice_direct(str(invoice["id"]), settlement="unpaid")
    entry_no = result["journal"]["entry_no"]
    lines = [line for line in store.table("journal_lines").read() if line.get("entry_no") == entry_no]
    assert any("应收账款" in str(line.get("account")) and line.get("direction") == "借" for line in lines)

    invoice2 = store.table("invoices").append({
        "invoice_no": "TASKSETTLE002", "invoice_date": "2026-06-01", "direction": "销项",
        "seller": "本公司", "buyer": "客户", "total_inclusive": 1000, "status": "待匹配",
    })
    result2 = matcher.post_invoice_direct(str(invoice2["id"]), settlement="paid")
    entry_no2 = result2["journal"]["entry_no"]
    lines2 = [line for line in store.table("journal_lines").read() if line.get("entry_no") == entry_no2]
    assert any("银行存款" in str(line.get("account")) and line.get("direction") == "借" for line in lines2)


def test_unpaid_direct_post_creates_open_item_and_settle():
    from ledger import open_items, store

    invoice = store.table("invoices").append({
        "invoice_no": "OPEN001", "invoice_date": "2026-07-01", "direction": "销项",
        "seller": "本公司", "buyer": "赊销客户", "total_inclusive": 5000, "status": "待匹配",
    })
    matcher.post_invoice_direct(str(invoice["id"]), settlement="unpaid")
    items = open_items.list_open_items(kind="应收")
    item = next(row for row in items if row.get("invoice_no") == "OPEN001")
    result = open_items.settle(str(item["id"]), amount=2000, date="2026-07-10", method="bank")
    assert result["item"]["status"] == "部分结清"
    assert result["remaining"] == 3000
    result2 = open_items.settle(str(item["id"]), amount=3000, date="2026-07-20", method="bank")
    assert result2["item"]["status"] == "已结清"
