#!/usr/bin/env python3
"""Deterministic syntax and deductive-validity checks for argument IR.

Z3 decides the stated formal relationship. It does not and cannot establish
that a natural-language formalization is faithful to its source text.
"""

from __future__ import annotations

import argparse
import functools
import itertools
import json
import sys
import threading
from pathlib import Path
from typing import Any

try:
    import z3
except ImportError:  # Reported as a structured dependency error below.
    z3 = None  # type: ignore[assignment]

from formalization_ir import (
    Formula,
    FormulaError,
    Term,
    parse_formula,
    validate_propositional,
)
from argument_ir import (
    IRValidationError,
    canonical_hash,
    source_hash,
    unwrap_artifact,
    validate_formalization,
    write_json_atomic,
)

SUPPORTED_LOGICS = {"propositional", "fol"}
CHECK_SCHEMA = "argument-check/v1"
BACKEND_SERIAL = itertools.count(1)
Z3_LOCK = threading.RLock()


def serialized_z3_call(function):
    """Serialize public checks: z3's default global context is not thread-safe."""
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        with Z3_LOCK:
            return function(*args, **kwargs)

    return wrapper


def interpret_entailment_result(result: Any) -> str:
    """Map an entailment query's SAT result without conflating UNKNOWN."""
    value = str(result)
    if value == "unsat":
        return "VALID"
    if value == "sat":
        return "INVALID"
    return "UNKNOWN"


@serialized_z3_call
def base_report(data: dict[str, Any], source: str) -> dict[str, Any]:
    logic = data.get("logic") if isinstance(data.get("logic"), dict) else {}
    return {
        "schema_version": CHECK_SCHEMA,
        "status": "UNRESOLVED",
        "source_sha256": source_hash(source),
        "input_sha256": canonical_hash(data),
        "argument_type": data.get("argument_type"),
        "logic_system": logic.get("system"),
        "backend": {
            "name": "z3",
            "version": z3.get_version_string() if z3 is not None else None,
            "available": z3 is not None,
        },
        "premises_consistency": "UNKNOWN",
        "conclusion_tautology": None,
        "vacuous_valid": None,
        "circularity_suspect": False,
        "direct_repetition_of": [],
        "supplemented_premises": [],
        "supplemented_conclusion": None,
        "countermodel": None,
        "diagnostics": [],
        "fidelity": {
            "status": "UNRESOLVED",
            "confidence": "not_assessed",
            "note": "机器只校验公式间关系；自然语言忠实性须由原文证据、反例与单模型语义复核另行评估。",
        },
    }


def unresolved(
    report: dict[str, Any],
    code: str,
    message: str,
    **extra: Any,
) -> dict[str, Any]:
    report["status"] = "UNRESOLVED"
    diagnostic: dict[str, Any] = {"severity": "error", "code": code, "message": message}
    diagnostic.update(extra)
    report["diagnostics"].append(diagnostic)
    return report


