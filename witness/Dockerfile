FROM python:3.12-slim
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 PIP_ONLY_BINARY=:all:
RUN python -m pip install -q --retries 2 pytest packaging requests pydantic pydantic-settings click rich PyYAML jinja2 numpy scipy pandas attrs typing_extensions anyio trio httpx tqdm filelock platformdirs fsspec hf-xet typer python-dateutil jsonschema tomli tomli-w certifi markupsafe cachetools
RUN python -m pip install -q --retries 2 tox sqlfluff sqlparse python-dotenv marshmallow ytmusicapi 'huggingface-hub<2' scim2-models wtforms isort build canvasapi loguru param pillow psd-tools
