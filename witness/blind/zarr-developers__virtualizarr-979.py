"""The requested JSON round trip must recover loaded values embedded by
writers/kerchunk.py as one base64 chunk. Test a signed multibyte vector and
a 2D chunk with distinct axes via the parser tests' MemoryStore setup.
Use uncompressed arrays and no remote references.
"""
CASES = [
    (["t"], "<i2", [-3, 0, 1025]),
    (["y", "x"], "|u1", [[1, 2, 3], [7, 8, 9]]),
]

def probe(case):
    import base64
    import json
    import numpy as np
    import obstore
    import xarray as xr
    from obspec_utils.registry import ObjectStoreRegistry
    from virtualizarr.parsers import KerchunkJSONParser

    dims, dtype, values = case
    data = np.array(values, dtype=dtype)
    meta = {"chunks": data.shape, "shape": data.shape, "compressor": None,
            "dtype": dtype, "fill_value": None, "filters": None,
            "order": "C", "zarr_format": 2}
    key = "a/" + ".".join(["0"] * data.ndim)
    refs = {".zgroup": '{"zarr_format":2}', "a/.zarray": json.dumps(meta),
            "a/.zattrs": json.dumps({"_ARRAY_DIMENSIONS": dims}),
            key: "base64:" + base64.b64encode(data.tobytes()).decode()}
    store = obstore.store.MemoryStore()
    store.put("data.json", json.dumps({"version": 1, "refs": refs}).encode())
    registry = ObjectStoreRegistry({"memory://": store})
    expected = [dims, values]
    try:
        m = KerchunkJSONParser()("memory:///data.json", registry=registry)
        with xr.open_zarr(m, chunks=None, consolidated=False,
                          zarr_format=3, mask_and_scale=False) as ds:
            return [list(ds["a"].dims), ds["a"].values.tolist()], expected
    except NotImplementedError as exc:
        if "inline" not in str(exc).lower():
            raise
        return "inline_unsupported", expected
