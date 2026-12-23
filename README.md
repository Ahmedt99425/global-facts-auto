# global-facts-auto

Senaryo dosyasından dikey (9:16) İngilizce YouTube Shorts videosu üretir.

1. `scripts/` klasöründeki bir dosya videonun metnini ve görsellerini belirler.
2. **Actions → Make Short** videoyu üretir.
3. Hazır video **Releases** sayfasında `.mp4` olarak çıkar.

4. **Actions → Send to YouTube** seçilen videoyu Buffer üzerinden kanala gönderir. Yalnızca elle başlatılır.

Henüz kendiliğinden çalışan bir zamanlama yok.

| Parça | Kullanılan |
| --- | --- |
| Seslendirme | Kokoro (açık kaynak, Apache 2.0) |
| Görseller | NASA görsel arşivi; kaynaklar açıklamaya yazılır |
| Müzik | `make_short.py` içinde üretilir |
| Yazı tipi | Anton (SIL Open Font License) |

Şifre ve anahtarlar bu depoya yazılmaz; Settings → Secrets bölümünde tutulur.
