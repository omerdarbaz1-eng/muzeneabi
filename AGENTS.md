# Müze ne abi? — Kalıcı çalışma kuralları

- Öncelik normal ChatGPT ve doğrudan GitHub dosya güncellemeleridir. Codex yalnızca gerekli karmaşık yazılım işleri için, kullanıcının onayıyla kullanılmalıdır.
- Araştırma, açıklamalar, fiyatlar, saatler, adresler, fotoğraflar ve yorumlar koddan ayrı, merkezi JSON verisinde tutulmalıdır. Sabit benzersiz müze kimlikleri kullanılmalı; sıra numarasına bağımlılık kaldırılmalıdır.
- Ortak sayfa şablonu kullanılmalı; yeni müze eklemek kod değişikliği gerektirmemelidir.
- Mevcut tasarım, içerik ve özellikler korunmalı; yalnızca gerekli dosyalar düzenlenmeli, gereksiz tarama ve tekrarlanan testlerden kaçınılmalıdır.
- Arama yalnızca Greater London kataloğunu kapsamalı; dünya aramasına otomatik geçiş olmamalıdır. V&A, Tate gibi kurumların şubeleri ayrı kayıtlar olmalı, farkları açıklanmalıdır.
- Her müzede Türkçe iki paragraflık açıklama doğrudan gösterilmeli; genel fotoğraf, bina tarihi, kuruluş tarihi (bilinen hassasiyetle gün ay adı yıl), adres, ücret, saatler, açık/kapalı durumu, rezervasyon, National Art Pass, harita ve takvim bağlantıları bulunmalıdır.
- Görmeden çıkma bölümünde her önerinin kendi doğrulanmış görseli, ayrı altyazısı, açıklaması ve varsa köken hikâyesi olmalıdır. Görsel kullanım hakları ve kaynakları korunmalıdır.
- Önümüzdeki 7 günün etkinlikleri; en fazla dört doğrulanmış, etkileşime göre seçilmiş Reddit/Ekşi ziyaretçi yorumu, kaynak bağlantıları ve doğrulama tarihi tutulmalıdır. Bilgi uydurulmamalı; eksikler açıkça raporlanmalıdır.
- Ziyaret bilgileri öncelikle resmî siteden, mümkünse bağımsız ikinci kaynaktan doğrulanmalı; kullanıcıya arama yaptırılmamalıdır.
- Ana sayfa sade kalmalı, başlık ana sayfaya dönmeli, gezdim özelliği şimdilik eklenmemelidir. Müze şubeleri, benzer müzeler, ziyaret süresi, yakın metro ve aile uygunluğu veri olarak desteklenmelidir.
- Ücretsiz, hesapsız kullanım korunmalıdır. Kalıcı yayın: https://omerdarbaz1-eng.github.io/muzeneabi/
- Her güncelleme sonunda tamamlanan, doğrulanamayan ve ertelenen işler açıkça belirtilmelidir.

## Otomasyon
- Codex kredileri tek tek veri girmek yerine tekrar kullanılabilir otomasyon geliştirmek için kullanılmalıdır.
- Haftalık GitHub Actions kaynak denetimi `scripts/audit_museums.py` ile çalışır; rapor kanıtları insan incelemesi gerektirir. Doğrulanmamış fiyat ve saatler otomatik yayımlanmaz.
- Ücretli API ekleme; kaynak erişim kurallarına uy; mevcut JSON ve yayın adresini koru.
