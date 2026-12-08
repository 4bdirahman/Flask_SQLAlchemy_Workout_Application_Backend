"""Let the pinned Werkzeug 2.2 release import on Python 3.14 and newer.

Werkzeug 2.2 builds route functions with ast.Str. That node was removed
in Python 3.14, while this lab still requires Werkzeug 2.2.2.
"""

import ast
import sys


def install():
    if sys.version_info < (3, 14) or hasattr(ast, "Str"):
        return

    class _LegacyStr(ast.Constant):
        def __init__(self, value=None, s=None, kind=None):
            if s is not None:
                value = s
            super().__init__(value, kind)
            self.s = value

    ast.Str = _LegacyStr


install()
