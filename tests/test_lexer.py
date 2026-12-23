"""Tests for Rzk syntax highlighting and regressions in the Pygments lexer."""

from pathlib import Path

import pytest
from pygments.token import (
    Comment,
    Generic,
    Keyword,
    Name,
    Operator,
    Punctuation,
    String,
    Token,
)

from pygments_rzk import RzkLexer


FIXTURES = Path(__file__).parent / "fixtures"


def lex(src):
    return list(RzkLexer().get_tokens(src))


def _comment_text(tokens):
    return "".join(v for t, v in tokens if t is Comment.Multiline)


def test_line_comment():
    assert (Comment, "-- a line comment\n") in lex("-- a line comment\n")


def test_line_comment_at_eof():
    src = "-- no final newline"
    assert list(RzkLexer().get_tokens_unprocessed(src)) == [(0, Comment, src)]


def test_block_comment_single_line():
    assert _comment_text(lex("{- hello -}\n")) == "{- hello -}"


def test_block_comment_multi_line():
    src = "{- line one\nline two -}\n"
    assert _comment_text(lex(src)) == src.rstrip("\n")


def test_block_comment_with_inner_braces():
    src = "{- with {nested braces} inside -}\n"
    assert _comment_text(lex(src)) == src.rstrip("\n")


def test_lang_directive():
    src = "#lang rzk-1\n\n#data bool := false | true\n"
    tokens = lex(src)
    assert "".join(v for _, v in tokens) == src
    assert (Name.Decorator, "#lang") in tokens
    assert (Name.Namespace, "rzk-1") in tokens


@pytest.mark.parametrize(
    "directive",
    [
        "#check", "#compute", "#compute-whnf", "#compute-nf",
        "#set-option", "#unset-option", "#assume", "#variable", "#variables",
        "#def", "#define", "#postulate", "#data", "#section", "#end",
    ],
)
def test_directives(directive):
    assert (Name.Decorator, directive) in lex(f"{directive} foo\n")
    assert (Name.Decorator, directive) in lex(directive)
    assert (Name.Decorator, directive) in lex(f"  {directive} foo")


@pytest.mark.parametrize("directive", ["#def", "#define", "#postulate"])
def test_definition_names(directive):
    tokens = lex(f"{directive} foo : U\n")
    assert (Name.Function, "foo") in tokens


def test_command_prefix_is_not_a_command():
    assert not any(t is Name.Decorator for t, _ in lex("#checklist #endless"))


def test_data_name():
    assert (Name.Class, "nat") in lex("#data nat := zero | suc (n : nat)\n")


def test_section_names():
    src = "#section foo\n#end foo\n"
    tokens = lex(src)
    assert tokens.count((Name.Namespace, "foo")) == 2
    assert "".join(v for _, v in tokens) == src


def test_define_with_uses_clause():
    tokens = lex("#define foo uses (A x) : U\n")
    assert (Name.Function, "foo") in tokens
    assert (Keyword, "uses") in tokens


@pytest.mark.parametrize("ty", ["U", "CUBE", "TOPE", "Unit"])
def test_universe_types(ty):
    assert (Keyword.Type, ty) in lex(f"foo : {ty}\n")


@pytest.mark.parametrize("ty", ["1", "2", "II", "𝕀", "Sigma", "∑", "Σ"])
def test_cube_and_sigma_types(ty):
    assert (Keyword.Type, ty) in lex(f"foo : {ty} bar\n")


@pytest.mark.parametrize(
    "const",
    [
        "⊤", "⊥", "TOP", "BOT", "*_1", "*₁", "unit",
        "0_2", "0₂", "1_2", "1₂", "0_I", "0ᵢ", "1_I", "1ᵢ",
    ],
)
def test_constants(const):
    assert (Name.Constant, const) in lex(f" {const} \n")


@pytest.mark.parametrize(
    "fn",
    [
        "recOR", "recBOT", "idJ", "refl", "first", "second", "π₁", "π₂",
        "sup", "inf", "invᵒᵖ", "uninvᵒᵖ", "flipᵒᵖ", "unflipᵒᵖ",
        "inv_op", "uninv_op", "flip_op", "unflip_op",
    ],
)
def test_builtin_functions(fn):
    assert (Name.Builtin, fn) in lex(f"foo := {fn} x\n")


