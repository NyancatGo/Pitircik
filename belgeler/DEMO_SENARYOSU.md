# Pıtırcık — Demo Senaryosu (5–6 dakika)

Her adımın yanında konuşmacı için tek cümlelik açıklama var.

**Hazırlık (demodan önce):** laptopta Mobil Etkin Nokta açık (2,4 GHz) · `kopru_baslat.bat` çalışıyor (`OPENAI_API_KEY: VAR`) · robotta `/durum` → `WiFi=OK Kopru=OK openai=var`, `ses=85` · amfi USB'si takılı ve bir deneme sorusunda ses duyuldu · seri monitör açık (ateşlenen kuralları göstermek için).

| # | Süre | Ne yapıyorsun | Konuşmacı cümlesi |
|---|---|---|---|
| 1 | 0:00 | Kartı aç (önce amfi USB'si, sonra kart). Ekranda öz-test, ardından "Merhaba, ben Pıtırcık!" | "Açılışta kendi kendini test ediyor: ekran, sensör, bellek, Wi-Fi, köprü, mikrofon ve amfi." |
| 2 | 0:40 | Hiçbir şey yapma, gözlerin kırpmasını göster | "Gözler OLED'de RoboEyes ile çiziliyor; yüzü ruh hâli belirliyor." |
| 3 | 1:00 | Dokunma sensörüne dokun → HAPPY + "bi-bip" | "Dokunma sensörü sevilmeyi sayıyor; sevildikçe mutluluk artıyor." |
| 4 | 1:25 | Robotu salla → başı döner (DIZZY) + "vuuu" | "İvmeölçer sallanmayı ölçüyor; sert sallama mutluluğu düşürüyor." |
| 5 | 1:50 | Buton 2'ye bas → MOD ekranı; seri monitörde kuralları göster (`/bulanik 8 0 5`) | "Bu MAT403'ün bulanık mantığı: 3 girdi, 2 çıktı, 12 kural; hangi kuralların ateşlendiği canlı görünüyor." |
| 6 | 2:50 | Buton 1'i basılı tut: "Merhaba Pıtırcık, bugün nasılsın?" → bırak. Düşünüyor → cevap ekranda ve hoparlörde | "Ses laptop köprüsüne gidiyor; OpenAI yazıya çevirip cevaplıyor, ilk cümle hazır olunca 16 kHz çalınıyor, gerisi hâlâ üretilirken robot konuşmaya başlıyor." |
| 7 | 3:50 | İkinci soru: "PWM nedir?" (ya da seri monitörden `/sor PWM nedir?`) | "Cevaba göre yüzü değişiyor: mutlu, üzgün ya da şaşkın." |
| 8 | 4:40 | Seri monitörde `/cevrimdisi` yaz, bir soru daha sor | "İnternet giderse Pıtırcık susmuyor; flash'taki hazır cümlelerle çevrimdışı konuşuyor." |
| 9 | 5:20 | `/cevrimici` yaz (isteğe bağlı) | "Bağlantı gelince yine akıllı moda dönüyor." |
| 10 | 5:30 | Kapanış: robotu gösterip teşekkür et | "Pıtırcık, yalnız çalışan öğrenciye masada arkadaşlık eden, sevilen ve tepki veren bir robot." |

## Demo günü kontrol listesi

- [ ] Mobil Etkin Nokta açık (2,4 GHz). Yedek: telefon hotspot'u, yine 2,4 GHz
- [ ] `kopru_baslat.bat` açık, `OPENAI_API_KEY: VAR`
- [ ] Robotta `/durum`: `WiFi=OK Kopru=OK openai=var`, `ses=85`
- [ ] Amfi USB kablosu takılı; bir deneme sorusunda ses duyuldu
- [ ] İstersen telefondan `http://192.168.137.1:5000/ping` açılıyor (telefon, laptopun etkin noktasına bağlı; Güvenlik Duvarı izni)
- [ ] `/cevrimdisi` denendi, `/cevrimici` ile geri dönüldü
- [ ] Yedek plan hazır: sorun çıkarsa `/cevrimdisi` ile devam
- [ ] Anahtar sohbette/ekranda/ekran görüntüsünde görünmüyor
