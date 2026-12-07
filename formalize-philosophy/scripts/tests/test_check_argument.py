#!/usr/bin/env python3
from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest import mock

import check_argument as checker
from formalization_ir import Formula, parse_formula


def symbols(*entries):
    return [
        {"symbol": name, "kind": kind, "arity": arity, "meaning": name}
        for name, kind, arity in entries
    ]


PROPS = symbols(("P", "proposition", 0), ("Q", "proposition", 0))
UNARY = symbols(
    ("P", "predicate", 1),
    ("Q", "predicate", 1),
    ("a", "constant", 0),
    ("b", "constant", 0),
)
SOCRATES = symbols(
    ("Human", "predicate", 1),
    ("Mortal", "predicate", 1),
    ("s", "constant", 0),
)
READING = symbols(
    ("Philosopher", "predicate", 1),
    ("Book", "predicate", 1),
    ("Read", "predicate", 2),
)


def make_ir(expressions, signature, logic="fol"):
    premise_ids = [key for key, _ in expressions if key != "C"]
    premises = [
        {
            "id": premise_id,
            "text": f"文本{premise_id}",
            "provenance": "explicit",
            "evidence": [f"文本{premise_id}"],
        }
        for premise_id in premise_ids
    ]
    return {
        "status": "formalized",
        "argument_type": "deductive",
        "premises": premises,
        "conclusion": {
            "text": "文本C",
            "provenance": "explicit",
            "evidence": ["文本C"],
        },
        "logic": {"system": logic, "reason": "离线标准答案"},
        "signature": signature,
        "formulas": [{"id": key, "expression": value} for key, value in expressions],
        "assumptions": [],
        "alternative_readings": [],
        "notes": [],
    }


def source_for(data):
    texts = [premise["text"] for premise in data["premises"]]
    if data["conclusion"] is not None:
        texts.append(data["conclusion"]["text"])
    return "。".join(texts) + "。"


def case(case_id, group, expressions, signature, expected, logic="fol", **expectations):
    data = make_ir(expressions, signature, logic)
    return {
        "id": case_id,
        "group": group,
        "data": data,
        "source": source_for(data),
        "expected": expected,
        "expectations": expectations,
    }


