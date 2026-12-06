"""Oran toplayici (OddsPapi v4). Herkese acik 'oran-arsivi' deposunda GitHub Actions ile calisir; anahtar ODDSPAPI_KEY gizli degerinden gelir.
Anahtar adres satirinda gittigi icin hicbir adres ya da ham hata metni yazdirilmaz: yalnizca uc nokta adi, parametreler (anahtarsiz) ve durum kodu.

Kipler:
  kesif : hesap, burolar, ligler, pazarlar, Premier Lig fiksturu, bir bitmis macin oran gecmisi. Ham cevaplar ham/kesif/. ~7 istek.
  arsiv : 13 lig icin bitmis maclarin Pinnacle (+ bet365, unibet) fiyat gecmisi; yalnizca secili pazarlar. Kaldigi yerden devam eder.
          Kota: ligler + pazarlar + lig basina fikstur = ~15 istek; gecmis oran cagrilari kota disi (belgeye gore).
Belgeden (arastirma/GEMINI-2026-12-06-oddspapi-belge-ozeti.md, koordinator kismen dogruladi): Pinnacle slug 'pinnacle+30'; hiz sinirlari: fixtures 2 sn,
historical-odds 5 sn, digerleri 1 sn; historical-odds cagri basina en cok 3 buro, Ocak 2026'dan beri, ucretsiz pakette yalnizca statusId=2.
Cevap: bookmakers[slug].markets[marketId].outcomes[outcomeId].players[playerId] = [{createdAt, price, limit, active}, ...]."""
import gzip, json, os, re, sys, time, urllib.request, urllib.parse, urllib.error

TABAN = 'https://api.oddspapi.io/v4'; KEY = os.environ.get('ODDSPAPI_KEY', ''); SON = {}; T0 = time.time()
BEKLE = {'/historical-odds': 5.3, '/fixtures': 2.2, '/settlements': 2.2}
LIGLER = {'E0': ('england', r'^premier league$'), 'E1': ('england', r'^championship$'), 'E2': ('england', r'^league one$'), 'E3': ('england', r'^league two$'), 'SP1': ('spain', r'^la ?liga$'), 'I1': ('italy', r'^serie a$'),
          'D1': ('germany', r'^bundesliga$'), 'D2': ('germany', r'^2\. ?bundesliga$'), 'F1': ('france', r'^ligue 1$'), 'P1': ('portugal', r'^(liga portugal|primeira liga)$'), 'T1': ('turk', r'^s[uü]per lig$'),
          'B1': ('belgium', r'^(pro league|first division a|jupiler pro league)$'), 'SC0': ('scotland', r'^premiership$')}
PAZAR_TURLERI = {'totals-corners', 'spreads-corners', 'totals-bookings', 'spreads-bookings', '1x2-bookings', 'teamtotals-corners-team1', 'teamtotals-corners-team2', 'teamtotals-bookings-team1', 'teamtotals-bookings-team2', '1x2', 'totals'}


def cagir(uc, **p):
    """Doner: (durum kodu, cozulmus JSON ya da None). 429'da bekleyip en cok 3 kez dener."""
    for deneme in range(4):
        time.sleep(max(0, SON.get(uc, 0) + BEKLE.get(uc, 1.1) - time.time())); q = dict(p); q['apiKey'] = KEY; kod, veri = 0, None
        try:
            with urllib.request.urlopen(urllib.request.Request(TABAN + uc + '?' + urllib.parse.urlencode(q), headers={'accept': 'application/json'}), timeout=90) as r:
                kod = r.status; veri = json.loads(r.read().decode('utf-8', 'replace'))
        except urllib.error.HTTPError as e:
            kod = e.code
            try: veri = json.loads(e.read().decode('utf-8', 'replace'))
            except Exception: veri = None
        except Exception as e:
            kod = -1; veri = {'hata': type(e).__name__}
        SON[uc] = time.time()
        if kod != 429: break
        time.sleep(6 + 3 * deneme)
    if uc != '/historical-odds' or kod != 200: print('cagri', uc, p, '->', kod, flush=True)
    return kod, veri


def yaz(yol, veri, sikistir=False):
    os.makedirs(os.path.dirname(yol), exist_ok=True); s = json.dumps(veri, ensure_ascii=False, separators=(',', ':') if sikistir else None, indent=None if sikistir else 1)
    if KEY and KEY in s: s = s.replace(KEY, '***')
    if sikistir:
        with gzip.open(yol, 'wt', encoding='utf-8') as f: f.write(s)
    else: open(yol, 'w', encoding='utf-8').write(s[:5_000_000])


def oku(yol):
    try: return json.load(open(yol, encoding='utf-8'))
    except Exception: return None


def liste(v): return v if isinstance(v, list) else (list(v.values()) if isinstance(v, dict) else [])


