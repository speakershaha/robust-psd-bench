"""Windows CUDA driver smoke check: allocate, fill, and read back 256 bytes."""
import ctypes as c
import json
import sys

if sys.platform != "win32":
    raise SystemExit("This probe uses the Windows CUDA driver")
driver = c.WinDLL("nvcuda.dll")


def call(name, types, *args):
    fn = getattr(driver, name)
    fn.argtypes, fn.restype = types, c.c_int
    status = fn(*args)
    if status:
        raise RuntimeError(f"{name} returned CUDA status {status}")


ptr, dev, ctx = c.c_uint64(), c.c_int(), c.c_void_p()
call("cuInit", [c.c_uint], 0)
call("cuDeviceGet", [c.POINTER(c.c_int), c.c_int], c.byref(dev), 0)
call("cuCtxCreate_v2", [c.POINTER(c.c_void_p), c.c_uint, c.c_int], c.byref(ctx), 0, dev)
try:
    call("cuMemAlloc_v2", [c.POINTER(c.c_uint64), c.c_size_t], c.byref(ptr), 256)
    try:
        call("cuMemsetD8_v2", [c.c_uint64, c.c_ubyte, c.c_size_t], ptr, 0x5A, 256)
        buf = (c.c_ubyte * 256)()
        call("cuMemcpyDtoH_v2", [c.c_void_p, c.c_uint64, c.c_size_t], buf, ptr, 256)
        assert bytes(buf) == bytes([0x5A]) * 256
    finally:
        call("cuMemFree_v2", [c.c_uint64], ptr)
finally:
    call("cuCtxDestroy_v2", [c.c_void_p], ctx)
print(json.dumps({"driver_api": "CUDA", "device_ordinal": 0, "write_read_bytes": 256,
                  "verified": True}))
