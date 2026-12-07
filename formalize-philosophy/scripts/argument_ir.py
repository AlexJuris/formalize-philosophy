#!/usr/bin/env python3
"""Schema, provenance and artifact helpers for single-model argument IR."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any


class IRValidationError(ValueError):
    """The argument IR violates the schema or source-evidence contract."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise IRValidationError(message)


def canonical_hash(value: Any) -> str:
    blob = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def source_hash(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def unwrap_artifact(value: Any) -> dict[str, Any]:
    require(isinstance(value, dict), "JSON 工件必须是对象。")
    data = value.get("data", value)
    require(isinstance(data, dict), "工件的 data 字段必须是对象。")
    return data


def write_json_atomic(path: str | Path, value: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=target.parent, prefix=target.name + ".", delete=False
        ) as temporary:
            temporary_name = temporary.name
            json.dump(value, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
        os.replace(temporary_name, target)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def validate_evidence(claim: dict[str, Any], source: str, location: str) -> None:
    require(isinstance(claim.get("text"), str) and bool(claim["text"].strip()), f"{location}.text 不能为空。")
    provenance = claim.get("provenance")
    require(
        provenance in {"explicit", "implicit-textual", "implicit-contextual", "analyst"},
        f"{location}.provenance 非法：{provenance}",
    )
    evidence = claim.get("evidence")
    require(isinstance(evidence, list), f"{location}.evidence 必须是数组。")
    if provenance in {"explicit", "implicit-textual"}:
        require(bool(evidence), f"{location} 标记为 {provenance}，但没有原文证据。")
    for quote in evidence:
        require(isinstance(quote, str) and bool(quote.strip()), f"{location} 存在空引文。")
        require(quote in source, f"{location} 的引文不是原文逐字子串：{quote}")


def validate_formalization(data: dict[str, Any], source: str) -> dict[str, Any]:
    status = data.get("status")
    require(status in {"formalized", "needs_different_logic", "not_an_argument", "unresolved"}, "formalization.status 非法。")
    require(
        data.get("argument_type") in {"deductive", "inductive", "abductive", "conceptual", "mixed", "non_argument"},
        "formalization.argument_type 非法。",
    )

    premises = data.get("premises")
    require(isinstance(premises, list), "formalization.premises 必须是数组。")
    premise_ids: list[str] = []
    for index, premise in enumerate(premises):
        require(isinstance(premise, dict), f"premises[{index}] 必须是对象。")
        premise_id = premise.get("id")
        require(isinstance(premise_id, str) and bool(premise_id), f"premises[{index}].id 不能为空。")
        require(re.fullmatch(r"P[1-9][0-9]*", premise_id) is not None, f"前提 ID 必须采用 P1、P2……形式：{premise_id}")
        premise_ids.append(premise_id)
        validate_evidence(premise, source, f"premise {premise_id}")
    require(len(premise_ids) == len(set(premise_ids)), "前提 ID 不能重复。")
    require(
        premise_ids == [f"P{index}" for index in range(1, len(premise_ids) + 1)],
        "前提 ID 必须从 P1 开始连续编号，不得跳号或乱序。",
    )

    conclusion = data.get("conclusion")
    if status == "not_an_argument" and conclusion is None:
        pass
    else:
        require(isinstance(conclusion, dict), "formalization.conclusion 必须是对象；not_an_argument 时可为 null。")
        validate_evidence(conclusion, source, "conclusion")

    logic = data.get("logic")
    require(isinstance(logic, dict), "formalization.logic 必须是对象。")
    require(
        logic.get("system") in {"propositional", "fol", "modal", "deontic", "epistemic", "higher-order", "other", "unresolved"},
        "formalization.logic.system 非法。",
    )
    require(isinstance(logic.get("reason"), str), "formalization.logic.reason 必须是字符串。")

    signature = data.get("signature")
    require(isinstance(signature, list), "formalization.signature 必须是数组。")
    symbols: list[str] = []
    for index, entry in enumerate(signature):
        require(isinstance(entry, dict), f"signature[{index}] 必须是对象。")
        symbol = entry.get("symbol")
        require(
            isinstance(symbol, str)
            and bool(symbol)
            and (symbol[0].isalpha() or symbol[0] == "_")
            and all(char.isalnum() or char == "_" for char in symbol[1:]),
            f"signature[{index}].symbol 必须以字母或下划线开头，后续只能包含字母、数字或下划线：{symbol}",
        )
        require(
            entry.get("kind") in {"proposition", "constant", "predicate", "function", "sort"},
            f"signature[{index}].kind 非法。",
        )
        require(
            isinstance(entry.get("arity"), int) and not isinstance(entry.get("arity"), bool) and entry["arity"] >= 0,
            f"signature[{index}].arity 必须是非负整数，布尔值不算整数。",
        )
        require(isinstance(entry.get("meaning"), str) and bool(entry["meaning"]), f"signature[{index}].meaning 不能为空。")
        symbols.append(entry["symbol"])
    require(len(symbols) == len(set(symbols)), "符号表中的 symbol 不能重复。")

    formulas = data.get("formulas")
    require(isinstance(formulas, list), "formalization.formulas 必须是数组。")
    formula_ids: list[str] = []
    for index, formula in enumerate(formulas):
        require(isinstance(formula, dict), f"formulas[{index}] 必须是对象。")
        require(isinstance(formula.get("id"), str) and bool(formula["id"]), f"formulas[{index}].id 不能为空。")
        require(isinstance(formula.get("expression"), str) and bool(formula["expression"].strip()), f"formulas[{index}].expression 不能为空。")
        formula_ids.append(formula["id"])
    require(len(formula_ids) == len(set(formula_ids)), "公式 ID 不能重复。")

    if status == "formalized":
        require(bool(premises), "formalized 状态至少需要一个前提。")
        require(conclusion is not None, "formalized 状态需要结论。")
        require(set(formula_ids) == set(premise_ids) | {"C"}, "formalized 的 formulas 必须且只能覆盖全部前提 ID 和 C。")

    require(isinstance(data.get("assumptions"), list), "formalization.assumptions 必须是数组。")
    require(all(isinstance(item, str) for item in data["assumptions"]), "assumptions 只能包含字符串。")
    readings = data.get("alternative_readings")
    require(isinstance(readings, list), "formalization.alternative_readings 必须是数组。")
    for index, reading in enumerate(readings):
        require(isinstance(reading, dict), f"alternative_readings[{index}] 必须是对象。")
        require(isinstance(reading.get("description"), str), "alternative_readings.description 必须是字符串。")
        require(isinstance(reading.get("impact"), str), "alternative_readings.impact 必须是字符串。")
    require(isinstance(data.get("notes"), list), "formalization.notes 必须是数组。")
    require(all(isinstance(item, str) for item in data["notes"]), "notes 只能包含字符串。")
    return data
