"""Read a tiny inline Kerchunk reference with the documented MemoryStore and
KerchunkJSONParser path from test_parsers/test_kerchunk.py. Expect data itself
after xarray loading. Restrict to uncompressed nonempty v2 uint8 arrays."""
CASES = [([1,2,3],), ([4],), ([255,1,128],), ([10,20,30,40],)]
def probe(case):
    import base64
    import json
    import obstore
    import xarray as xr
    from obspec_utils.registry import ObjectStoreRegistry
    from virtualizarr.parsers import KerchunkJSONParser
    values = case[0]
    store = obstore.store.MemoryStore()
    meta = {"chunks":[len(values)],"compressor":None,"dtype":"|u1","fill_value":None,
            "filters":None,"order":"C","shape":[len(values)],"zarr_format":2}
    refs = {".zgroup":'{"zarr_format":2}',"a/.zarray":json.dumps(meta),
            "a/.zattrs":'{"_ARRAY_DIMENSIONS":["x"]}',"a/0":"base64:"+base64.b64encode(bytes(values)).decode()}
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
