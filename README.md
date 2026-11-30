# 📂 Smart File Organizer v2.2.0
### Modern Windows 11 Akıllı Dosya Yöneticisi & Yerel AI Otomasyon Stüdyosu

<p align="center">
  <img src="assets/app_icon_256.png" alt="Smart File Organizer Logo" width="128">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-v2.2.0-4F46E5?style=for-the-badge&logo=windows11&logoColor=white" alt="Version">
  <img src="https://img.shields.io/badge/Platform-Windows%2011%20%7C%20Windows%2010-0EA5E9?style=for-the-badge&logo=windows11&logoColor=white" alt="Platform">
  <img src="https://img.shields.io/badge/Engine-SQLite%20FTS5%20%2B%20Local%20AI-8B5CF6?style=for-the-badge" alt="Engine">
  <img src="https://img.shields.io/badge/Tests-33%2F33%20Passing-10B981?style=for-the-badge" alt="Tests">
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License">
</p>

---

## ⚡ Tek Tıkla Kolay Kurulum (Windows 10 / 11 — Python Gerektirmez)

### Seçenek 1 — Tek Satır PowerShell Kurulumu *(En Kolay)*
PowerShell'i açın ve aşağıdaki tek satırı yapıştırıp `Enter` tuşuna basın — son sürümü indirir, kurar, Masaüstü + Başlat Menüsü kısayollarını resmi ikonla oluşturur ve uygulamayı açar:

```powershell
irm https://github.com/Venarus/smart-file-organizer/releases/latest/download/install.ps1 | iex
```

### Seçenek 2 — ZIP ile 1-Tık Kurulum veya Taşınabilir Kullanım
1. [Releases (v2.2.0)](https://github.com/Venarus/smart-file-organizer/releases/latest) sayfasından **`SmartFileOrganizer-v2.2.0-Windows-x64.zip`** dosyasını indirin ve klasöre çıkartın.
2. **Kurulum için:** `Kurulum.bat` dosyasına çift tıklayın *(yönetici izni gerekmez; Masaüstü & Başlat Menüsü kısayolu oluşturur)*.
3. **Kurulumsuz (Portable) için:** Doğrudan `SmartFileOrganizer.exe` dosyasına çift tıklayın.

### Seçenek 3 — Kaynak Koddan Çalıştırma (Geliştiriciler)
```bash
git clone https://github.com/Venarus/smart-file-organizer.git
cd smart-file-organizer
pip install -r requirements.txt
python app.py
```

---

## 🚀 v2.2.0 Yenilikleri

### 🎨 Yenilenmiş Modern Antrasit Arayüz, 10 Tema & Tipografi Stüdyosu
- **Modern Antrasit + İndigo/Mor/Mavi Tasarım:** Canlı ipek dalgalı (`AnimatedHeroBanner`) karşılama kartı, gerçek disk kullanımlı animasyonlu Donut grafiği, kategori dağılımı alan eğrisi ve 3B klasör kartları.
- **Sadeleştirilmiş 7 Öğeli Sol Menü + Akıllı Alt Sekmeler:** Kaydırma çubuğu gerektirmeyen ferah sol panel (*Ana Sayfa, Dosya Düzenleyici, Dosyalarım, AI & Arama, Temizlik & Disk, Favoriler & Geçmiş, Ayarlar*).
- **10 Hazır Tema (9 Tam Katı + 1 Opsiyonel Windows 11 Glass):** `Obsidian`, `Nordic`, `Emerald`, `Cyber`, `Sunset`, `Dracula`, `OLED`, `Paper Light`, `Warm Sand` ve `Windows 11 Glass`. Üst bardan tek tıkla Açık/Koyu geçişi (`Ctrl+T`).
- **Gömülü Premium Tipografi (`Plus Jakarta Sans + Inter + Cascadia Mono`):** Ayarlar ekranından 5 hazır font stili arasında anında geçiş.
- **Hibrit İkon & Gerçek Renkli Windows 11 Fluent Emojiler (`icon_engine.py`):** 2x yüksek DPI vektör UI ikonları + tam renkli Windows 11 Fluent emojiler (`seguiemj.ttf`).
- **Sıfır Titreme & Sıfır Siyah Kare:** Win32 `WM_SETREDRAW` atomik çizim, akışlı SQLite indeksleme ve `<50 ms` önbellekli sayfa geçişleri.

### 🧹 Derli Toplu Yap (Deep Tidy) & Toplu Geri Alma (Batch Undo)
- Seçilen herhangi bir klasörü ve tüm alt klasörlerini tek tıkla kategori, tarih veya hibrit düzene sokar.
- **Kuru Önizleme (Dry-Run)**, **Kod & Mühendislik Projesi Koruması** (`.git`, `package.json`, `Proteus`, `KiCad`, `Keil`, `Unreal` vb. projelere dokunmaz) ve **Tek Tıkla Tam Toplu Geri Alma (`batches/*.json`)**.

### 👁️ Hızlı Önizleme (`Space`), ⭐ Favoriler & Renkli Etiketler, 🧽 Akıllı Temizlik, 🎯 Bırakma Alanı
- **Hızlı Önizleme Çekmecesi (`Space`):** Seçili görsel, kod/metin veya dosyanın anlık önizlemesini, meta verilerini, yıldızlama ve renkli etiket düğmelerini sağdan kayarak açar.
- **Favoriler & Renkli Etiketler:** Sağ tıkla `⭐` veya renkli etiket (`İş`, `Okul`, `Önemli`, `Finans`, `Arşiv`, `Kişisel`) ekleyin; üst aramada `#iş` veya `⭐` yazarak Türkçe uyumlu anında filtreleyin.
- **Tek Tık Akıllı Temizlik Asistanı:** `100 MB+` büyük dosyaları, `30+ gün` eski indirmeleri, boş klasörleri ve SHA-256 doğrulamalı kopyaları güvenle **Geri Dönüşüm Kutusu'na** gönderir.
- **Akıllı Sürükle-Bırak Alanı:** Pencereye dosya/klasör sürüklediğinizde *AI ile Dağıt*, *Derli Toplu Yap Önizleme* veya *Favorilere Ekle* seçeneklerini sunar.
- **SQLite WAL + FTS5 Turbo Arama:** Türkçe karakter katlamalı (`ı/İ/ş/ğ/ü/ö/ç`) milisaniyeler içinde arama + 2 katmanlı WebP küçük resim disk önbelleği.

---

## ⌨️ Klavye Kısayolları

| Kısayol | İşlev |
| :--- | :--- |
| `Ctrl + 1..7` | 7 ana menü arasında anında geçiş |
| `Ctrl + K` | Hızlı Komut Paleti (Command Palette) |
| `Ctrl + F` | Üst arama çubuğuna odaklan (`#etiket` ve `⭐` destekli) |
| `Ctrl + T` | Tek tuşla Açık / Koyu tema değişimi |
| `Space` | Seçili dosya için Hızlı Önizleme Çekmecesini aç / kapat |
| `Ctrl + Z` | Son dosya işlemini anında geri al (Undo) |
| `F2` / `Delete` | Yeniden adlandır / Geri Dönüşüm Kutusu'na taşı |
| `F5` / `Esc` | Aktif sayfayı yenile / Açık panelleri kapat |

---

## 👨‍💻 Geliştirici & Lisans

- **Geliştirici:** [Venarus](https://github.com/Venarus)
- **Lisans:** [MIT](LICENSE)
