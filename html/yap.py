"""Builds eOkul_Foto_Kucultucu.html, one file with the face model inside, from sablon.html and yuz.js."""
import json
import os
import xml.etree.ElementTree as ET
here = os.path.dirname(os.path.abspath(__file__))
def read(name): return open(os.path.join(here, name), encoding='utf-8').read()
def num(v): v = float(v); return int(v) if v == int(v) else float(f'{v:.9g}')
c = ET.fromstring(read('../haarcascade_frontalface_default.xml')).find('cascade')
assert c.findtext('height').strip() == c.findtext('width').strip() == '24'
f = [[num(v) for r in x.find('rects') for v in r.text.split()] for x in c.find('features')]
assert all(x.find('tilted') is None or x.findtext('tilted').strip() == '0' for x in c.find('features'))
s = []
for st in c.find('stages'):
    t = []
    for wc in st.find('weakClassifiers'):
        n, l = wc.findtext('internalNodes').split(), wc.findtext('leafValues').split()
        assert len(n) == 4 and len(l) == 2
        t += [int(n[2]), num(n[3]), num(l[0]), num(l[1])]
    s.append([num(st.findtext('stageThreshold')), t])
model_notice = read('../haarcascade_frontalface_default.xml').split('<!--', 1)[1].split('-->', 1)[0].strip('\n')
notice = f'''
e-Okul Fotoğraf Küçültücü. Copyright (c) 2026 Ogün Aydın. MIT License.
https://github.com/ogunaydin89/eokul-foto-kucultucu

The face finder in this page follows OpenCV's CascadeClassifier (https://opencv.org, Apache License 2.0).
Its face model is OpenCV's haarcascade_frontalface_default, with this notice:

{model_notice}

The license of OpenCV:

{read('../paket/lisanslar/OpenCV_Apache-2.0.txt').strip()}
'''
assert '--' not in notice
page = read('sablon.html').replace('<!--NOTICE-->', '<!--' + notice + '-->').replace('/*MODEL*/', json.dumps({'f': f, 's': s}, separators=(',', ':'))).replace('/*FACE*/', read('yuz.js'))
with open(os.path.join(here, '..', 'eOkul_Foto_Kucultucu.html'), 'w', encoding='utf-8', newline='\n') as out: out.write(page)
print(len(f), 'features,', len(s), 'stages,', round(len(page.encode()) / 1024), 'KB')