class Z3Backend:
    def __init__(self, signature: list[dict[str, Any]], finite_domain_size: int | None = None):
        if z3 is None:
            raise RuntimeError("Z3 is not available")
        self.domain_values: list[Any] = []
        if finite_domain_size is None:
            self.universe_sort = z3.DeclareSort("U")
        else:
            serial = next(BACKEND_SERIAL)
            names = [f"d{serial}_{index}" for index in range(finite_domain_size)]
            self.universe_sort, self.domain_values = z3.EnumSort(f"D_{serial}_{finite_domain_size}", names)
        self.constants: dict[str, Any] = {}
        self.propositions: dict[str, Any] = {}
        self.functions: dict[str, Any] = {}
        self.signature = signature
        for entry in signature:
            name = entry["symbol"]
            kind = entry["kind"]
            arity = entry["arity"]
            if kind == "constant":
                self.constants[name] = z3.Const(name, self.universe_sort)
            elif kind == "proposition":
                self.propositions[name] = z3.Bool(name)
            elif kind == "predicate":
                self.functions[name] = z3.Function(
                    name, *([self.universe_sort] * arity), z3.BoolSort()
                )
            elif kind == "function":
                self.functions[name] = z3.Function(
                    name, *([self.universe_sort] * arity), self.universe_sort
                )

    def compile_term(self, term: Term, environment: dict[str, Any]) -> Any:
        if term.is_variable:
            return environment[term.name]
        if not term.args:
            return self.constants[term.name]
        return self.functions[term.name](
            *(self.compile_term(arg, environment) for arg in term.args)
        )

    def compile(self, node: Formula, environment: dict[str, Any] | None = None) -> Any:
        env = {} if environment is None else dict(environment)
        op = node.op
        if op == "prop":
            return self.propositions[node.name or ""]
        if op == "pred":
            return self.functions[node.name or ""](
                *(self.compile_term(term, env) for term in node.terms)
            )
        if op == "eq":
            left, right = node.terms
            return self.compile_term(left, env) == self.compile_term(right, env)
        if op == "not":
            return z3.Not(self.compile(node.args[0], env))
        if op == "and":
            return z3.And(*(self.compile(child, env) for child in node.args))
        if op == "or":
            return z3.Or(*(self.compile(child, env) for child in node.args))
        if op == "imp":
            return z3.Implies(
                self.compile(node.args[0], env), self.compile(node.args[1], env)
            )
        if op == "iff":
            return self.compile(node.args[0], env) == self.compile(node.args[1], env)
        if op in {"forall", "exists"}:
            variable_name = node.variable or "x"
            previous = env.get(variable_name)
            if self.domain_values:
                bodies = []
                for value in self.domain_values:
                    env[variable_name] = value
                    bodies.append(self.compile(node.args[0], env))
                if previous is None:
                    env.pop(variable_name, None)
                else:
                    env[variable_name] = previous
                return z3.And(*bodies) if op == "forall" else z3.Or(*bodies)
            variable = z3.FreshConst(self.universe_sort, prefix="__bound")
            env[variable_name] = variable
            body = self.compile(node.args[0], env)
            if previous is None:
                env.pop(variable_name, None)
            else:
                env[variable_name] = previous
            if op == "forall":
                return z3.ForAll([variable], body)
            return z3.Exists([variable], body)
        raise ValueError(f"Unknown AST operation: {op}")

    def solver(self, expressions: list[Any], timeout_ms: int) -> Any:
        solver = z3.Solver()
        solver.set("timeout", timeout_ms)
        solver.add(*expressions)
        return solver

    @staticmethod
    def json_value(value: Any) -> Any:
        if z3.is_true(value):
            return True
        if z3.is_false(value):
            return False
        return str(value)

    def finite_term_value(
        self, term: Term, model: Any, environment: dict[str, Any]
    ) -> Any:
        if term.is_variable:
            return environment[term.name]
        if not term.args:
            return model.eval(self.constants[term.name], model_completion=True)
        args = [self.finite_term_value(arg, model, environment) for arg in term.args]
        return model.eval(self.functions[term.name](*args), model_completion=True)

    def finite_formula_value(
        self,
        node: Formula,
        model: Any,
        domain_values: list[Any],
        environment: dict[str, Any] | None = None,
    ) -> bool | None:
        env = {} if environment is None else dict(environment)
        op = node.op
        if op == "prop":
            value = self.json_value(model.eval(self.propositions[node.name or ""], model_completion=True))
            return value if isinstance(value, bool) else None
        if op == "pred":
            args = [self.finite_term_value(term, model, env) for term in node.terms]
            value = self.json_value(model.eval(self.functions[node.name or ""](*args), model_completion=True))
            return value if isinstance(value, bool) else None
        if op == "eq":
            left, right = (self.finite_term_value(term, model, env) for term in node.terms)
            return bool(z3.is_true(z3.simplify(left == right)))
        if op == "not":
            value = self.finite_formula_value(node.args[0], model, domain_values, env)
            return None if value is None else not value
        if op in {"and", "or"}:
            values = [
                self.finite_formula_value(child, model, domain_values, env)
                for child in node.args
            ]
            if any(value is None for value in values):
                return None
            return all(values) if op == "and" else any(values)
        if op in {"imp", "iff"}:
            left = self.finite_formula_value(node.args[0], model, domain_values, env)
            right = self.finite_formula_value(node.args[1], model, domain_values, env)
            if left is None or right is None:
                return None
            if op == "imp":
                return (not left) or right
            return left == right
        if op in {"forall", "exists"}:
            if not domain_values:
                return None
            values = []
            for value in domain_values:
                nested = dict(env)
                nested[node.variable or "x"] = value
                values.append(self.finite_formula_value(node.args[0], model, domain_values, nested))
            if any(value is None for value in values):
                return None
            return all(values) if op == "forall" else any(values)
        return None

    def countermodel(
        self,
        model: Any,
        parsed: dict[str, Formula],
        premise_ids: list[str],
        max_model_entries: int,
    ) -> dict[str, Any]:
        domain_values = self.domain_values or list(model.get_universe(self.universe_sort) or [])
        result: dict[str, Any] = {
            "domain": [str(value) for value in domain_values],
            "constants": {},
            "propositions": {},
            "predicates": {},
            "functions": {},
            "tables_truncated": False,
            "evaluation": {"premises": {}, "conclusion": None},
        }
        for name, declaration in self.constants.items():
            result["constants"][name] = self.json_value(
                model.eval(declaration, model_completion=True)
            )
        for name, declaration in self.propositions.items():
            result["propositions"][name] = self.json_value(
                model.eval(declaration, model_completion=True)
            )
        for entry in self.signature:
            name = entry["symbol"]
            kind = entry["kind"]
            if kind not in {"predicate", "function"}:
                continue
            arity = entry["arity"]
            rows: list[dict[str, Any]] = []
            products = itertools.product(domain_values, repeat=arity)
            for values in itertools.islice(products, max_model_entries):
                value = model.eval(self.functions[name](*values), model_completion=True)
                rows.append(
                    {"args": [str(item) for item in values], "value": self.json_value(value)}
                )
            total = len(domain_values) ** arity
            if total > max_model_entries:
                result["tables_truncated"] = True
            target = "predicates" if kind == "predicate" else "functions"
            result[target][name] = rows
        if result["tables_truncated"]:
            result["note"] = "关系表因输出上限被截断；Z3 内部模型仍是本次 SAT 判定的依据。"
        for formula_id, tree in parsed.items():
            # Z3 often leaves quantified expressions unreduced in model.eval.
            # Re-evaluate the AST over the exhibited finite domain instead.
            value = self.finite_formula_value(tree, model, domain_values)
            if formula_id == "C":
                result["evaluation"]["conclusion"] = value
            elif formula_id in premise_ids:
                result["evaluation"]["premises"][formula_id] = value
        return result


