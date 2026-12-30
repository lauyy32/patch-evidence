"""Issue 979 asks to reopen inline Kerchunk data. The pre-fix translator
recognizes string references, and writers.kerchunk prefixes binary base64.
Distinguish literal ASCII chunk bytes from encoded ones, including two
distinct chunk positions. Use the in-memory KerchunkJSONParser path only.
"""
CASES = [("literal", [[81, 85, 74, 68]]),
         ("encoded", [[0, 248], [130, 3]])]


def probe(case):
    import base64
    import json
    import obstore
    import xarray as xr
    from obspec_utils.registry import ObjectStoreRegistry
    from virtualizarr.parsers import KerchunkJSONParser
    mode, parts = case
    values = [v for part in parts for v in part]
    store = obstore.store.MemoryStore()
    meta = {"chunks":[len(parts[0])],"compressor":None,"dtype":"|u1","fill_value":None,
            "filters":None,"order":"C","shape":[len(values)],"zarr_format":2}
    refs = {".zgroup":'{"zarr_format":2}',"a/.zarray":json.dumps(meta),
            "a/.zattrs":'{"_ARRAY_DIMENSIONS":["x"]}'}
    for i, part in enumerate(parts):
        raw = bytes(part)
        refs[f"a/{i}"] = raw.decode("ascii") if mode == "literal" else "base64:" + base64.b64encode(raw).decode("ascii")
    store.put("refs.json",json.dumps({"version":1,"refs":refs}).encode())
    registry = ObjectStoreRegistry({"memory://":store})
    try:
        m = KerchunkJSONParser()("memory:///refs.json",registry=registry)
        with xr.open_zarr(m, chunks=None, consolidated=False, zarr_format=3, mask_and_scale=False) as ds:
            return ds["a"].values.tolist(), values
    except NotImplementedError as exc:
        if "inline" not in str(exc).lower():
            raise
        return "inline_unsupported", values