def test_refl_with_explicit_term():
    assert (Name.Builtin, "refl") in lex("refl_{x : A}\n")


@pytest.mark.parametrize(
    "op",
    [
        ":=", ":", "->", "→", "|->", "↦", "=_{", "=", "*", "×",
        "===", "≡", "<=", "≤", "/\\", r"\/", "∧", "∨", "=>", "⇒",
        "⊔", "⊓", "\\", "|", "/",
    ],
)
def test_operators(op):
    assert (Operator, op) in lex(f"x {op} y\n")


@pytest.mark.parametrize("keyword", ["uses", "as", "let", "in", "mod", "match", "into", "eliminate", "compute", "with"])
def test_keywords(keyword):
    assert (Keyword, keyword) in lex(f"foo {keyword} bar\n")


@pytest.mark.parametrize("first", ["let", "eliminate", "compute"])
def test_compound_keywords(first):
    second = {"let": "mod", "eliminate": "with", "compute": "with"}[first]
    tokens = lex(f"{first} {second}\n")
    assert (Keyword, first) in tokens
    assert (Keyword, second) in tokens


def test_keyword_prefix_inside_identifier():
    tokens = lex("match-into A.B covariant? is-refl\n")
    for name in ("match-into", "A.B", "covariant?", "is-refl"):
        assert (Name, name) in tokens
    assert not any(t is Keyword for t, _ in tokens)


@pytest.mark.parametrize("m", ["♭", "♯", "ᵒᵖ", "_b", "_#", "_op", "_id"])
def test_modalities(m):
    assert (Name.Attribute, m) in lex(f"foo : {m} A\n")


@pytest.mark.parametrize("m", ["♭", "♯", "ᵒᵖ", "_b", "_#", "_op", "_id"])
def test_modal_colons(m):
    assert (Name.Attribute, f":{m}") in lex(f"(x :{m} A)\n")


def test_extract_is_flagged_as_warning():
    assert (Generic.Error, "$extract$") in lex("foo := $extract$ ♭ x\n")


def test_anonymous_hole():
    assert (Name.Label, "?") in lex("foo := ?\n")


def test_named_hole_is_one_token():
    tokens = lex("foo := ?goal\n")
    assert (Name.Label, "?goal") in tokens
    assert not any(t is Name and v == "goal" for t, v in tokens)


@pytest.mark.parametrize("colon", [":", ":♭", ":_op"])
def test_shape_restriction_highlights_only_the_tope(colon):
    src = f"(t {colon} 2 | (t ≡ 0₂) ∨ (φ t ∧ ?goal)) → A"
    tokens = lex(src)
    assert [v for t, v in tokens if t is String.Interpol] == ["t", "φ", "t"]
    assert (Name.Constant, "0₂") in tokens
    assert (Operator, "≡") in tokens
    assert (Name.Label, "?goal") in tokens
    assert (Name, "A") in tokens


def test_match_branches_and_ascii_arrows_do_not_start_topes():
    src = "match x (left a ⇒ (a : A) | right b ⇒ b)\n(x : A [φ |-> a]) → B"
    tokens = lex(src)
    assert (Operator, "|->") in tokens
    assert not any(t is String.Interpol for t, _ in tokens)


def test_only_declarations_create_definition_anchors():
    src = "#def example (x : Unit) : x = x := refl\n#check mod ♭ unit : ♭ Unit\n"
    assert [v for t, v in lex(src) if t is Name.Function] == ["example"]


def test_legacy_modal_brackets():
    tokens = lex("<| ♭ | A |>")
    assert (Punctuation, "<|") in tokens
    assert (Punctuation, "|>") in tokens


def test_string_literal():
    tokens = lex('#set-option "name" = "value"\n')
    assert (String, '"') in tokens
    assert (String, "name") in tokens


def test_escaped_quote_does_not_end_string():
    src = '#set-option "name" = "a\\"b"\n'
    tokens = lex(src)
    assert (String.Escape, r'\"') in tokens
    assert "".join(v for _, v in tokens) == src