def kesif():
    oz = {}
    for ad, uc, p in (('hesap', '/account', {}), ('burolar', '/bookmakers', {}), ('ligler', '/tournaments', {'sportId': 10}), ('pazarlar', '/markets', {})):
        kod, v = cagir(uc, **p); yaz('ham/kesif/%s.json' % ad, v); oz[ad] = kod
    kod, fx = cagir('/fixtures', tournamentId=17, statusId=2); oz['fikstur_pl_bitmis'] = [kod, len(liste(fx))]; yaz('ham/kesif/fikstur_pl.json', liste(fx)[:300])
    if liste(fx): oz['fikstur_tarih_araligi'] = [min(f.get('startTime', '') for f in liste(fx)), max(f.get('startTime', '') for f in liste(fx))]
    son = sorted(liste(fx), key=lambda f: f.get('startTime', ''))[-1:] ; fid = son[0].get('fixtureId') if son else None; oz['ornek_mac'] = son[0] if son else None
    if fid:
        kod, v = cagir('/historical-odds', fixtureId=fid, bookmakers='pinnacle+30'); oz['gecmis_oran'] = kod; yaz('ham/kesif/gecmis_oran_ornek.json', v)
        try:
            mk = next(iter(v['bookmakers'].values()))['markets']; pz = {str(m['marketId']): m for m in liste(oku('ham/kesif/pazarlar.json')) if isinstance(m, dict)}
            oz['gelen_pazar_sayisi'] = len(mk); say = {}
            for k in mk: t = pz.get(str(k), {}).get('marketType', '?'); say[t] = say.get(t, 0) + 1
            oz['gelen_pazar_turleri'] = say; oz['korner_kart_geldi_mi'] = {t: say.get(t, 0) for t in ('totals-corners', 'totals-bookings', 'spreads-corners', 'teamtotals-corners-team1')}
        except Exception as e: oz['gecmis_oran_okuma'] = type(e).__name__
    yaz('ham/kesif/OZET.json', oz); print('kesif bitti:', json.dumps({k: v for k, v in oz.items() if k != 'ornek_mac'}, ensure_ascii=False))


def arsiv(dakika=300):
    kod, tl = cagir('/tournaments', sportId=10); esl, bulunamayan = {}, []
    for kodu, (ulke, desen) in LIGLER.items():
        ad = [t for t in liste(tl) if isinstance(t, dict) and ulke in (str(t.get('categoryName', '')) + ' ' + str(t.get('categorySlug', ''))).lower() and re.match(desen, str(t.get('tournamentName', '')).strip().lower())]
        (esl.__setitem__(kodu, ad[0]) if ad else bulunamayan.append(kodu))
    yaz('ham/ligler_eslesme.json', {'eslesen': esl, 'bulunamayan': bulunamayan, 'ulke_adaylari': sorted({str(t.get('categoryName')) for t in liste(tl) if isinstance(t, dict)})[:400]})
    kod, pz = cagir('/markets'); sec = {str(m['marketId']): {'tur': m.get('marketType'), 'cizgi': m.get('handicap'), 'donem': m.get('period'), 'secenek': {str(o.get('outcomeId')): o.get('outcomeName') for o in m.get('outcomes', [])}}
                                       for m in liste(pz) if isinstance(m, dict) and m.get('sportId') == 10 and m.get('marketType') in PAZAR_TURLERI and m.get('period') in ('fulltime', 'result') and not m.get('playerProp')}
    yaz('ham/pazarlar_secili.json', sec); print('lig', len(esl), 'bulunamayan', bulunamayan, '| secili pazar', len(sec), flush=True)
    kod, bk = cagir('/bookmakers'); slug = ['pinnacle+30'] + [s for s in ('bet365', 'unibet') if any(isinstance(b, dict) and b.get('slug') == s for b in liste(bk))]
    ozet = {'burolar': slug, 'ligler': {}}
    for kodu, t in esl.items():
        kod, fx = cagir('/fixtures', tournamentId=t['tournamentId'], statusId=2); fx = sorted(liste(fx), key=lambda f: f.get('startTime', ''), reverse=True)
        yaz('ham/fikstur/%s.json' % kodu, [{k: f.get(k) for k in ('fixtureId', 'startTime', 'participant1Name', 'participant2Name', 'statusId', 'seasonId', 'hasOdds')} for f in fx]); alinan = atlanan = bos = 0
        for f in fx:
            if time.time() - T0 > dakika * 60: break
            yol = 'ham/gecmis/%s/%s.json.gz' % (kodu, re.sub(r'[^A-Za-z0-9_-]', '_', str(f.get('fixtureId'))))
            if os.path.exists(yol): atlanan += 1; continue
            kod, v = cagir('/historical-odds', fixtureId=f['fixtureId'], bookmakers=','.join(slug))
            if kod != 200 or not isinstance(v, dict): bos += 1; continue
            kisa = {'mac': f.get('fixtureId'), 'baslama': f.get('startTime'), 'ev': f.get('participant1Name'), 'dep': f.get('participant2Name'), 'buro': {}}
            for b, bv in (v.get('bookmakers') or {}).items():
                for mid, mv in (bv.get('markets') or {}).items():
                    if str(mid) not in sec: continue
                    for oid, ov in (mv.get('outcomes') or {}).items():
                        for pid, es in (ov.get('players') or {}).items():
                            kisa['buro'].setdefault(b, {}).setdefault(str(mid), {})[str(oid)] = [[e.get('createdAt'), e.get('price'), 1 if e.get('active') else 0, e.get('limit')] for e in (es or [])]
            yaz(yol, kisa, sikistir=True); alinan += 1
        ozet['ligler'][kodu] = {'bitmis_mac': len(fx), 'bu_kosuda_alinan': alinan, 'onceden_var': atlanan, 'bos_ya_da_hata': bos, 'tarih': [fx[-1].get('startTime'), fx[0].get('startTime')] if fx else None}
        print(kodu, ozet['ligler'][kodu], flush=True)
        if time.time() - T0 > dakika * 60: break
    yaz('ham/ARSIV-OZET.json', ozet)


if __name__ == '__main__':
    if not KEY: print('ODDSPAPI_KEY yok'); sys.exit(1)
    kip = sys.argv[1] if len(sys.argv) > 1 else 'kesif'
    arsiv(int(sys.argv[2]) if len(sys.argv) > 2 else 300) if kip == 'arsiv' else kesif()
