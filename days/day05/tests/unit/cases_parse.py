"""Token tables for the parsing tests: one row per case, words separated by spaces."""

SYMBOLIC_TEXT = """
oct yes
bksp yes
1->9 yes
*7 no
5 no
"""

SYMBOLIC_KIND_TEXT = """
oct OCTAL
bksp BACKSPACE
12->3 REPLACE
"""

CLASSIFY_TEXT = """
*11 MULTIPLY
/7 DIVIDE
42 APPEND
oct OCTAL
0->8 REPLACE
"""

OPERAND_TEXT = """
REPLACE 12->345 12 345
REPLACE 1->2->3 1 2->3
MULTIPLY *11 11 *11
DIVIDE /7 7 /7
APPEND 3 3 3
OCTAL oct oct oct
"""

PARSE_TEXT = """
3 APPEND 3 3
*11 MULTIPLY 11 *11
/7 DIVIDE 7 /7
1->8 REPLACE 1 8
oct OCTAL oct oct
bksp BACKSPACE bksp bksp
"""
