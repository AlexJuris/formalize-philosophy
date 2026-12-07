#!/usr/bin/env python3
"""Parser for the deliberately small, explicit Unicode FOL notation.

This module has no third-party dependencies. It rejects undeclared symbols,
free variables, arity errors and ambiguous implicit quantifier scope instead of
trying to repair them silently.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable


class FormulaError(ValueError):
    def __init__(self, code: str, message: str, position: int | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.position = position

    def diagnostic(self, formula_id: str | None = None) -> dict[str, Any]:
        result: dict[str, Any] = {
            "severity": "error",
            "code": self.code,
            "message": self.message,
        }
        if formula_id is not None:
            result["formula_id"] = formula_id
        if self.position is not None:
            result["position"] = self.position
        return result


@dataclass(frozen=True)
class Symbol:
    name: str
    kind: str
    arity: int


@dataclass(frozen=True)
class Term:
    name: str
    args: tuple["Term", ...] = ()
    is_variable: bool = False


@dataclass(frozen=True)
class Formula:
    op: str
    args: tuple["Formula", ...] = ()
    name: str | None = None
    terms: tuple[Term, ...] = ()
    variable: str | None = None


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    position: int


@dataclass
class Parser:
    tokens: list[Token]
    symbols: dict[str, Symbol]
    index: int = 0
    scopes: list[dict[str, bool]] = field(default_factory=list)

    def current(self) -> Token:
        return self.tokens[self.index]

    def advance(self) -> Token:
        token = self.current()
        self.index += 1
        return token

    def accept(self, text: str) -> Token | None:
        if self.current().text == text:
            return self.advance()
        return None

    def expect(self, text: str) -> Token:
        token = self.accept(text)
        if token is None:
            found = self.current()
            raise FormulaError(
                "UNEXPECTED_TOKEN",
                f"位置 {found.position}：期望“{text}”，实际读到“{found.text}”。",
                found.position,
            )
        return token

    def expect_identifier(self) -> Token:
        token = self.current()
        if token.kind != "IDENT":
            raise FormulaError(
                "EXPECTED_IDENTIFIER",
                f"位置 {token.position}：此处需要变量或符号名，实际读到“{token.text}”。",
                token.position,
            )
        return self.advance()

    def is_bound(self, name: str) -> bool:
        return any(name in scope for scope in reversed(self.scopes))

    def declaration(self, name: str, position: int) -> Symbol:
        try:
            return self.symbols[name]
        except KeyError as exc:
            raise FormulaError(
                "UNDECLARED_SYMBOL",
                f"位置 {position}：符号“{name}”未在 signature 中声明。",
                position,
            ) from exc

    def parse(self) -> Formula:
        result = self.parse_iff()
        if self.current().kind != "EOF":
            token = self.current()
            raise FormulaError(
                "TRAILING_TOKENS",
                f"位置 {token.position}：公式结束后仍有“{token.text}”。请检查括号与运算符。",
                token.position,
            )
        return result

    def parse_iff(self) -> Formula:
        left = self.parse_implication()
        while self.accept("↔") is not None:
            left = Formula("iff", (left, self.parse_implication()))
        return left

    def parse_implication(self) -> Formula:
        left = self.parse_or()
        if self.accept("→") is not None:
            return Formula("imp", (left, self.parse_implication()))
        return left

    def parse_or(self) -> Formula:
        left = self.parse_and()
        while self.accept("∨") is not None:
            left = Formula("or", (left, self.parse_and()))
        return left

    def parse_and(self) -> Formula:
        left = self.parse_unary()
        while self.accept("∧") is not None:
            left = Formula("and", (left, self.parse_unary()))
        return left

    def parse_unary(self) -> Formula:
        if self.accept("¬") is not None:
            return Formula("not", (self.parse_unary(),))
        if self.current().text in {"∀", "∃"}:
            return self.parse_quantifier()
        return self.parse_atom()

    def parse_quantifier(self) -> Formula:
        quantifier = self.advance()
        variable_token = self.expect_identifier()
        variable = variable_token.text
        # Quantifiers bind exactly the following unary formula. Complex scopes
        # must use parentheses, so ∀x P(x) → Q(x) is never silently guessed.
        self.scopes.append({variable: True})
        try:
            body = self.parse_unary()
        finally:
            self.scopes.pop()
        return Formula(
            "forall" if quantifier.text == "∀" else "exists",
            (body,),
            variable=variable,
        )

    def parse_atom(self) -> Formula:
        if self.accept("(") is not None:
            body = self.parse_iff()
            self.expect(")")
            return body

        name_token = self.expect_identifier()
        name = name_token.text
        if self.current().text == "(":
            terms = self.parse_arguments()
            declaration = self.declaration(name, name_token.position)
            if self.accept("=") is not None:
                if declaration.kind != "function":
                    raise FormulaError(
                        "SYMBOL_KIND_MISMATCH",
                        f"位置 {name_token.position}：“{name}”声明为 {declaration.kind}，不能作为等式左侧的项函数。",
                        name_token.position,
                    )
                self.check_arity(declaration, len(terms), name_token.position)
                return Formula("eq", terms=(Term(name, terms), self.parse_term()))
            if declaration.kind != "predicate":
                raise FormulaError(
                    "SYMBOL_KIND_MISMATCH",
                    f"位置 {name_token.position}：“{name}”声明为 {declaration.kind}，不能作为谓词。",
                    name_token.position,
                )
            self.check_arity(declaration, len(terms), name_token.position)
            return Formula("pred", name=name, terms=terms)

        if self.accept("=") is not None:
            left = self.bare_term(name_token)
            right = self.parse_term()
            return Formula("eq", terms=(left, right))

        if self.is_bound(name):
            raise FormulaError(
                "VARIABLE_AS_FORMULA",
                f"位置 {name_token.position}：变量“{name}”不能单独作为公式。",
                name_token.position,
            )
        declaration = self.declaration(name, name_token.position)
        if declaration.kind != "proposition" or declaration.arity != 0:
            raise FormulaError(
                "SYMBOL_KIND_MISMATCH",
                f"位置 {name_token.position}：“{name}”不是零元命题符号；谓词必须带参数。",
                name_token.position,
            )
        return Formula("prop", name=name)

    def parse_arguments(self) -> tuple[Term, ...]:
        self.expect("(")
        args: list[Term] = []
        if self.accept(")") is not None:
            return ()
        while True:
            args.append(self.parse_term())
            if self.accept(")") is not None:
                return tuple(args)
            self.expect(",")

    def parse_term(self) -> Term:
        name_token = self.expect_identifier()
        if self.current().text == "(":
            args = self.parse_arguments()
            if self.is_bound(name_token.text):
                raise FormulaError(
                    "VARIABLE_AS_FUNCTION",
                    f"位置 {name_token.position}：绑定变量“{name_token.text}”不能作为函数。",
                    name_token.position,
                )
            declaration = self.declaration(name_token.text, name_token.position)
            if declaration.kind != "function":
                raise FormulaError(
                    "SYMBOL_KIND_MISMATCH",
                    f"位置 {name_token.position}：“{name_token.text}”声明为 {declaration.kind}，不能作为项函数。",
                    name_token.position,
                )
            self.check_arity(declaration, len(args), name_token.position)
            return Term(name_token.text, args)
        return self.bare_term(name_token)

    def bare_term(self, token: Token) -> Term:
        if self.is_bound(token.text):
            return Term(token.text, is_variable=True)
        if token.text not in self.symbols:
            raise FormulaError(
                "FREE_VARIABLE",
                f"位置 {token.position}：“{token.text}”既未绑定，也未声明为常量；公式不得含自由变量或未声明常量。",
                token.position,
            )
        declaration = self.symbols[token.text]
        if declaration.kind != "constant" or declaration.arity != 0:
            raise FormulaError(
                "SYMBOL_KIND_MISMATCH",
                f"位置 {token.position}：“{token.text}”不是零元常量，不能作为项。",
                token.position,
            )
        return Term(token.text)

    @staticmethod
    def check_arity(declaration: Symbol, actual: int, position: int) -> None:
        if declaration.arity != actual:
            raise FormulaError(
                "ARITY_MISMATCH",
                f"位置 {position}：“{declaration.name}”声明元数为 {declaration.arity}，实际参数为 {actual}。",
                position,
            )


def tokenize(expression: str) -> list[Token]:
    tokens: list[Token] = []
    index = 0
    operators = set("∀∃¬∧∨→↔=(),")
    while index < len(expression):
        char = expression[index]
        if char.isspace():
            index += 1
            continue
        if char in operators:
            tokens.append(Token(char, char, index))
            index += 1
            continue
        if char.isalpha() or char == "_":
            start = index
            index += 1
            while index < len(expression) and (
                expression[index].isalnum() or expression[index] == "_"
            ):
                index += 1
            tokens.append(Token("IDENT", expression[start:index], start))
            continue
        raise FormulaError(
            "UNEXPECTED_TOKEN",
            f"位置 {index}：不支持字符“{char}”。请使用声明的符号和 ∀ ∃ ¬ ∧ ∨ → ↔ = ( ) ,。",
            index,
        )
    tokens.append(Token("EOF", "<公式末尾>", len(expression)))
    return tokens


def make_symbol_table(signature: Iterable[dict[str, Any]]) -> dict[str, Symbol]:
    table: dict[str, Symbol] = {}
    for entry in signature:
        name = entry["symbol"]
        kind = entry["kind"]
        arity = entry["arity"]
        if kind in {"constant", "proposition", "sort"} and arity != 0:
            raise FormulaError(
                "INVALID_SIGNATURE",
                f"“{name}”是 {kind}，声明元数必须为 0。",
            )
        if kind in {"predicate", "function"} and arity < 1:
            raise FormulaError(
                "INVALID_SIGNATURE",
                f"“{name}”是 {kind}，当前 IR 要求元数至少为 1；零元命题请使用 proposition。",
            )
        table[name] = Symbol(name, kind, arity)
    return table


def parse_formula(expression: str, signature: Iterable[dict[str, Any]]) -> Formula:
    signature_list = list(signature)
    return Parser(tokenize(expression), make_symbol_table(signature_list)).parse()


def contains_first_order_structure(node: Formula) -> bool:
    if node.op in {"pred", "eq", "forall", "exists"}:
        return True
    return any(contains_first_order_structure(child) for child in node.args)


def validate_propositional(node: Formula) -> None:
    if contains_first_order_structure(node):
        raise FormulaError(
            "LOGIC_MISMATCH",
            "logic.system 声明为 propositional，但公式含量词、谓词或等式；请改用 fol。",
        )
    for child in node.args:
        validate_propositional(child)
