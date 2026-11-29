"""
Comprehensive Test Suite for v2.2 Upgrades:
- 10-Theme Multi-Theme Engine (9 Solid + 1 Optional Glass)
- Deep Tidy Recursive Folder Organizer (In-Place, To-Folders, Date, Hybrid, Project Protection, Dry-Run, Batch Undo)
- SQLite WAL + FTS5 Turkish Folding (ı/İ/I -> i) & Incremental Scanning + Top 15 Storage Summary
- 2-Tier WebP Thumbnail Disk Cache & LRU Bounds
- Read-Only File Readiness & Undo Watcher Suppression
"""

import os
import sys
import stat
import shutil
import tempfile
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

# Testleri kullanıcı verisinden %100 izole et (önceki env değerini koru)
_PREV_DATA_DIR = os.environ.get("SFO_DATA_DIR")
_ISOLATED_DATA_DIR = tempfile.mkdtemp(prefix="sfo_v22_test_data_")
os.environ["SFO_DATA_DIR"] = _ISOLATED_DATA_DIR

from PIL import Image
from theme import FluentTheme
from deep_tidy import DeepTidyEngine
from fast_index import FastIndex, tr_fold
from thumbnail_engine import ThumbnailEngine
from security_backup import SecurityBackupEngine
from organizer import is_file_ready, organize_file
from storage_analyzer import StorageAnalyzer
from search_engine import SearchEngine


