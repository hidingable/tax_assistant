"""应收/应付未结项与收付款登记（v1.61）。

* 赊销发票直接入账时生成应收；
* 赊购发票直接入账时生成应付；
* 收到款/付出款后登记，生成冲应收/应付的凭证。
"""

from __future__ import annotations

from typing import Any

import config
from ledger import journal
from ledger.store import table
from engine.money import round2

TABLE = "open_items"
KINDS = ("应收", "应付")
METHODS = {"bank": "银行存款", "cash": "库存现金"}


def list_open_items(kind: str | None = None, *, include_closed: bool = False) -> list[dict[str, Any]]:
    rows = table(TABLE).read()
    if kind:
        rows = [row for row in rows if str(row.get("kind")) == kind]
    if not include_closed:
        rows = [row for row in rows if str(row.get("status")) != "已结清"]
    return sorted(rows, key=lambda row: str(row.get("date") or ""), reverse=True)


def create(
    kind: str,
    *,
    date: str,
    counterparty: str,
    amount: float,
    invoice_no: str = "",
    invoice_id: str = "",
    ledger_id: str = "",
    note: str = "",
) -> dict[str, Any]:
    if kind not in KINDS:
        raise ValueError("类型必须是 应收 或 应付")
    amount = round2(amount)
    if amount <= 0:
        raise ValueError("金额必须大于 0")
    return table(TABLE).append({
        "kind": kind,
        "date": str(date),
        "counterparty": str(counterparty or ""),
        "invoice_no": str(invoice_no or ""),
        "invoice_id": str(invoice_id or ""),
        "ledger_id": str(ledger_id or ""),
        "amount": amount,
        "settled_amount": 0.0,
        "status": "未结清",
        "note": str(note or "")[:300],
    })


def settle(item_id: str, *, amount: float, date: str, method: str = "bank", note: str = "") -> dict[str, Any]:
    rows = table(TABLE).read()
    item = next((row for row in rows if str(row.get("id")) == str(item_id)), None)
    if item is None:
        raise KeyError(f"应收应付记录不存在：{item_id}")
    if str(item.get("status")) == "已结清":
        raise ValueError("该笔应收/应付已结清，请勿重复登记")
    remaining = round2(float(item.get("amount") or 0) - float(item.get("settled_amount") or 0))
    amount = round2(amount)
    if amount <= 0:
        raise ValueError("登记金额必须大于 0")
    if amount > remaining + 0.01:
        raise ValueError(f"登记金额不能大于未结金额 ¥{remaining:.2f}")
    if method not in METHODS:
        raise ValueError("收款/付款方式只能是 bank 或 cash")
    kind = str(item.get("kind"))
    counterparty = str(item.get("counterparty") or "")
    # 冲应收：借 银行/现金，贷 应收账款；冲应付：借 应付账款，贷 银行/现金
    if kind == "应收":
        lines = [
            journal._line(METHODS[method], "借", amount),
            journal._line("应收账款", "贷", amount),
        ]
        voucher_type = "收款"
        description = f"收到货款：{counterparty}"
    else:
        lines = [
            journal._line("应付账款", "借", amount),
            journal._line(METHODS[method], "贷", amount),
        ]
        voucher_type = "付款"
        description = f"支付货款：{counterparty}"
    entry = journal._entry(str(date), description, lines, voucher_type=voucher_type, source_ref=str(item_id))
    posted = journal.post_entry(entry)
    settled = round2(float(item.get("settled_amount") or 0) + amount)
    status = "已结清" if settled >= float(item.get("amount") or 0) - 0.01 else "部分结清"
    updated = table(TABLE).update(str(item_id), {
        "settled_amount": settled,
        "status": status,
        "note": (str(item.get("note") or "") + "；" + str(note or "")).strip("；"),
    })
    return {"item": updated, "journal": posted, "amount": amount, "remaining": round2(float(item.get("amount") or 0) - settled)}


__all__ = ["KINDS", "METHODS", "list_open_items", "create", "settle"]
