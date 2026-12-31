# Müze araştırma kuyruğu

`partial.json` ilk turu kısmen işlenmiş sabit kimlikleri tutar. PROGRESS.md ile aynı değişiklikte güncelleyin. Yeni kayıt otomatik kuyruğa girer. Bir tarama başarılı olsa bile ilk tur tamamlanmış sayılmaz.

GitHub Actions → Museum source audit her gün 05.23 UTC'de, ilgili dosyalar değişince veya elle çalışır. Aynı anda en çok 12 farklı sunucu taranır. Günlük denetim ilk turu geçmiş müzeleri de kapsar. Her bağlantının sonucu 24 saat saklanır. museum-queue.json içinde queue tüm kataloğu, first_pass ise ilk incelemeyi bekleyen kimlikleri gösterir. checks içinde review_closure tatil veya kapanış ifadesini, review_source_change kaynak metni değişikliğini, source_unavailable erişim sorununu belirtir. Bu işaretler kesin kapanış anlamına gelmez. Önbellek silinirse yeniden taranır. Çalışma çıktısını 90 gün içinde indirin. Alıntıları site dosyalarına eklemeyin.

Yerelde depo kökünde sırasıyla çalıştırın.

    python -m unittest discover -s scripts
    python scripts/batch.py
    python scripts/summarize_audit.py
    python scripts/propose_updates.py
    python scripts/checkpoint.py

museum-queue.json dosyasında no_evidence kullanılabilir metin yok, missing_primary ana bağlantıda kanıt yok, primary_only yalnız ana bağlantı, compare_sources karşılaştırılabilecek sayfalar var anlamına gelir. Ana bağlantı resmî olmayabilir. museum-review.json içindeki çelişki ve kapanışları kontrol edin. museum-proposals.json yalnızca aday fiyatları içerir.

## Yayın öncesi

Resmî kurum ve bağımsız ikinci kaynağı açıp şube, geçerlilik dönemi, yetişkin genel giriş ücreti, sergi istisnaları ve saatleri karşılaştırın. Uyuşmazlıkta erteleyin. Alıntının anlamını ve kaynak sahipliğini insan doğrular. museum-audit.json içindeki aynı müzeye ait tam evidence satırlarını kullanın. Aşağıdaki örnek kurgusaldır.

```json
[{
  "id":"example", "field":"price", "old":"9", "new":"10",
  "checked_date":"YYYY-MM-DD", "verified":true,
  "official_and_independent_confirmed":true,
  "sources":["https://a.example","https://b.example"],
  "quotes":{"https://a.example":"Adult £10","https://b.example":"Adults £10"}
}]
```

    python scripts/apply_verified.py /tmp/review.json --audit /tmp/report/museum-audit.json
    python scripts/apply_verified.py /tmp/review.json --audit /tmp/report/museum-audit.json --write
    git diff -- data/london.json

Yalnız price ve hours desteklenir. Önce deneme yapın. Tek hatalı satır bütün yazımı durdurur. Kaynak tarihi en fazla yedi günlük olmalıdır. Git farkını kontrol edip inceleme kaydını PROGRESS.md'ye ekleyin. Diğer içerik alanları ayrıca editoryal inceleme gerektirir.

Kalıcı durum geçmişi [museum-progress dalında](https://github.com/omerdarbaz1-eng/muzeneabi/blob/museum-progress/queue.json) tutulur. Bu dal yalnızca kimlikleri, inceleme durumlarını ve sayıları içerir. Katalog ve kaynak alıntıları bu dala yazılmaz.

queue.json içindeki checks alanı aynı alan adındaki sayfaları, karşılaştırılacak ücretleri ve ortak saat ifadelerini işaretler. review_free_entry_match mevcut ücretsiz kaydıyla örtüşen bir ifadeyi gösterir. Ücretsiz etkinlik veya özel bir ziyaret dönemi söz konusu olabilir. Bu işaretlerin hiçbiri yayın onayı değildir.

## Fotoğraf denetimi

Kalıcı kapaklar data/london.json içindeki photo nesnesinden gelir. Dosya adı photos/<id>.jpg biçimindedir. Mimari duraklar architecture dizisinde ayrı açıklama ve fotoğraf taşır. Her fotoğrafta yazar, lisans, lisans bağlantısı, Commons dosya sayfası, alternatif metin ve boyutlar bulunur. Görseli orijinal kaynak sayfasından doğrulayın. Güncel konumu, şubeyi, fotoğraf tarihini ve yeniden kullanım şartlarını kontrol edin. Geçmiş bir sergi görüntüsünü güncel sergileme kanıtı saymayın.

Adaylar GitHub'daki photo-research dalında tutulur. photo-review/meta.json ve additional.json dosyaları araştırma kayıtlarıdır. Bu dalı main ile birleştirmeyin. Yalnızca onaylanan JPG ve ilgili alanları aktarın. Yeni fotoğrafı olmayan kayıtlar için aşağıdaki komut kuyruk verir.

    jq -r '.[]|select(.photo==null)|.id' data/london.json

Yerel doğrulama için Chrome veya Chromium ve Python Playwright gerekir.

    python scripts/check_photos.py
    python scripts/browser_photos.py
    node scripts/test_search.cjs

London search iş akışı dağıtımdan sonra canlı JPG dosyalarını depodaki kopyalarla karşılaştırır.

## Günlük içerik kontrolü

museum-progress dalındaki queue.json dosyasının tasks bölümünde her kategori için müze kimlikleri listelenir. missing_cover kapaksız kayıtları, cover_needs_review dosyası veya künyesi eksik kapakları gösterir. short_detail ve long_detail yalnızca detail alanının 250–350 kelime aralığına göre durumudur. visit_sources_needed ana sayfada veya ikinci bir alan adında kullanılabilir bilgi bulunmadığını, visit_changes ise kaynak metni değişikliklerini ve ücret önerilerini gösterir. Bu listeler örtüşebilir. Herhangi bir listeye girmek katalogda otomatik değişiklik yapmaz.
