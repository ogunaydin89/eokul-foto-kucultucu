"""Makes a new ready-to-run zip out of an earlier one: python paketle.py eski.zip yeni.zip

The earlier zip gives Python and the packages; the program's own files are taken from here.
"""
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = 'eOkul_Foto_Kucultucu/'
OURS = {TOP + n: n for n in ('main.py', 'foto.py', 'LICENSE', 'haarcascade_frontalface_default.xml', 'eOkul_Foto_Kucultucu.html')}
OURS[TOP + 'OKU_BENI.txt'] = 'paket/OKU_BENI.txt'
OURS[TOP + 'python_runtime/Lib/site-packages/sitecustomize.py'] = 'paket/sitecustomize.py'
OURS.update({TOP + 'lisanslar/' + n: 'paket/lisanslar/' + n for n in sorted(os.listdir(os.path.join(HERE, 'paket', 'lisanslar')))})

old, new = sys.argv[1:3]
with zipfile.ZipFile(old) as source, zipfile.ZipFile(new, 'x', zipfile.ZIP_DEFLATED) as target:
    for name in source.namelist():
        if name not in OURS:
            target.writestr(name, source.read(name), zipfile.ZIP_DEFLATED)
    for name, path in OURS.items():
        target.write(os.path.join(HERE, path), name)
print(new, round(os.path.getsize(new) / 1e6), 'MB')
