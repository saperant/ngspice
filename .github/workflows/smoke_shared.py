"""Load libngspice, solve a resistor divider's operating point, check the result."""

import ctypes
import sys

lib = ctypes.CDLL(sys.argv[1])

PRINT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
STAT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
EXIT = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p
)
BGRUN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)


class VecInfo(ctypes.Structure):
    _fields_ = [
        ("vname", ctypes.c_char_p),
        ("type", ctypes.c_int),
        ("flags", ctypes.c_short),
        ("realdata", ctypes.POINTER(ctypes.c_double)),
        ("compdata", ctypes.c_void_p),
        ("length", ctypes.c_int),
    ]


errors = []


def on_print(text, ident, user):
    line = text.decode(errors="replace")
    print(line)
    if line.startswith("stderr Error"):
        errors.append(line)
    return 0


callbacks = (
    PRINT(on_print),
    STAT(lambda text, ident, user: 0),
    EXIT(lambda status, unload, quit, ident, user: 0),
    BGRUN(lambda running, ident, user: 0),
)
lib.ngSpice_Init.argtypes = [PRINT, STAT, EXIT, ctypes.c_void_p, ctypes.c_void_p, BGRUN, ctypes.c_void_p]
lib.ngSpice_Circ.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
lib.ngSpice_Command.argtypes = [ctypes.c_char_p]
lib.ngGet_Vec_Info.argtypes = [ctypes.c_char_p]
lib.ngGet_Vec_Info.restype = ctypes.POINTER(VecInfo)

assert lib.ngSpice_Init(callbacks[0], callbacks[1], callbacks[2], None, None, callbacks[3], None) == 0

deck = [b"resistor divider", b"V1 1 0 10", b"R1 1 2 1k", b"R2 2 0 3k", b".end", None]
assert lib.ngSpice_Circ((ctypes.c_char_p * len(deck))(*deck)) == 0
assert lib.ngSpice_Command(b"op") == 0

info = lib.ngGet_Vec_Info(b"v(2)")
assert info, "no vector v(2)"
value = info.contents.realdata[0]
print(f"v(2) = {value}")
assert not errors, errors
assert abs(value - 7.5) < 1e-9, value