@serialized_z3_call
def check_formalization(
    data: dict[str, Any],
    source: str,
    timeout_ms: int = 5000,
    max_model_entries: int = 128,
    max_finite_domain: int = 3,
) -> dict[str, Any]:
    report = base_report(data, source)
    try:
        validate_formalization(data, source)
    except (IRValidationError, KeyError, TypeError, ValueError) as exc:
        return unresolved(report, "INVALID_IR", str(exc))

    if data["status"] != "formalized":
        code = "NOT_AN_ARGUMENT" if data["status"] == "not_an_argument" else "ROUTE_REQUIRED"
        return unresolved(
            report,
            code,
            f"形式化状态为 {data['status']}，当前不能进行演绎有效性判定。",
            route_to=data["logic"]["system"],
        )

    logic_system = data["logic"]["system"]
    if logic_system not in SUPPORTED_LOGICS:
        return unresolved(
            report,
            "UNSUPPORTED_LOGIC",
            f"当前求解器只支持 propositional 与 fol；{logic_system} 必须路由到相应逻辑，不能硬压成 FOL。",
            route_to=logic_system,
        )

    sorts = [entry["symbol"] for entry in data["signature"] if entry["kind"] == "sort"]
    if sorts:
        return unresolved(
            report,
            "UNSUPPORTED_SORTS",
            "当前后端采用未分类一阶逻辑，不会猜测 sort 声明的类型语义：" + ", ".join(sorts),
            route_to="many-sorted-fol",
        )

    if data["argument_type"] != "deductive":
        report["diagnostics"].append(
            {
                "severity": "warning",
                "code": "NON_DEDUCTIVE_ARGUMENT",
                "message": "VALID/INVALID 仅描述所给公式的演绎关系，不度量归纳、溯因、概念或混合论证的全部支持强度。",
            }
        )

    premise_ids = [premise["id"] for premise in data["premises"]]
    supplemented = [
        {"id": premise["id"], "provenance": premise["provenance"]}
        for premise in data["premises"]
        if premise["provenance"] in {"implicit-contextual", "analyst"}
    ]
    report["supplemented_premises"] = supplemented
    if supplemented:
        labels = ", ".join(f"{item['id']} ({item['provenance']})" for item in supplemented)
        report["diagnostics"].append(
            {
                "severity": "warning",
                "code": "NON_EXPLICIT_PREMISES",
                "message": "当前形式化含非原文明示前提，机器结果只适用于该补充版重构：" + labels,
            }
        )
    conclusion_provenance = data["conclusion"]["provenance"]
    if conclusion_provenance in {"implicit-contextual", "analyst"}:
        report["supplemented_conclusion"] = {"provenance": conclusion_provenance}
        report["diagnostics"].append(
            {
                "severity": "warning",
                "code": "NON_EXPLICIT_CONCLUSION",
                "message": f"结论来源为 {conclusion_provenance}，并非原文明示；机器结果只适用于这一重构结论。",
            }
        )
    formulas = {entry["id"]: entry["expression"] for entry in data["formulas"]}
    parsed: dict[str, Formula] = {}
    parse_errors = False
    for formula_id in premise_ids + ["C"]:
        try:
            tree = parse_formula(formulas[formula_id], data["signature"])
            if logic_system == "propositional":
                validate_propositional(tree)
            parsed[formula_id] = tree
        except FormulaError as exc:
            parse_errors = True
            report["diagnostics"].append(exc.diagnostic(formula_id))
    if parse_errors:
        report["status"] = "UNRESOLVED"
        return report

    repeated = [premise_id for premise_id in premise_ids if parsed[premise_id] == parsed["C"]]
    report["direct_repetition_of"] = repeated
    report["circularity_suspect"] = bool(repeated)
    if repeated:
        report["diagnostics"].append(
            {
                "severity": "warning",
                "code": "DIRECT_PREMISE_REPETITION",
                "message": "结论与前提的语法树完全相同；VALID 可能只是在重复前提：" + ", ".join(repeated),
            }
        )

    if z3 is None:
        return unresolved(
            report,
            "Z3_NOT_INSTALLED",
            "请在当前项目的隔离 Python 环境安装 z3-solver 后重试；不要把缺少后端解释为 INVALID。",
        )

    try:
        backend = Z3Backend(data["signature"])
        compiled = {key: backend.compile(tree) for key, tree in parsed.items()}
        premises = [compiled[key] for key in premise_ids]
        conclusion = compiled["C"]

        consistency_solver = backend.solver(premises, timeout_ms)
        consistency_result = consistency_solver.check()
        if str(consistency_result) == "unsat":
            report["premises_consistency"] = "INCONSISTENT"
        elif str(consistency_result) == "sat":
            report["premises_consistency"] = "CONSISTENT"
        else:
            report["diagnostics"].append(
                {
                    "severity": "warning",
                    "code": "CONSISTENCY_UNKNOWN",
                    "message": "前提一致性求解未定：" + consistency_solver.reason_unknown(),
                }
            )

        tautology_solver = backend.solver([z3.Not(conclusion)], timeout_ms)
        tautology_result = tautology_solver.check()
        if str(tautology_result) == "unsat":
            report["conclusion_tautology"] = True
        elif str(tautology_result) == "sat":
            report["conclusion_tautology"] = False
        else:
            report["diagnostics"].append(
                {
                    "severity": "warning",
                    "code": "TAUTOLOGY_CHECK_UNKNOWN",
                    "message": "结论重言检查未定：" + tautology_solver.reason_unknown(),
                }
            )

        entailment_solver = backend.solver(premises + [z3.Not(conclusion)], timeout_ms)
        entailment_result = entailment_solver.check()
        report["status"] = interpret_entailment_result(entailment_result)
        report["entailment_query"] = "P1 ∧ … ∧ Pn ∧ ¬C"
        report["solver_result"] = str(entailment_result)

        if report["premises_consistency"] == "INCONSISTENT":
            # Explosion follows even if the larger combined query timed out.
            report["status"] = "VALID"
            report["vacuous_valid"] = True
            report["diagnostics"].append(
                {
                    "severity": "warning",
                    "code": "VACUOUS_VALIDITY",
                    "message": "前提集不一致，论证因爆炸原理而空洞有效；这不表示前提合理或结论得到实质支持。",
                }
            )
        elif report["status"] == "VALID":
            report["vacuous_valid"] = False if report["premises_consistency"] == "CONSISTENT" else None

        if report["conclusion_tautology"] is True:
            report["diagnostics"].append(
                {
                    "severity": "warning",
                    "code": "TAUTOLOGICAL_CONCLUSION",
                    "message": "结论自身为重言式；有效性不依赖这些前提提供的实质信息。",
                }
            )

        if str(entailment_result) == "sat":
            report["countermodel"] = backend.countermodel(
                entailment_solver.model(), parsed, premise_ids, max_model_entries
            )
        elif report["status"] == "UNKNOWN":
            attempts = []
            for size in range(1, max_finite_domain + 1):
                finite_backend = Z3Backend(data["signature"], finite_domain_size=size)
                finite_compiled = {key: finite_backend.compile(tree) for key, tree in parsed.items()}
                finite_expressions = [finite_compiled[key] for key in premise_ids]
                finite_expressions.append(z3.Not(finite_compiled["C"]))
                finite_solver = finite_backend.solver(finite_expressions, timeout_ms)
                finite_result = finite_solver.check()
                attempts.append({"domain_size": size, "result": str(finite_result)})
                if str(finite_result) == "sat":
                    report["status"] = "INVALID"
                    report["countermodel"] = finite_backend.countermodel(
                        finite_solver.model(), parsed, premise_ids, max_model_entries
                    )
                    report["countermodel_search"] = {
                        "kind": "bounded_finite_countermodel",
                        "found_domain_size": size,
                        "attempts": attempts,
                    }
                    report["diagnostics"].append(
                        {
                            "severity": "info",
                            "code": "FINITE_COUNTERMODEL_FOUND",
                            "message": f"一般求解未定，但在 {size} 元论域中找到了前提真、结论假的真实反模型，因此可判定 INVALID。",
                        }
                    )
                    break
            if report["status"] == "UNKNOWN":
                report["countermodel_search"] = {
                    "kind": "bounded_finite_countermodel",
                    "found_domain_size": None,
                    "attempts": attempts,
                    "complete": False,
                }
                report["diagnostics"].append(
                    {
                        "severity": "warning",
                        "code": "ENTAILMENT_UNKNOWN",
                        "message": "求解器返回 unknown，且有界搜索未找到反模型；这不是有效性证明，不得写成 INVALID 或 VALID。"
                        + entailment_solver.reason_unknown(),
                    }
                )
        return report
    except Exception as exc:  # Keep backend failures distinct from invalidity.
        return unresolved(
            report,
            "SOLVER_ERROR",
            f"求解器未能完成检查：{type(exc).__name__}: {exc}",
        )


