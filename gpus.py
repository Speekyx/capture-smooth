"""Graphics cards as DirectX (DXGI) numbers them: the same order DirectML uses for its device_id.

A PC with an AMD Ryzen 7000/9000 or an Intel processor often has two graphics cards: the one in the processor
and the real one (Radeon RX, Arc, GeForce). DirectML takes adapter 0 by default, which is the card driving the
main screen: if the screen is plugged into the motherboard, the AI would run on the processor's graphics, ten
times slower. best_adapter() picks the card with the most dedicated video memory instead.
"""
import ctypes
import os
from ctypes import POINTER, byref, c_size_t, c_uint, c_void_p, c_wchar

DXGI_ADAPTER_FLAG_SOFTWARE = 2
VENDORS = {0x1002: "AMD", 0x10DE: "NVIDIA", 0x8086: "Intel", 0x1414: "Microsoft"}


class LUID(ctypes.Structure):
    _fields_ = [("LowPart", c_uint), ("HighPart", ctypes.c_int)]


class DXGI_ADAPTER_DESC1(ctypes.Structure):
    _fields_ = [("Description", c_wchar * 128), ("VendorId", c_uint), ("DeviceId", c_uint),
                ("SubSysId", c_uint), ("Revision", c_uint), ("DedicatedVideoMemory", c_size_t),
                ("DedicatedSystemMemory", c_size_t), ("SharedSystemMemory", c_size_t),
                ("AdapterLuid", LUID), ("Flags", c_uint)]


class GUID(ctypes.Structure):
    _fields_ = [("Data1", c_uint), ("Data2", ctypes.c_ushort), ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8)]


IID_IDXGIFactory1 = GUID(0x770AAE78, 0xF26F, 0x4DBA, (ctypes.c_ubyte * 8)(0xA8, 0x29, 0x25, 0x3C, 0x83, 0xD1, 0xB3, 0x87))


def _method(obj, index, restype, *argtypes):
    """COM method number index of the object (pointer to a pointer to its function table)."""
    vtbl = ctypes.cast(obj, POINTER(POINTER(c_void_p))).contents
    return ctypes.WINFUNCTYPE(restype, c_void_p, *argtypes)(vtbl[index])


def adapters():
    """[(index, name, vendor, dedicated video memory in bytes, software)] in DirectML's device_id order."""
    dxgi = ctypes.WinDLL("dxgi")
    factory = c_void_p()
    if dxgi.CreateDXGIFactory1(byref(IID_IDXGIFactory1), byref(factory)) != 0:
        return []
    out = []
    try:
        i = 0
        while i < 16:
            adapter = c_void_p()
            # IDXGIFactory1::EnumAdapters1 (slot 12); stops with DXGI_ERROR_NOT_FOUND
            if _method(factory, 12, ctypes.c_long, c_uint, POINTER(c_void_p))(
                    factory, i, byref(adapter)) != 0:
                break
            desc = DXGI_ADAPTER_DESC1()
            _method(adapter, 10, ctypes.c_long, POINTER(DXGI_ADAPTER_DESC1))(adapter, byref(desc))  # GetDesc1
            _method(adapter, 2, c_uint)(adapter)  # Release
            out.append((i, desc.Description, VENDORS.get(desc.VendorId, f"{desc.VendorId:04x}"),
                        int(desc.DedicatedVideoMemory), bool(desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE)))
            i += 1
    finally:
        _method(factory, 2, c_uint)(factory)
    return out


def best_adapter():
    """(device_id, name) for DirectML: CAPTURE_SMOOTH_GPU (number or part of the name) if set, otherwise the
    hardware card with the most dedicated video memory. (0, "") if DXGI cannot be read."""
    try:
        found = [a for a in adapters() if not a[4]]
    except Exception:
        return 0, ""
    if not found:
        return 0, ""
    wanted = os.environ.get("CAPTURE_SMOOTH_GPU", "").strip()
    if wanted:
        for a in found:
            if wanted.isdigit() and a[0] == int(wanted) or not wanted.isdigit() and wanted.lower() in a[1].lower():
                return a[0], a[1]
    best = max(found, key=lambda a: a[3])
    return best[0], best[1]


if __name__ == "__main__":
    for a in adapters():
        print(f"{a[0]}: {a[1]} ({a[2]}, {a[3] / 2**30:.1f} Go{', logiciel' if a[4] else ''})")
    print("Choisie pour l'IA :", best_adapter())
