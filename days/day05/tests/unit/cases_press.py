"""Press tables: screen, button token, expected screen."""

PRESS_TEXT = """
0 3 3
3 3 33
12 45 1245
0 *11 0
123 *11 1353
118 /7 16
16 /7 2
1 /3 0
101 1->8 808
0 0->8 8
90 9->0 0
1212 12->345 345345
7 1->9 7
123 oct 173
173 oct 255
0 oct 0
8 oct 10
26 bksp 2
2 bksp 0
0 bksp 0
"""

CAPPED_TEXT = """
4096 *2 8192
8192 *2 8192
9999 9 9999
4096 oct 4096
999 9 9999
"""
