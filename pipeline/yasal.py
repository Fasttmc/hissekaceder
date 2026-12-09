"""Yasal ve kurumsal statik sayfalar: /gizlilik/ /sartlar/ /iade/ /iletisim/  (sayfalar.py ile aynı görünüm)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sayfalar import ALT, SITE, ust  # noqa: E402

EPOSTA = "info@hissekaceder.com"
SIRKET = "FAST TMC LLC (Kennesaw, Georgia, ABD)"
TARIH = "9 Aralık 2026"

SAYFALAR = {
    "gizlilik": ("Gizlilik Politikası ve KVKK Aydınlatma Metni", "Hisse Kaç Eder? kişisel verilerinizi nasıl işler, nerede saklar ve haklarınız nelerdir.", f"""
<h1>Gizlilik Politikası ve KVKK Aydınlatma Metni</h1><p class="s">Son güncelleme: {TARIH}</p>
<div class="k"><h2>Veri sorumlusu</h2><p>hissekaceder.com ("Hisse Kaç Eder?") {SIRKET} tarafından işletilir. İletişim: <a href="mailto:{EPOSTA}">{EPOSTA}</a></p></div>
<div class="k"><h2>Hangi verileri topluyoruz?</h2><ul>
<li><b>Hesap bilgileri:</b> e-posta adresi, ad soyad, isteğe bağlı telefon numarası, şifrenizin geri döndürülemez özeti.</li>
<li><b>Kullanım verileri:</b> portföyünüze eklediğiniz hisseler, alış tarihi/lot/fiyat bilgileri ve takip listeniz.</li>
<li><b>Ödeme bilgileri:</b> ödemeler Stripe tarafından alınır; kart bilgileriniz bize ulaşmaz, sadece abonelik durumunuzu ve Stripe müşteri numaranızı saklarız.</li>
<li><b>Teknik veriler:</b> tarayıcınızda tutulan oturum bilgisi ve tercihler (yerel depolama). Reklam veya takip çerezi kullanmıyoruz.</li></ul></div>
<div class="k"><h2>Neden işliyoruz?</h2><p>Hesabınızı oluşturmak ve oturum açmanızı sağlamak, portföy ve takip listenizi cihazlar arasında senkronize etmek, Premium aboneliğinizi yönetmek,
hesabınızla ilgili zorunlu e-postaları (doğrulama, şifre sıfırlama) göndermek ve hizmeti güvenli tutmak. Hukuki sebep: sözleşmenin kurulması ve ifası, meşru menfaat ve
açık rızanız (yurt dışına aktarım için).</p></div>
<div class="k"><h2>Verileriniz nerede saklanır?</h2><p>Hizmeti sunmak için şu altyapı sağlayıcılarını kullanırız ve verileriniz Türkiye dışında saklanır:
Supabase (veritabanı ve üyelik, AB-İrlanda), Stripe (ödeme, ABD), Resend (e-posta gönderimi, ABD), GitHub Pages ve Cloudflare (site barındırma ve alan adı, ABD).
Kayıt olurken bu aktarıma açık rıza vermiş olursunuz. Verilerinizi hiçbir şekilde satmayız ve reklam amacıyla paylaşmayız.</p></div>
<div class="k"><h2>Ne kadar saklıyoruz?</h2><p>Hesabınız açık olduğu sürece. Hesabınızı silmemizi istediğinizde verileriniz 30 gün içinde silinir; yasal olarak saklanması gereken ödeme kayıtları hariç.</p></div>
<div class="k"><h2>Haklarınız (KVKK madde 11)</h2><p>Verilerinizin işlenip işlenmediğini öğrenme, bilgi talep etme, düzeltilmesini veya silinmesini isteme, aktarıldığı üçüncü kişileri bilme,
itiraz etme ve zararın giderilmesini talep etme haklarına sahipsiniz. Taleplerinizi <a href="mailto:{EPOSTA}">{EPOSTA}</a> adresine iletebilirsiniz; en geç 30 gün içinde yanıtlarız.</p></div>"""),

    "sartlar": ("Kullanım Şartları", "Hisse Kaç Eder? kullanım şartları ve sorumluluk reddi.", f"""