class TestV22Upgrades(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work_dir = tempfile.mkdtemp(prefix="sfo_v22_work_")

    @classmethod
    def tearDownClass(cls):
        FastIndex.close()
        if _PREV_DATA_DIR is None:
            os.environ.pop("SFO_DATA_DIR", None)
        else:
            os.environ["SFO_DATA_DIR"] = _PREV_DATA_DIR
        shutil.rmtree(cls.work_dir, ignore_errors=True)
        shutil.rmtree(_ISOLATED_DATA_DIR, ignore_errors=True)

    def test_01_ten_themes_and_solid_vs_glass(self):
        themes = FluentTheme.list_themes()
        self.assertEqual(len(themes), 10)
        solid_themes = [t for t in themes if not t['is_glass']]
        glass_themes = [t for t in themes if t['is_glass']]
        self.assertEqual(len(solid_themes), 9)
        self.assertEqual(len(glass_themes), 1)
        self.assertEqual(glass_themes[0]['id'], 'glass')

        required_tokens = {
            'bg_primary', 'bg_mica', 'bg_secondary', 'bg_card',
            'bg_elevated', 'border', 'accent', 'text_primary', 'text_secondary'
        }
        for t in themes:
            for tok in required_tokens:
                val = FluentTheme.c(tok, t['id'])
                self.assertTrue(val.startswith('#') and len(val) == 7, f"{t['id']}.{tok}={val}")

        # Geriye dönük uyumluluk
        self.assertEqual(FluentTheme.normalize_theme_id('dark'), 'obsidian')
        self.assertEqual(FluentTheme.normalize_theme_id('light'), 'paper')

    def test_02_deep_tidy_in_place_project_protection_and_batch_undo(self):
        messy = os.path.join(self.work_dir, "messy_folder")
        sub_a = os.path.join(messy, "eski_klasor", "derin")
        sub_b = os.path.join(messy, "karisik")
        proj_dir = os.path.join(messy, "benim_projem")
        os.makedirs(sub_a, exist_ok=True)
        os.makedirs(sub_b, exist_ok=True)
        os.makedirs(os.path.join(proj_dir, ".git"), exist_ok=True)

        f_pdf = os.path.join(sub_a, "fatura.pdf")
        f_png = os.path.join(sub_b, "ekran.png")
        f_mp4 = os.path.join(messy, "klip.mp4")
        f_zip = os.path.join(sub_b, "yedek.zip")
        f_proj = os.path.join(proj_dir, "app.py")

        for fp in (f_pdf, f_png, f_mp4, f_zip, f_proj):
            with open(fp, "wb") as f:
                f.write(b"test-data-content")

        # 1. Dry-Run Preview hiç dosyaya dokunmamalı
        plan = DeepTidyEngine.plan_tidy(
            messy, mode='in_place', grouping='category',
            include_subfolders=True, protect_projects=True, remove_empty_dirs=True
        )
        self.assertTrue(plan['valid'])
        self.assertEqual(plan['total_files'], 4)
        self.assertEqual(len(plan['protected_projects']), 1)
        self.assertEqual(plan['protected_projects'][0]['name'], 'benim_projem')
        self.assertTrue(os.path.exists(f_pdf))

        # 2. Execute Tidy
        res = DeepTidyEngine.execute_tidy(plan)
        self.assertTrue(res['success'])
        self.assertEqual(res['moved_count'], 4)
        self.assertEqual(res['failed_count'], 0)
        self.assertGreaterEqual(res['removed_empty_dirs'], 2)
        self.assertIsNotNone(res['batch_id'])

        # Dosyalar temiz kategorilere taşınmış olmalı
        self.assertTrue(os.path.exists(os.path.join(messy, "01_Belgeler", "fatura.pdf")))
        self.assertTrue(os.path.exists(os.path.join(messy, "02_Görseller", "ekran.png")))
        self.assertTrue(os.path.exists(os.path.join(messy, "03_Videolar", "klip.mp4")))
        self.assertTrue(os.path.exists(os.path.join(messy, "06_Arşivler", "yedek.zip")))
        # Kod projesi dokunulmamış olmalı
        self.assertTrue(os.path.exists(f_proj))
        # Boş kalan eski alt klasörler silinmiş olmalı
        self.assertFalse(os.path.exists(sub_a))
        self.assertFalse(os.path.exists(sub_b))

        # 3. 1-Click Full Batch Undo
        undo_res = DeepTidyEngine.undo_tidy(res['batch_id'], root_folder=messy)
        self.assertTrue(undo_res['success'])
        self.assertEqual(undo_res['restored_count'], 4)
        self.assertTrue(os.path.exists(f_pdf))
        self.assertTrue(os.path.exists(f_png))
        self.assertTrue(os.path.exists(f_mp4))
        self.assertTrue(os.path.exists(f_zip))

    def test_03_deep_tidy_date_and_hybrid_modes(self):
        d_folder = os.path.join(self.work_dir, "date_test")
        os.makedirs(d_folder, exist_ok=True)
        fp = os.path.join(d_folder, "notlar.txt")
        with open(fp, "w", encoding="utf-8") as f:
            f.write("hello")

        plan_date = DeepTidyEngine.plan_tidy(d_folder, mode='in_place', grouping='date')
        self.assertTrue(plan_date['valid'])
        self.assertEqual(plan_date['total_files'], 1)

        plan_hybrid = DeepTidyEngine.plan_tidy(d_folder, mode='in_place', grouping='hybrid')
        self.assertTrue(plan_hybrid['valid'])
        self.assertEqual(plan_hybrid['total_files'], 1)
        self.assertIn("01_Belgeler", plan_hybrid['operations'][0]['dst_dir'])

    def test_04_sqlite_fts5_turkish_folding_incremental_and_top15(self):
        idx_root = os.path.join(self.work_dir, "fts_root")
        cat_a = os.path.join(idx_root, "05_Belgeler")
        os.makedirs(cat_a, exist_ok=True)

        p_tr = os.path.join(cat_a, "İSTANBUL_ışık_öğrenci.pdf")
        with open(p_tr, "wb") as f:
            f.write(b"x" * 4096)

        # Top 15 kontrolü için 18 dosya üret
        for i in range(18):
            with open(os.path.join(cat_a, f"dosya_{i:02d}.bin"), "wb") as f:
                f.write(b"a" * ((i + 1) * 512))

        sync1 = FastIndex.sync_root(idx_root, force=True)
        self.assertGreaterEqual(sync1['updated_dirs'], 2)

        # İkinci artımlı tarama değişmeyen klasörleri atlamalı
        sync2 = FastIndex.sync_root(idx_root, force=False)
        self.assertEqual(sync2['updated_dirs'], 0)

        # Türkçe katlamalı arama: 'isik' -> 'İSTANBUL_ışık_öğrenci.pdf' eşleşmeli!
        self.assertEqual(tr_fold("İSTANBUL_ışık_öğrenci"), "istanbul_isik_ogrenci")
        hits_isik = SearchEngine.search(idx_root, query="isik")
        self.assertTrue(any("ışık" in r['name'] for r in hits_isik), f"Beklenen Türkçe eşleşme yok: {hits_isik}")

        hits_ogr = SearchEngine.search(idx_root, query="ogrenci")
        self.assertTrue(any("öğrenci" in r['name'] for r in hits_ogr))

        # Top 15 Depolama Analizi (eski sürümde 10 ile sınırlıydı, artık 15!)
        summary = StorageAnalyzer.analyze_folder(idx_root, force_refresh=True)
        self.assertEqual(summary['total_files'], 19)
        self.assertEqual(len(summary['largest_files']), 15)

    def test_05_webp_disk_thumbnail_cache_and_readonly_readiness(self):
        img_path = os.path.join(self.work_dir, "sample_thumb.png")
        Image.new("RGBA", (320, 200), (50, 140, 230, 255)).save(img_path)

        pil_img = ThumbnailEngine.extract_pil_thumbnail(img_path, 160, 100, theme_mode='obsidian')
        self.assertIsNotNone(pil_img)
        self.assertEqual(pil_img.size, (160, 100))

        # L2 WebP disk önbelleği dosyasının üretildiğini doğrula
        ckey = ThumbnailEngine._content_key(img_path, 160, 100, theme_mode='obsidian')
        disk_p = ThumbnailEngine._disk_path_for_key(ckey)
        self.assertTrue(os.path.exists(disk_p), f"WebP önbellek dosyası oluşturulmadı: {disk_p}")

        # Salt-okunur dosya is_file_ready tarafından kilitli sanılmamalı
        ro_file = os.path.join(self.work_dir, "salt_okunur.txt")
        with open(ro_file, "w", encoding="utf-8") as f:
            f.write("readonly")
        os.chmod(ro_file, stat.S_IREAD)
        try:
            self.assertTrue(is_file_ready(ro_file))
        finally:
            os.chmod(ro_file, stat.S_IWRITE)

        # Undo bastırma kontrolü: bastırılan dosya organize_file ile taşınmamalı
        sup_file = os.path.join(self.work_dir, "suppressed.pdf")
        with open(sup_file, "w", encoding="utf-8") as f:
            f.write("keep")
        SecurityBackupEngine.suppress_path(sup_file, seconds=30.0)
        self.assertIsNone(organize_file(sup_file, os.path.join(self.work_dir, "out_target")))
        self.assertTrue(os.path.exists(sup_file))

    def test_06_official_icon_assets_and_ui_chart_generators(self):
        from glass_engine import GlassArtEngine, resolve_asset_path

        # 1. Çoklu çözünürlüklü Windows .ico doğrulaması (16..256 px — tam 7 boyut)
        ico_path = resolve_asset_path("app_icon.ico")
        self.assertTrue(os.path.exists(ico_path), f"app_icon.ico bulunamadı: {ico_path}")
        with Image.open(ico_path) as ico_img:
            sizes = sorted(ico_img.info.get("sizes", set()))
        expected_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
        self.assertEqual(sizes, expected_sizes, f".ico boyutları eksik: {sizes}")

        # 2. Şeffaf arka planlı yüksek çözünürlüklü PNG kaynak dosyası doğrulaması
        src_png = resolve_asset_path(os.path.join("assets", "app_icon_source.png"))
        self.assertTrue(os.path.exists(src_png))
        with Image.open(src_png) as png_img:
            self.assertEqual(png_img.mode, "RGBA")
            self.assertGreaterEqual(png_img.width, 512)
            # Köşe pikselleri tamamen şeffaf olmalı (siyah çerçeve yok)
            for cx, cy in ((0, 0), (png_img.width - 1, 0), (0, png_img.height - 1), (png_img.width - 1, png_img.height - 1)):
                self.assertEqual(png_img.getpixel((cx, cy))[3], 0, f"Köşe ({cx},{cy}) şeffaf değil!")

        # 3. Logo, Donut, Area Sparkline ve Klasör İkonu üreticileri
        logo_pil = GlassArtEngine.get_app_logo_pil(64)
        self.assertEqual(logo_pil.size, (64, 64))
        self.assertEqual(logo_pil.mode, "RGBA")

        donut = GlassArtEngine.get_donut_chart(68.5, center_top="%68", center_sub="1 TB", size=110, theme_mode='obsidian')
        self.assertIsNotNone(donut)
        spark = GlassArtEngine.get_area_sparkline([10, 35, 22, 68, 90], width=200, height=70, theme_mode='obsidian')
        self.assertIsNotNone(spark)
        tile_ic = GlassArtEngine.get_folder_tile_icon('documents', size=44, theme_mode='obsidian')
        self.assertIsNotNone(tile_ic)

    def test_07_tags_favorites_and_smart_cleaner(self):
        from tags_manager import TagsFavoritesManager
        from smart_cleaner import SmartCleanerEngine

        # 1. Favori ve Renkli Etiketler
        sample = os.path.join(self.work_dir, "tagged_doc.txt")
        with open(sample, "w", encoding="utf-8") as f:
            f.write("tagged content")

        self.assertFalse(TagsFavoritesManager.is_favorite(sample))
        self.assertTrue(TagsFavoritesManager.toggle_favorite(sample))
        self.assertTrue(TagsFavoritesManager.is_favorite(sample))
        self.assertTrue(TagsFavoritesManager.toggle_tag(sample, "İş"))
        self.assertIn("İş", TagsFavoritesManager.get_tags(sample))

        # '#iş' ve '⭐' arama çözümü
        tag_hits = TagsFavoritesManager.search_by_tag_or_star("#iş")
        self.assertTrue(any(os.path.normcase(x['path']) == os.path.normcase(sample) for x in tag_hits))
        star_hits = TagsFavoritesManager.search_by_tag_or_star("⭐")
        self.assertTrue(any(os.path.normcase(x['path']) == os.path.normcase(sample) for x in star_hits))

        # 2. Akıllı Temizlik Asistanı (Boş klasör + Birebir Kopya)
        cl_root = os.path.join(self.work_dir, "cleaner_root")
        empty_sub = os.path.join(cl_root, "bos_klasor")
        os.makedirs(empty_sub, exist_ok=True)
        dup_a = os.path.join(cl_root, "dup_a.bin")
        dup_b = os.path.join(cl_root, "dup_b.bin")
        payload = b"SMART_CLEANER_DUP_DATA" * 128
        for dp in (dup_a, dup_b):
            with open(dp, "wb") as f:
                f.write(payload)

        res = SmartCleanerEngine.scan(roots=[cl_root], downloads_dir="", large_mb=1, stale_days=30)
        self.assertEqual(len(res["empty_dirs"]), 1)
        self.assertEqual(len(res["duplicates"]), 1)
        # Tarama asla dosya silmemeli
        self.assertTrue(os.path.exists(dup_a) and os.path.exists(dup_b) and os.path.exists(empty_sub))

    def test_08_bundled_fonts_and_typography_presets(self):
        fonts_dir = os.path.join(ROOT_DIR, "assets", "fonts")
        expected_ttfs = [
            "PlusJakartaSans-Regular.ttf", "PlusJakartaSans-Bold.ttf",
            "Inter-Regular.ttf", "Inter-Bold.ttf",
        ]
        for fname in expected_ttfs:
            fp = os.path.join(fonts_dir, fname)
            self.assertTrue(os.path.exists(fp) and os.path.getsize(fp) > 20_000, f"Eksik font: {fp}")

        FluentTheme.set_font_preset("jakarta_inter")
        self.assertEqual(FluentTheme.display_font_family(), "Plus Jakarta Sans")
        self.assertEqual(FluentTheme.body_font_family(), "Inter")
        self.assertEqual(FluentTheme.mono_font_family(), "Cascadia Mono")
        self.assertTrue(os.path.exists(FluentTheme.get_pil_font_path(bold=True)))
        self.assertEqual(len(FluentTheme.list_font_presets()), 5)

    def test_09_hybrid_icon_and_color_emoji_engine(self):
        from icon_engine import IconEngine

        # 1. Tam renkli Windows 11 Fluent emoji doğrulaması (monokrom değil!)
        wave = IconEngine.emoji_pil("👋", size=32)
        self.assertEqual(wave.size, (32, 32))
        self.assertEqual(wave.mode, "RGBA")
        pixels = list(wave.get_flattened_data()) if hasattr(wave, "get_flattened_data") else list(wave.getdata())
        has_true_color = any(r != g or g != b for r, g, b, a in pixels if a > 40)
        self.assertTrue(has_true_color, "Emoji renkli değil, monokrom çizildi!")

        # 2. Parlayan cam küre + renkli emoji ve vektör UI ikonları
        orb = IconEngine.orb_emoji("🧠", size=44, color_hex="#6366F1", theme_mode="obsidian")
        self.assertIsNotNone(orb)
        for vname in ("home", "tidy", "folder", "sparkles", "cleaner", "star", "settings", "search", "sun", "moon", "bell", "eye"):
            vec = IconEngine.vector(vname, size=18, color="#FFFFFF")
            self.assertIsNotNone(vec)


if __name__ == "__main__":
    unittest.main(verbosity=2)
