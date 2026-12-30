"""Issue explicitly requires missing name, bind guidance and extra record syntax for both modes."""
CASES=[('missing',False),('nonexistent',True),('custom',True),('colorcode',False)]
def probe(case):
    from loguru import logger
    from contextlib import redirect_stderr
    import io
    name,catch=case
    logger.remove()
    stream=io.StringIO()
    with redirect_stderr(stream):
        try:
            n=logger.add(lambda m:None,format='{'+name+'}',catch=catch)
            logger.info('sample')
            msg=stream.getvalue()
            kind='handled'
        except KeyError as e:
            msg=str(e)
            kind='KeyError'
        finally:
            logger.remove()
    return [kind,name in msg,'bind' in msg,'extra[' in msg],['handled' if catch else 'KeyError',True,True,True]
