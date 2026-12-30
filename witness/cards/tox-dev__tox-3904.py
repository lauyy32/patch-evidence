"""tox/config/loader/ini/factor.py filter_for_env. A multiline selection must not include a continuation backslash on standalone matching factors."""
CASES=[('arm64','x86_64'),('x86_64','arm64'),('extra','other')]
def probe(case):
    from tox.config.loader.ini.factor import filter_for_env
    a,b=case
    got=filter_for_env(f'{a}: {a}\n{b}: {b}','py39-'+a)
    return got.strip(),a
