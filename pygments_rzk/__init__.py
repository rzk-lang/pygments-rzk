# -*- coding: utf-8 -*-
"""
    Rzk lexer
    ~~~~~~~~~

    Pygments lexer for Rzk language (of proof assistant for synthetic ∞-categories).

    The token inventory follows rzk/grammar/Syntax.cf in rzk-lang/rzk.

    :copyright: Copyright 2023-2026 Nikolai Kudasov
    :license: BSD 3, see LICENSE for details.
"""

import pygments.lexer
from pygments.lexer import bygroups, include
from pygments.token import (
    Comment, Generic, Keyword, Name, Operator, Punctuation, String, Text,
)

__all__ = ["RzkLexer"]


# VarIdentToken and HoleIdentToken share the same continuation characters.
IDENT_REST = r'\\;,#"\]\[)(}{><|\s'
IDENT = r'(?![-?!.])[^' + IDENT_REST + r'][^' + IDENT_REST + r']*'
MODALITY = r'(?:♭|♯|ᵒᵖ|_b|_#|_op|_id)'


def bounded(pattern):
    return r'(?<![^' + IDENT_REST + r'])(?:' + pattern + r')(?![^' + IDENT_REST + r'])'


def named_command(commands, role):
    # Inline snippets often contain only the command, without its argument.
    pattern = r'(#(?:' + commands + r'))(?=\s|$)(?:(\s+)(' + IDENT + r'))?'
    return pattern, bygroups(Name.Decorator, Text, role)


class RzkLexer(pygments.lexer.RegexLexer):
    name = 'Rzk'
    aliases = ['rzk']
    filenames = ['*.rzk']
    url = 'https://github.com/rzk-lang/rzk'

    tokens = {
        'root': [
            (r'\(', Punctuation, 'group'),
            include('common'),
            (IDENT, Name),
            (r'.', Text),
        ],
        # In (t : I | φ), the colon and bar must be at the same depth.
        # A match branch also uses a bar, and |-> starts a restriction body.
        'group': [
            (r'\)', Punctuation, '#pop'),
            (bounded(':'), Operator, ('#pop', 'parameter')),
            (bounded(':' + MODALITY), Name.Attribute, ('#pop', 'parameter')),
            include('root'),
        ],
        'parameter': [
            (r'\)', Punctuation, '#pop'),
            (r'\|(?!->|>)', Operator, ('#pop', 'tope')),
            include('root'),
        ],
        'tope': [
            (r'\(', Punctuation, '#push'),
            (r'\)', Punctuation, '#pop'),
            include('common'),
            (IDENT, String.Interpol),
            (r'.', Text),
        ],
        'common': [
            (r'\s+', Text),
            (r'--[^\n]*(?:\n|$)', Comment),
            (r'\{-', Comment.Multiline, 'block-comment'),

            named_command(r'lang|section|end', Name.Namespace),
            named_command(r'data', Name.Class),
            # mkdocs-plugin-rzk makes a definition anchor for every Name.Function.
            named_command(r'def|define|postulate', Name.Function),
            (r'#(?:assume|variables?|check|compute(?:-whnf|-nf)?|set-option|unset-option)(?=\s|$)',
             Name.Decorator),

            (r'"', String, 'string'),
            (r'\?[^' + IDENT_REST + r']*', Name.Label),

            # Special internal syntax: not for use in user code.
            (bounded(r'\$extract\$'), Generic.Error),

            (bounded(r'uses|as|let|in|mod|match|into|eliminate|compute|with'), Keyword),

            (bounded(r'U|CUBE|TOPE|Unit|1|2|II|𝕀|Sigma|Σ|∑'), Keyword.Type),
            (bounded(r'\*_1|\*₁|0_2|0₂|1_2|1₂|0_I|0ᵢ|1_I|1ᵢ|TOP|BOT|⊤|⊥|unit'),
             Name.Constant),
            (r'refl(?=_{)', Name.Builtin),
            (bounded(r'recOR|recBOT|idJ|refl|first|second|π₁|π₂|sup|inf|'
                     r'invᵒᵖ|uninvᵒᵖ|flipᵒᵖ|unflipᵒᵖ|'
                     r'inv_op|uninv_op|flip_op|unflip_op'),
             Name.Builtin),

            (bounded(r':?' + MODALITY), Name.Attribute),

            (r'=_{', Operator),
            (bounded(r':=|->|→|\|->|↦|===|≡|<=|≤|/\\|\\/|∧|∨|=>|⇒|'
                     r'⊔|⊓|×|=|:'),
             Operator),
            # The bracketed modal notation still occurs in older documents.
            (r'<\||\|>', Punctuation),
            (r'[*/\\|]', Operator),
            (r'[()\[\]{};,]', Punctuation),
            (r'_{', Punctuation),
        ],
        'string': [
            (r'\\.', String.Escape),
            (r'[^"\\]+', String),
            (r'"', String, '#pop'),
            (r'\\', String),
        ],
        # Non-nested block comments: `{- ... -}`.
        'block-comment': [
            (r'[^-}]+', Comment.Multiline),
            (r'-\}', Comment.Multiline, '#pop'),
            (r'[-}]', Comment.Multiline),
        ],
    }
