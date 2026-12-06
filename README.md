# Oran arşivi toplayıcısı

Bu klasör, herkese açık `oran-arsivi` deposuna kopyalanacak dosyaları tutar (motor deposu gizli kalır). Orada GitHub Actions ile çalışır; açık depolarda derleme dakikası sınırı yoktur.

Kurulum (depo sahibi): `oran-arsivi` adlı Public depo, Claude uygulamasına erişim, `ODDSPAPI_KEY` adlı Actions gizli değeri.

İlk adım `kesif` kipidir: servisin gerçek cevaplarını `ham/kesif/` altına yazar (yaklaşık 8 istek). Pinnacle'ın korner ve kart pazarlarının geçmiş oran uç noktasından gelip gelmediği `ham/kesif/OZET.json` içindeki `korner_kart_pazarlari` alanında görülür. Arşiv kipi bu cevaplara göre yazılacak.

Güvenlik: anahtar adres satırında gittiği için betik hiçbir adresi ya da ham hata metnini yazdırmaz; yalnızca uç nokta adı ve durum kodu.

## Anahtarsız parça: güncel sezon oranları

`fd.py` football-data.co.uk'nin güncel sezon dosyalarını (12 lig; 1X2, alt/üst, Asya handikap, kapanış oranları) günde iki kez `fd/<sezon>/` altına indirir. Anahtar ya da gizli değer istemez; depo açılır açılmaz çalışır (`.github/workflows/fd.yml`). Motorun piyasa hafızası reytingi (deney 27) bu dosyalarla taze kalır.
