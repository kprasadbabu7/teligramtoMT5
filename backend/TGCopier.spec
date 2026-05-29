# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_submodules

uvicorn_datas,   uvicorn_bins,   uvicorn_hiddens   = collect_all('uvicorn')
fastapi_datas,   fastapi_bins,   fastapi_hiddens   = collect_all('fastapi')
starlette_datas, starlette_bins, starlette_hiddens = collect_all('starlette')

a = Analysis(
    ['launcher.py'],
    pathex=['.'],
    binaries=uvicorn_bins + fastapi_bins + starlette_bins,
    datas=[
        # Only non-Python data — .py files are compiled into the binary below
        ('static', 'static'),
    ] + uvicorn_datas + fastapi_datas + starlette_datas,
    hiddenimports=[
        # Our own app modules (compiled, not readable as .py)
        'main', 'mt5_service', 'telegram_service', 'signal_parser', 'config',
        # uvicorn internals
        'uvicorn.logging',
        'uvicorn.loops', 'uvicorn.loops.auto', 'uvicorn.loops.asyncio',
        'uvicorn.protocols',
        'uvicorn.protocols.http', 'uvicorn.protocols.http.auto',
        'uvicorn.protocols.http.h11_impl',
        'uvicorn.protocols.websockets', 'uvicorn.protocols.websockets.auto',
        'uvicorn.protocols.websockets.websockets_impl',
        'uvicorn.lifespan', 'uvicorn.lifespan.on',
        # fastapi / starlette
        'fastapi', 'fastapi.staticfiles', 'fastapi.responses',
        'starlette.staticfiles', 'starlette.responses',
        # file serving
        'aiofiles', 'aiofiles.os', 'aiofiles.threadpool',
        # pydantic
        'pydantic', 'pydantic.v1',
        # other deps
        'colorlog', 'regex', 'dotenv',
        'telethon',
        'MetaTrader5', 'numpy', 'numpy.core', 'numpy.core._multiarray_umath',
        'h11', 'anyio', 'sniffio', 'certifi',
        'websockets', 'websockets.legacy',
    ] + uvicorn_hiddens + fastapi_hiddens + starlette_hiddens
      + collect_submodules('telethon')
      + collect_submodules('cryptography'),
    hookspath=[],
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'PIL', 'pandas', 'scipy'],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='TGCopier',
    debug=False,
    strip=False,
    upx=True,
    console=True,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='TGCopier',
)