def build_cases():
    cases = [
        case("gold_01_socrates", "gold", [
            ("P1", "∀x(Human(x) → Mortal(x))"),
            ("P2", "Human(s)"),
            ("C", "Mortal(s)"),
        ], SOCRATES, "VALID"),
        case("gold_02_quantifier_shift_invalid", "gold", [
            ("P1", "∀x(Philosopher(x) → ∃y(Book(y) ∧ Read(x,y)))"),
            ("C", "∃y(Book(y) ∧ ∀x(Philosopher(x) → Read(x,y)))"),
        ], READING, "INVALID"),
        case("gold_03_modus_ponens", "gold", [
            ("P1", "P → Q"), ("P2", "P"), ("C", "Q"),
        ], PROPS, "VALID", logic="propositional"),
        case("gold_04_affirming_consequent", "gold", [
            ("P1", "P → Q"), ("P2", "Q"), ("C", "P"),
        ], PROPS, "INVALID", logic="propositional"),
        case("gold_05_disjunctive_syllogism", "gold", [
            ("P1", "P ∨ Q"), ("P2", "¬P"), ("C", "Q"),
        ], PROPS, "VALID", logic="propositional"),
        case("gold_06_inconsistent_premises", "gold", [
            ("P1", "P"), ("P2", "¬P"), ("C", "Q"),
        ], PROPS, "VALID", logic="propositional",
            premises_consistency="INCONSISTENT", vacuous_valid=True),
        case("gold_07_tautological_conclusion", "gold", [
            ("P1", "P"), ("C", "Q ∨ ¬Q"),
        ], PROPS, "VALID", logic="propositional", conclusion_tautology=True),
        case("gold_08_existential_conjunction", "gold", [
            ("P1", "∃x P(x)"), ("P2", "∃x Q(x)"), ("C", "∃x (P(x) ∧ Q(x))"),
        ], UNARY, "INVALID"),
        case("gold_09_universal_instantiation", "gold", [
            ("P1", "∀x P(x)"), ("C", "P(a)"),
        ], UNARY, "VALID"),
        case("gold_10_existential_generalization", "gold", [
            ("P1", "P(a)"), ("C", "∃x P(x)"),
        ], UNARY, "VALID"),
        case("gold_11_serial_relation_not_reflexive", "gold", [
            ("P1", "∀x ∃y Q(x,y)"), ("C", "∃x Q(x,x)"),
        ], symbols(("Q", "predicate", 2)), "INVALID"),
        case("gold_12_de_morgan", "gold", [
            ("P1", "¬(P ∨ Q)"), ("C", "¬P ∧ ¬Q"),
        ], PROPS, "VALID", logic="propositional"),
        case("gold_13_denying_antecedent", "gold", [
            ("P1", "P → Q"), ("P2", "¬P"), ("C", "¬Q"),
        ], PROPS, "INVALID", logic="propositional"),
        case("gold_14_equality_substitution", "gold", [
            ("P1", "a = b"), ("P2", "P(a)"), ("C", "P(b)"),
        ], UNARY, "VALID"),
        case("gold_15_direct_repetition", "gold", [
            ("P1", "∀x(P(x) → Q(x))"), ("C", "∀x(P(x) → Q(x))"),
        ], UNARY, "VALID", circularity_suspect=True, direct_repetition_of=["P1"]),

        case("planted_01_semantic_strengthening", "planted", [
            ("P1", "∃y(Book(y) ∧ ∀x(Philosopher(x) → Read(x,y)))"),
            ("C", "∃y(Book(y) ∧ ∀x(Philosopher(x) → Read(x,y)))"),
        ], READING, "VALID", circularity_suspect=True, fidelity="UNRESOLVED"),
        case("planted_02_wrong_arity", "planted", [
            ("P1", "Human(s,s)"), ("C", "Mortal(s)"),
        ], SOCRATES, "UNRESOLVED", error_code="ARITY_MISMATCH"),
        case("planted_03_undeclared_predicate", "planted", [
            ("P1", "Human(s)"), ("C", "Mortal(s)"),
        ], symbols(("Human", "predicate", 1), ("s", "constant", 0)),
            "UNRESOLVED", error_code="UNDECLARED_SYMBOL"),
        case("planted_04_free_variable", "planted", [
            ("P1", "Human(x)"), ("C", "Human(s)"),
        ], SOCRATES, "UNRESOLVED", error_code="FREE_VARIABLE"),
        case("planted_05_incomplete_implication", "planted", [
            ("P1", "P →"), ("C", "P"),
        ], PROPS, "UNRESOLVED", logic="propositional", error_code="EXPECTED_IDENTIFIER"),
        case("planted_06_implicit_quantifier_scope", "planted", [
            ("P1", "∀x Human(x) → Mortal(x)"), ("C", "Mortal(s)"),
        ], SOCRATES, "UNRESOLVED", error_code="FREE_VARIABLE"),
        case("planted_07_false_validity_claim", "planted", [
            ("P1", "∀x(Philosopher(x) → ∃y(Book(y) ∧ Read(x,y)))"),
            ("C", "∃y(Book(y) ∧ ∀x(Philosopher(x) → Read(x,y)))"),
        ], READING, "INVALID"),
        case("planted_08_hidden_contradiction", "planted", [
            ("P1", "P"), ("P2", "¬P"), ("C", "Q"),
        ], PROPS, "VALID", logic="propositional",
            premises_consistency="INCONSISTENT", vacuous_valid=True),
        case("planted_09_wrong_symbol_kind", "planted", [
            ("P1", "P"), ("C", "P"),
        ], symbols(("P", "constant", 0)), "UNRESOLVED", error_code="SYMBOL_KIND_MISMATCH"),
        case("planted_10_unsupported_sort", "planted", [
            ("P1", "Human(s)"), ("C", "Human(s)"),
        ], symbols(
            ("Entity", "sort", 0), ("Human", "predicate", 1), ("s", "constant", 0)
        ), "UNRESOLVED", error_code="UNSUPPORTED_SORTS"),

        case("router_01_modal", "router", [("P1", "P"), ("C", "P")], PROPS,
            "UNRESOLVED", logic="modal", error_code="UNSUPPORTED_LOGIC", route_to="modal"),
        case("router_02_deontic", "router", [("P1", "P"), ("C", "P")], PROPS,
            "UNRESOLVED", logic="deontic", error_code="UNSUPPORTED_LOGIC", route_to="deontic"),
        case("router_03_epistemic", "router", [("P1", "P"), ("C", "P")], PROPS,
            "UNRESOLVED", logic="epistemic", error_code="UNSUPPORTED_LOGIC", route_to="epistemic"),
        case("router_04_higher_order", "router", [("P1", "P"), ("C", "P")], PROPS,
            "UNRESOLVED", logic="higher-order", error_code="UNSUPPORTED_LOGIC", route_to="higher-order"),
    ]

    non_argument = make_ir([("P1", "P"), ("C", "P")], PROPS, "propositional")
    non_argument.update({
        "status": "not_an_argument",
        "argument_type": "non_argument",
        "premises": [],
        "conclusion": None,
        "formulas": [],
        "logic": {"system": "unresolved", "reason": "只有描述，没有可识别的主张支持关系"},
    })
    cases.append({
        "id": "router_05_not_an_argument", "group": "router", "data": non_argument,
        "source": "今天下雨了。", "expected": "UNRESOLVED",
        "expectations": {"error_code": "NOT_AN_ARGUMENT"},
    })

    ambiguous = make_ir([("P1", "P"), ("C", "Q")], PROPS, "propositional")
    ambiguous["status"] = "unresolved"
    ambiguous["alternative_readings"] = [
        {"description": "读法一：共同读物宽域", "impact": "可能改变量词顺序"},
        {"description": "读法二：分配性窄域", "impact": "前提不蕴涵共同读物"},
    ]
    cases.append({
        "id": "router_06_ambiguous_unresolved", "group": "router", "data": ambiguous,
        "source": source_for(ambiguous), "expected": "UNRESOLVED",
        "expectations": {"error_code": "ROUTE_REQUIRED"},
    })
    return cases