def test_lambda_abstraction():
    tokens = lex("foo := \\ x y -> z\n")
    assert (Operator, "\\") in tokens
    assert (Operator, "->") in tokens


def test_data_match_and_reascription_syntax():
    src = """#data nat := zero | suc (n : nat)
#define plus (n m : nat) : nat := match n (zero => m | suc k ih => suc ih)
  eliminate with ind-nat : (C : nat -> U) -> U
  compute with compute-nat : (C : nat -> U) -> U
"""
    tokens = lex(src)
    expected = [
        (Name.Decorator, "#data"),
        (Name.Class, "nat"),
        (Keyword, "match"),
        (Operator, "=>"),
        (Keyword, "eliminate"),
        (Keyword, "compute"),
        (Keyword, "with"),
    ]
    assert all(token in tokens for token in expected)


def test_non_builtin_unicode_symbols_are_plain_names():
    tokens = lex("𝒰 ⋆\n")
    assert (Name, "𝒰") in tokens
    assert (Name, "⋆") in tokens
    assert not any(t is Keyword.Type or t is Name.Constant for t, _ in tokens)


@pytest.mark.parametrize("fixture", ["common.rzk", "modalities.rzk", "block-comments.rzk"])
def test_fixture_produces_no_error_tokens(fixture):
    src = (FIXTURES / fixture).read_text(encoding="utf-8")
    tokens = list(RzkLexer().get_tokens_unprocessed(src))
    assert "".join(v for _, _, v in tokens) == src
    error_tokens = [(t, v) for _, t, v in tokens if t is Token.Error]
    assert error_tokens == [], f"unexpected Error tokens: {error_tokens!r}"


def test_block_comments_swallow_tricky_content():
    src = (FIXTURES / "block-comments.rzk").read_text(encoding="utf-8")
    tokens = lex(src)

    def count(tok_type, value):
        return sum(1 for t, v in tokens if t is tok_type and v == value)

    inside_only = [
        (Name.Decorator, "#lang"),
        (Name.Decorator, "#section"),
        (Name.Decorator, "#end"),
        (Name.Decorator, "#check"),
        (Keyword, "let"),
        (Keyword, "mod"),
        (Generic.Error, "$extract$"),
        (Keyword.Type, "CUBE"),
        (Keyword.Type, "TOPE"),
        (Keyword.Type, "Unit"),
        (Keyword.Type, "Sigma"),
        (Keyword.Type, "∑"),
        (Keyword.Type, "Σ"),
        (Name.Builtin, "recOR"),
        (Name.Builtin, "recBOT"),
        (Name.Builtin, "idJ"),
        (Name.Builtin, "invᵒᵖ"),
        (Name.Builtin, "flip_op"),
        (Name.Attribute, "♭"),
        (Name.Attribute, "♯"),
        (Name.Attribute, "ᵒᵖ"),
        (Name.Attribute, "_b"),
        (Name.Attribute, "_op"),
        (Operator, "==="),
        (Operator, "≡"),
        (Keyword, "as"),
        (Name.Label, "?"),
    ]
    leaked = [(t, v) for (t, v) in inside_only if count(t, v) > 0]
    assert leaked == [], f"leaked from block comments: {leaked!r}"

    assert count(Name.Decorator, "#define") == 1
    assert count(Name.Function, "real-define") == 1
    assert count(Keyword.Type, "U") == 1
    assert count(Name.Builtin, "refl") == 1


def test_modal_fixture_exercises_current_modal_features():
    src = (FIXTURES / "modalities.rzk").read_text(encoding="utf-8")
    types_and_values = set(lex(src))

    assert (Name.Attribute, ":♭") in types_and_values
    assert (Name.Attribute, ":ᵒᵖ") in types_and_values
    assert (Name.Attribute, "♭") in types_and_values
    assert (Name.Attribute, "♯") in types_and_values
    assert (Name.Attribute, "ᵒᵖ") in types_and_values
    assert (Keyword, "mod") in types_and_values
    assert (Keyword, "let") in types_and_values
    assert (Keyword, "in") in types_and_values
    assert not any(t is Punctuation and v in {"<|", "|>"} for t, v in types_and_values)
