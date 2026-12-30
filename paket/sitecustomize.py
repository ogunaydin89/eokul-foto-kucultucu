# "eOkul Foto Kucultucu.exe" is Python's own signed pythonw.exe under another name. When it is opened, this starts the app.
import os
import sys

sys.path[:] = [p for p in sys.path if p.lower().startswith(sys.prefix.lower())]          # only the packages in this folder
if os.path.basename(sys.executable).lower().startswith('eokul'):
    try:
        import runpy
        runpy.run_path(os.path.join(os.path.dirname(sys.executable), 'main.py'), run_name='__main__')
    except Exception as e:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, f'Program açılamadı:\n\n{type(e).__name__}: {e}', 'e-Okul Fotoğraf Küçültücü', 0x10)
    os._exit(0)