CASES = build_cases()


class OfflineRegressionTests(unittest.TestCase):
    def test_case_inventory(self):
        self.assertEqual(len(CASES), 31)
        counts = {group: sum(item["group"] == group for item in CASES) for group in ("gold", "planted", "router")}
        self.assertEqual(counts, {"gold": 15, "planted": 10, "router": 6})
        self.assertEqual(len({item["id"] for item in CASES}), len(CASES))

    def test_31_gold_planted_and_routing_cases(self):
        for item in CASES:
            with self.subTest(case=item["id"]):
                report = checker.check_formalization(item["data"], item["source"], timeout_ms=10000)
                self.assertEqual(report["status"], item["expected"], report["diagnostics"])
                for key, expected in item["expectations"].items():
                    if key == "error_code":
                        self.assertIn(expected, {entry["code"] for entry in report["diagnostics"]})
                    elif key == "route_to":
                        diagnostic = next(entry for entry in report["diagnostics"] if "route_to" in entry)
                        self.assertEqual(diagnostic["route_to"], expected)
                    elif key == "fidelity":
                        self.assertEqual(report["fidelity"]["status"], expected)
                    else:
                        self.assertEqual(report[key], expected)
                if item["expected"] == "INVALID":
                    self.assertIsNotNone(report["countermodel"])
                    self.assertIs(report["countermodel"]["evaluation"]["conclusion"], False)
                    self.assertTrue(all(
                        value is True
                        for value in report["countermodel"]["evaluation"]["premises"].values()
                    ))
                    if item["data"]["signature"] and any(
                        entry["kind"] != "proposition" for entry in item["data"]["signature"]
                    ):
                        self.assertGreaterEqual(len(report["countermodel"]["domain"]), 1)
                if item["expected"] == "VALID":
                    self.assertIsNone(report["countermodel"])

    def test_quantifier_countermodel_has_witness_structure(self):
        item = next(item for item in CASES if item["id"] == "gold_02_quantifier_shift_invalid")
        report = checker.check_formalization(item["data"], item["source"])
        model = report["countermodel"]
        self.assertIsNotNone(model)
        self.assertIn("Read", model["predicates"])
        self.assertEqual(model["evaluation"]["conclusion"], False)
        self.assertEqual(model["evaluation"]["premises"], {"P1": True})

    def test_concurrent_checks_are_serialized(self):
        from concurrent.futures import ThreadPoolExecutor

        def invoke(index):
            if index % 2 == 0:
                data = make_ir([("P1", "P"), ("P2", "P → Q"), ("C", "Q")], PROPS, "propositional")
                expected = "VALID"
            else:
                data = make_ir([
                    ("P1", "∀x(Philosopher(x) → ∃y(Book(y) ∧ Read(x,y)))"),
                    ("C", "∃y(Book(y) ∧ ∀x(Philosopher(x) → Read(x,y)))"),
                ], READING)
                expected = "INVALID"
            report = checker.check_formalization(data, source_for(data))
            return index, expected, report["status"], report["diagnostics"]

        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(invoke, range(24)))
        for index, expected, actual, diagnostics in results:
            with self.subTest(concurrent_case=index):
                self.assertEqual(actual, expected, diagnostics)

    def test_function_equality(self):
        data = make_ir([
            ("P1", "a = b"), ("C", "f(a) = f(b)"),
        ], symbols(("a", "constant", 0), ("b", "constant", 0), ("f", "function", 1)))
        report = checker.check_formalization(data, source_for(data))
        self.assertEqual(report["status"], "VALID", report["diagnostics"])

    def test_finite_fallback_returns_real_countermodel(self):
        class UnknownSolver:
            def check(self):
                return "unknown"

            def reason_unknown(self):
                return "forced general-solver timeout"

        original_solver = checker.Z3Backend.solver

        def solver(backend, expressions, timeout_ms):
            if not backend.domain_values:
                return UnknownSolver()
            return original_solver(backend, expressions, timeout_ms)

        data = make_ir([
            ("P1", "∀x ∃y Read(x,y)"),
            ("C", "∃x Read(x,x)"),
        ], symbols(("Read", "predicate", 2)))
        with mock.patch.object(checker.Z3Backend, "solver", new=solver):
            report = checker.check_formalization(data, source_for(data), max_finite_domain=2)
        self.assertEqual(report["status"], "INVALID", report["diagnostics"])
        self.assertEqual(report["solver_result"], "unknown")
        self.assertEqual(report["countermodel_search"]["found_domain_size"], 2)
        self.assertEqual(report["countermodel"]["evaluation"]["premises"], {"P1": True})
        self.assertIs(report["countermodel"]["evaluation"]["conclusion"], False)

    def test_truncated_tables_keep_complete_formula_evaluation(self):
        data = make_ir([
            ("P1", "∃x f(x) = a"),
            ("C", "f(a) = a"),
        ], symbols(("f", "function", 1), ("a", "constant", 0)))
        report = checker.check_formalization(data, source_for(data), max_model_entries=1)
        self.assertEqual(report["status"], "INVALID", report["diagnostics"])
        model = report["countermodel"]
        self.assertTrue(model["tables_truncated"])
        self.assertEqual(len(model["functions"]["f"]), 1)
        self.assertEqual(model["evaluation"]["premises"], {"P1": True})
        self.assertIs(model["evaluation"]["conclusion"], False)

    def test_nary_connectives_have_consistent_countermodel_evaluation(self):
        signature = symbols(*[(name, "proposition", 0) for name in "PQRSTU"])
        backend = checker.Z3Backend(signature)
        premise = Formula("or", tuple(Formula("prop", name=name) for name in "PQR"))
        conclusion = Formula("and", tuple(Formula("prop", name=name) for name in "STU"))
        solver = backend.solver([
            backend.compile(premise),
            checker.z3.Not(backend.compile(conclusion)),
            checker.z3.Not(backend.propositions["P"]),
            checker.z3.Not(backend.propositions["Q"]),
            backend.propositions["R"],
            backend.propositions["S"],
            backend.propositions["T"],
            checker.z3.Not(backend.propositions["U"]),
        ], timeout_ms=5000)
        self.assertEqual(str(solver.check()), "sat")
        model = backend.countermodel(
            solver.model(), {"P1": premise, "C": conclusion}, ["P1"], max_model_entries=128,
        )
        self.assertEqual(model["evaluation"]["premises"], {"P1": True})
        self.assertIs(model["evaluation"]["conclusion"], False)

    def test_generated_bound_names_cannot_capture_user_constants(self):
        data = make_ir([
            ("P1", "P"),
            ("C", "∀x (__bound_1_x = x)"),
        ], symbols(("P", "proposition", 0), ("__bound_1_x", "constant", 0)))
        report = checker.check_formalization(data, source_for(data))
        self.assertEqual(report["status"], "INVALID", report["diagnostics"])
        self.assertIs(report["conclusion_tautology"], False)
        self.assertGreaterEqual(len(report["countermodel"]["domain"]), 2)
        self.assertEqual(report["countermodel"]["evaluation"]["premises"], {"P1": True})
        self.assertIs(report["countermodel"]["evaluation"]["conclusion"], False)

    def test_signature_rejects_names_tokenizer_cannot_read(self):
        for bad_name in ("a-b", "9a", "a b", "a!"):
            with self.subTest(symbol=bad_name):
                data = make_ir(
                    [("P1", "P"), ("C", "P")],
                    symbols(("P", "proposition", 0), (bad_name, "constant", 0)),
                    "propositional",
                )
                report = checker.check_formalization(data, source_for(data))
                self.assertEqual(report["status"], "UNRESOLVED")
                self.assertIn("INVALID_IR", {entry["code"] for entry in report["diagnostics"]})

    def test_propositional_logic_mismatch_is_not_guessed(self):
        data = make_ir([("P1", "∀x P(x)"), ("C", "P(a)")], UNARY, "propositional")
        report = checker.check_formalization(data, source_for(data))
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("LOGIC_MISMATCH", {entry["code"] for entry in report["diagnostics"]})

    def test_unknown_is_never_invalid(self):
        self.assertEqual(checker.interpret_entailment_result("unknown"), "UNKNOWN")
        self.assertEqual(checker.interpret_entailment_result("sat"), "INVALID")
        self.assertEqual(checker.interpret_entailment_result("unsat"), "VALID")

    def test_missing_backend_is_unresolved_not_invalid(self):
        data = make_ir([("P1", "P"), ("C", "P")], PROPS, "propositional")
        with mock.patch.object(checker, "z3", None):
            report = checker.check_formalization(data, source_for(data))
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("Z3_NOT_INSTALLED", {entry["code"] for entry in report["diagnostics"]})

    def test_forced_unknown_stays_unknown_through_full_flow(self):
        class UnknownSolver:
            def check(self):
                return "unknown"

            def reason_unknown(self):
                return "forced by regression test"

        data = make_ir([("P1", "P → Q"), ("P2", "P"), ("C", "Q")], PROPS, "propositional")
        with mock.patch.object(checker.Z3Backend, "solver", return_value=UnknownSolver()):
            report = checker.check_formalization(data, source_for(data), max_finite_domain=2)
        self.assertEqual(report["status"], "UNKNOWN", report["diagnostics"])
        self.assertIsNone(report["countermodel"])
        self.assertFalse(report["countermodel_search"]["complete"])
        self.assertIn("ENTAILMENT_UNKNOWN", {entry["code"] for entry in report["diagnostics"]})

    def test_invalid_source_evidence_blocks_machine_claim(self):
        data = make_ir([("P1", "P"), ("C", "P")], PROPS, "propositional")
        data["premises"][0]["evidence"] = ["伪造引文"]
        report = checker.check_formalization(data, source_for(data))
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("INVALID_IR", {entry["code"] for entry in report["diagnostics"]})

    def test_parser_rejects_ascii_logic_operators(self):
        with self.assertRaisesRegex(Exception, "不支持字符"):
            parse_formula("P -> Q", PROPS)

    def test_non_explicit_premises_are_structurally_flagged(self):
        for provenance in ("implicit-contextual", "analyst"):
            with self.subTest(provenance=provenance):
                data = make_ir([
                    ("P1", "Human(s)"),
                    ("P2", "∀x (Human(x) → Mortal(x))"),
                    ("C", "Mortal(s)"),
                ], SOCRATES)
                data["premises"][1]["provenance"] = provenance
                data["premises"][1]["evidence"] = []
                report = checker.check_formalization(data, source_for(data))
                self.assertEqual(report["status"], "VALID", report["diagnostics"])
                self.assertEqual(report["supplemented_premises"], [{"id": "P2", "provenance": provenance}])
                self.assertIn("NON_EXPLICIT_PREMISES", {entry["code"] for entry in report["diagnostics"]})

    def test_non_explicit_conclusion_and_mixed_argument_are_flagged(self):
        data = make_ir([("P1", "P"), ("C", "P")], PROPS, "propositional")
        data["conclusion"]["provenance"] = "analyst"
        data["conclusion"]["evidence"] = []
        data["argument_type"] = "mixed"
        report = checker.check_formalization(data, source_for(data))
        self.assertEqual(report["status"], "VALID", report["diagnostics"])
        self.assertEqual(report["supplemented_conclusion"], {"provenance": "analyst"})
        codes = {entry["code"] for entry in report["diagnostics"]}
        self.assertIn("NON_EXPLICIT_CONCLUSION", codes)
        self.assertIn("NON_DEDUCTIVE_ARGUMENT", codes)

    def test_boolean_arity_is_rejected(self):
        data = make_ir(
            [("P1", "P"), ("C", "P")],
            symbols(("P", "proposition", 0), ("Q", "proposition", 0)),
            "propositional",
        )
        data["signature"][0]["arity"] = True
        report = checker.check_formalization(data, source_for(data))
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("INVALID_IR", {entry["code"] for entry in report["diagnostics"]})

    def test_nonsequential_premise_ids_are_rejected(self):
        data = make_ir([("P1", "P"), ("P2", "P → Q"), ("C", "Q")], PROPS, "propositional")
        data["premises"][1]["id"] = "P3"
        data["formulas"][1]["id"] = "P3"
        report = checker.check_formalization(data, source_for(data))
        self.assertEqual(report["status"], "UNRESOLVED")
        self.assertIn("INVALID_IR", {entry["code"] for entry in report["diagnostics"]})

    def test_cli_exit_codes_match_machine_status(self):
        class UnknownSolver:
            def check(self):
                return "unknown"

            def reason_unknown(self):
                return "forced CLI regression"

        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(dir=root) as temporary:
            directory = Path(temporary)
            scenarios = []
            invalid = make_ir([("P1", "P → Q"), ("P2", "Q"), ("C", "P")], PROPS, "propositional")
            scenarios.append(("invalid", invalid, None, "INVALID", 0))
            malformed = make_ir([("P1", "P(a)"), ("C", "P")], PROPS, "propositional")
            scenarios.append(("unresolved", malformed, None, "UNRESOLVED", 2))
            unknown = make_ir([("P1", "P"), ("C", "Q")], PROPS, "propositional")
            scenarios.append(("unknown", unknown, UnknownSolver(), "UNKNOWN", 0))
            for name, data, solver, expected_status, expected_exit in scenarios:
                with self.subTest(cli_status=name):
                    source = source_for(data)
                    source_path = directory / f"{name}.txt"
                    input_path = directory / f"{name}.json"
                    output_path = directory / f"{name}-report.json"
                    source_path.write_text(source, encoding="utf-8")
                    input_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                    context = mock.patch.object(checker.Z3Backend, "solver", return_value=solver) if solver else nullcontext()
                    with context:
                        exit_code = checker.main([
                            "--source", str(source_path), "--argument", str(input_path),
                            "--output", str(output_path), "--max-finite-domain", "1",
                        ])
                    self.assertEqual(exit_code, expected_exit)
                    report = json.loads(output_path.read_text(encoding="utf-8"))
                    self.assertEqual(report["status"], expected_status)

    def test_cli_writes_complete_report(self):
        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(dir=root) as temporary:
            directory = Path(temporary)
            data = make_ir([("P1", "P"), ("P2", "P → Q"), ("C", "Q")], PROPS, "propositional")
            source = source_for(data)
            source_path = directory / "source.txt"
            input_path = directory / "input.json"
            output_path = directory / "report.json"
            source_path.write_text(source, encoding="utf-8")
            input_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            exit_code = checker.main([
                "--source", str(source_path), "--argument", str(input_path),
                "--output", str(output_path),
            ])
            self.assertEqual(exit_code, 0)
            report = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "VALID")
            self.assertEqual(report["schema_version"], "argument-check/v1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
