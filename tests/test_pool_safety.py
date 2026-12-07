"""票据池删除保护/仅忽略测试（v1.62）。"""

from __future__ import annotations

from ledger import store
from ui.components import ingest_api as IA


def test_delete_posted_row_is_rejected():
    row = store.table("invoices").append({"invoice_no": "SAFE001", "status": "已入账", "total_inclusive": 100})
    result = IA.delete_pool_rows("invoices", [str(row["id"])])
    assert result["deleted"] == 0
    assert result["skipped"] == [str(row["id"])]
    assert store.table("invoices").get(str(row["id"])) is not None


def test_delete_unposted_row_and_ignore():
    row = store.table("invoices").append({"invoice_no": "SAFE002", "status": "待匹配", "total_inclusive": 100})
    ignored = IA.ignore_pool_rows("invoices", [str(row["id"])])
    assert ignored["updated"] == 1
    assert store.table("invoices").get(str(row["id"]))["status"] == "已忽略"
    result = IA.delete_pool_rows("invoices", [str(row["id"])])
    assert result["deleted"] == 1
    assert store.table("invoices").get(str(row["id"])) is None