<h1>Kullanım Şartları</h1><p class="s">Son güncelleme: {TARIH}</p>
<div class="k"><h2>1. Hizmet</h2><p>Hisse Kaç Eder?, Borsa İstanbul'da işlem gören şirketlerin kamuya açık finansal tablolarından otomatik olarak hesaplanan oranları, puanları ve
araçları sunan bir bilgi ve tarama hizmetidir. Hizmet {SIRKET} tarafından sağlanır.</p></div>
<div class="k" style="border-color:#7c2d12"><h2>2. Yatırım tavsiyesi değildir</h2><p>Sitedeki hiçbir içerik, puan, not, liste veya etiket yatırım tavsiyesi, alım-satım önerisi ya da
yatırım danışmanlığı değildir. Buradaki bilgiler 6362 sayılı Sermaye Piyasası Kanunu kapsamındaki yatırım danışmanlığı faaliyeti kapsamında değildir; kişisel risk ve getiri
tercihlerinize göre hazırlanmamıştır ve tek başına yatırım kararı vermek için yeterli değildir. Yatırım kararlarınızın sorumluluğu size aittir.</p></div>
<div class="k"><h2>3. Verilerin doğruluğu</h2><p>Veriler üçüncü taraf kaynaklardan otomatik olarak alınır ve hesaplanır; gecikmeli, eksik veya hatalı olabilir. Fiyatlar gerçek zamanlı değildir.
Verilerin kullanımından doğabilecek zararlardan sorumlu değiliz.</p></div>
<div class="k"><h2>4. Hesap</h2><p>Hesabınızın güvenliğinden siz sorumlusunuz. Hizmeti kötüye kullanan, otomatik araçlarla veri çeken veya içeriği izinsiz çoğaltan hesapları kapatma hakkımız saklıdır.</p></div>
<div class="k"><h2>5. Premium abonelik</h2><p>Premium aylık veya yıllık olarak ABD doları üzerinden ücretlendirilir ve iptal edilene kadar her dönem başında otomatik yenilenir.
İstediğiniz zaman iptal edebilirsiniz; iptal sonrası dönem sonuna kadar Premium devam eder. Ayrıntılar için <a href="/iade/">İade ve İptal Politikası</a>.</p></div>
<div class="k"><h2>6. Değişiklikler ve hukuk</h2><p>Bu şartları güncelleyebiliriz; önemli değişiklikleri sitede duyururuz. Bu şartlar ABD Georgia eyaleti hukukuna tabidir.
Sorularınız için: <a href="mailto:{EPOSTA}">{EPOSTA}</a></p></div>"""),

    "iade": ("İade ve İptal Politikası", "Hisse Kaç Eder? Premium aboneliğinin iptali ve iade koşulları.", f"""
<h1>İade ve İptal Politikası</h1><p class="s">Son güncelleme: {TARIH}</p>
<div class="k"><h2>Tek tıkla iptal</h2><p>Aboneliğinizi istediğiniz zaman <b>Hesabım → Aboneliği yönet</b> bölümünden kendiniz iptal edebilirsiniz. Telefon etmeniz veya gerekçe
belirtmeniz gerekmez. İptalden sonra ücret alınmaz; ödediğiniz dönemin sonuna kadar Premium özellikler açık kalır.</p></div>
<div class="k"><h2>İlk ödemede 7 gün koşulsuz iade</h2><p>Premium'u ilk kez satın aldıysanız, ödeme tarihinden itibaren 7 gün içinde
<a href="mailto:{EPOSTA}">{EPOSTA}</a> adresine yazmanız yeterli; ücretin tamamını iade ederiz. İade, ödemede kullandığınız karta 5–10 iş günü içinde yansır.</p></div>
<div class="k"><h2>Yenileme ödemeleri</h2><p>Otomatik yenilenen dönemler için kısmi iade yapılmaz; ancak yenilemeyi fark etmeden yaşadığınız bir durum varsa bize yazın, birlikte çözelim.
Yıllık planda yenilemeden 7 gün önce hatırlatma e-postası göndermeyi hedefliyoruz.</p></div>
<div class="k"><h2>Kur farkı</h2><p>Ücretler ABD doları üzerinden çekilir. Kartınıza yansıyan TL tutarı bankanızın kuruna ve olası yurt dışı işlem masraflarına göre değişebilir;
bu farklar bankanızla ilgilidir.</p></div>"""),

    "iletisim": ("Hakkımızda ve İletişim", "Hisse Kaç Eder? kimdir, nasıl çalışır, bize nasıl ulaşırsınız.", f"""
<h1>Hakkımızda ve İletişim</h1>
<div class="k"><h2>Biz kimiz?</h2><p>Hisse Kaç Eder?, {SIRKET} tarafından geliştirilen bağımsız bir veri ve tarama platformudur. Amacımız, Borsa İstanbul'daki
hisselerin fiyatını şirketlerin gerçek varlıklarıyla karşılaştırmayı herkes için sade ve anlaşılır hale getirmektir. Hiçbir aracı kurumla veya şirketle bağımız yoktur;
sitede reklamı yapılan bir hisse yoktur.</p></div>
<div class="k"><h2>Nasıl çalışıyoruz?</h2><p>Her hafta içi akşam borsa kapandıktan sonra robotumuz bütün hisseleri tarar; şirketlerin son açıkladığı bilançolardan defter değeri,
NCAV ve net nakdi hisse başına hesaplar ve fırsat puanını günceller. Yöntemin ayrıntıları <a href="/#/nasil">Nasıl hesaplıyoruz?</a> sayfasındadır.</p></div>
<div class="k"><h2>İletişim</h2><p>E-posta: <a href="mailto:{EPOSTA}">{EPOSTA}</a><br>Şirket: {SIRKET}</p>
<p class="s">Veri hatası gördüyseniz hisse kodunu yazarak bize bildirin; kontrol edip düzeltiriz.</p></div>"""),
}


def main():
    for yol, (baslik, aciklama, govde) in SAYFALAR.items():
        d = SITE / yol
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(ust(f"{baslik} | Hisse Kaç Eder?", aciklama, f"/{yol}/") + govde + ALT, encoding="utf-8")
    print(len(SAYFALAR), "yasal sayfa yazıldı")


if __name__ == "__main__":
    main()
