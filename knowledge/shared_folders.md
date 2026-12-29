# Ortak klasörler ve yetkiler (uydurma örnek belge)

## Ortak klasöre erişim yetkisi verilmesi
1. Klasör sahibinin yazılı onayı olmadan yetki verilmez. Klasör sahibi, klasörün kökündeki SAHIP.txt dosyasında yazar.
2. Yetkiyi kişiye değil, klasörün okuma ya da yazma grubuna ekleyerek ver.
3. Yetki, kişi oturumunu kapatıp açınca geçerli olur.

## Birim değişikliğinde klasör yetkileri
1. Eski birimin gruplarından çıkar, yeni birimin temel grubuna ekle.
2. İki birimin de yöneticisini bilgilendir.
3. Geçiş için eski klasöre en fazla 5 iş günü salt okuma yetkisi verilebilir.

## Klasör ya da dosya görünmüyor
1. Kişinin klasörü okuma grubunda olduğunu doğrula. Yetkisi olmayan alt klasörler listede hiç görünmez.
2. Yetki tamamsa klasörün taşınmış olma ihtimaline karşı üst klasörlerde adıyla ara.
3. Silinmişse son 30 gün içindeki yedekten geri yüklenebilir. Geri yükleme isteğini yedekleme sorumlusuna ilet.

## Ortak klasöre kaydedilemiyor
1. Kişinin okuma değil yazma grubunda olup olmadığına bak.
2. Klasör kotası dolmuşsa kaydetme "izniniz yok" uyarısı verebilir, kotayı kontrol et.
