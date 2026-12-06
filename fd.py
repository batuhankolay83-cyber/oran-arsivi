"""football-data.co.uk guncel sezon dosyalarini indirir (anahtar gerekmez). Motorun 'piyasa hafizasi' reytingi (deney 27) icin
oynanmis maclarin 1X2 ve alt/ust oranlarini taze tutar. Cikti: fd/<sezon>/<lig>.csv"""
import datetime, pathlib, time, urllib.request
LIG = ['E0', 'E1', 'E2', 'E3', 'SP1', 'I1', 'D1', 'F1', 'P1', 'T1', 'SC0', 'B1']
t = datetime.date.today(); y = (t.year if t.month >= 7 else t.year - 1) % 100; sezon = '%02d%02d' % (y, (y + 1) % 100)
hedef = pathlib.Path('fd') / sezon; hedef.mkdir(parents=True, exist_ok=True)
for lig in LIG:
    try:
        rq = urllib.request.Request('https://www.football-data.co.uk/mmz4281/%s/%s.csv' % (sezon, lig), headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) oran-arsivi'})
        b = urllib.request.urlopen(rq, timeout=40).read(); bas = b[:8].lstrip(b'\xef\xbb\xbf'); n = b.count(b'\n')
        if bas.startswith(b'Div') and n >= 2: (hedef / (lig + '.csv')).write_bytes(b); print(lig, 'satir', n)
        else: print(lig, 'beklenmeyen icerik, yazilmadi')
    except Exception as e: print(lig, 'indirilemedi:', type(e).__name__)
    time.sleep(2)