@serialized_z3_call
def check_artifact(
    artifact: dict[str, Any],
    source: str,
    timeout_ms: int = 5000,
    max_model_entries: int = 128,
    max_finite_domain: int = 3,
) -> dict[str, Any]:
    try:
        data = unwrap_artifact(artifact)
    except IRValidationError as exc:
        return unresolved(base_report({}, source), "INVALID_ARTIFACT", str(exc))
    return check_formalization(data, source, timeout_ms, max_model_entries, max_finite_domain)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="校验哲学论证 IR 的语法、前提一致性、重言结论与演绎有效性。"
    )
    parser.add_argument("--source", required=True, help="原始论述 UTF-8 文本。")
    parser.add_argument("--argument", required=True, help="形式化 JSON 或带 data 的工件。")
    parser.add_argument("--output", required=True, help="机器校验报告 JSON。")
    parser.add_argument("--timeout-ms", type=int, default=5000)
    parser.add_argument("--max-model-entries", type=int, default=128)
    parser.add_argument("--max-finite-domain", type=int, default=3)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.timeout_ms <= 0 or args.max_model_entries <= 0 or args.max_finite_domain <= 0:
        parser.error("--timeout-ms、--max-model-entries 与 --max-finite-domain 必须大于 0。")
    try:
        source = Path(args.source).read_text(encoding="utf-8")
        artifact = json.loads(Path(args.argument).read_text(encoding="utf-8"))
        report = check_artifact(
            artifact,
            source,
            timeout_ms=args.timeout_ms,
            max_model_entries=args.max_model_entries,
            max_finite_domain=args.max_finite_domain,
        )
        write_json_atomic(args.output, report)
        print(args.output)
        return 0 if report["status"] in {"VALID", "INVALID", "UNKNOWN"} else 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
