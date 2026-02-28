# Regex → NFA → DFA → Lexer → Parser

A Python implementation of the classic compiler frontend pipeline — from regular expressions all the way to a CYK parser for lambda expressions. Built for the Formal Languages & Automata course.

## What it does

**Stage 1 — Automata**

Takes a regex string and converts it step by step:

1. Parses the regex into a tree using the shunting-yard algorithm
2. Converts the tree to an NFA via Thompson's construction
3. Converts the NFA to a DFA via subset construction
4. Minimizes the DFA using the table-filling method

Supported regex syntax:
- Standard operators: `*`, `+`, `?`, `|`, concatenation, grouping with `()`
- Character classes: `[a-z]`, `[A-Z]`, `[0-9]`
- Epsilon: `eps`
- Escaped characters: `\*`, `\ ` (space), etc.

**Stage 2 — Lexer + Parser**

Builds a lexer from a list of `(token, regex)` pairs. It combines all the NFAs into one, runs subset construction, then uses the resulting DFA to tokenize input using the longest-match rule. Ties between tokens go to whichever appears first in the spec.

On top of the lexer there's a CYK parser that takes a grammar in Chomsky Normal Form and returns a parse tree.

## Project structure

```
src/
├── Regex.py       # regex parsing + Thompson's construction
├── NFA.py         # NFA with epsilon closure + subset construction
├── DFA.py         # DFA with accept() + minimize()
├── Lexer.py       # lexer built from a token spec
├── Grammar.py     # CYK parsing
├── Parser.py      # ties lexer + grammar together
└── ParseTree.py   # parse tree with pretty printing
```

## Usage

**DFA directly:**
```python
from src.Regex import parse_regex

dfa = parse_regex("ab+c*").thompson().subset_construction().minimize()
print(dfa.accept("abbc"))   # True
print(dfa.accept("ac"))     # False
```

**Lexer:**
```python
from src.Lexer import Lexer

spec = [
    ("NUMBER", "[0-9]+"),
    ("PLUS", "\+"),
    ("SPACE", "\ "),
]

lexer = Lexer(spec)
print(lexer.lex("12 + 34"))
# [('NUMBER', '12'), ('SPACE', ' '), ('PLUS', '+'), ('SPACE', ' '), ('NUMBER', '34')]
```

**Parser:**
```python
from src.Grammar import Grammar
from src.Lexer import Lexer
from src.Parser import Parser

grammar = Grammar.fromFile("grammar_lambda.txt")
lexer = Lexer(...)  # load from lexer_spec.json
parser = Parser(lexer, grammar)

print(parser.parse("\x.x"))
```

**Lexer error format:**
```
No viable alternative at character 3, line 0
No viable alternative at character EOF, line 2
```

## Running tests

```bash
python3.12 -m unittest
```

## Notes

- The grammar must be in CNF. Any nonterminals created during CNF conversion should be prefixed with `int_` — the parse tree printer skips those to keep output readable.
- The minimizer uses table-filling (not Hopcroft), which is fine for the sizes we're dealing with here.
- States in the DFA post-subset-construction are `frozenset`s of NFA states. `remap_states` converts them to integers if you need cleaner output.
