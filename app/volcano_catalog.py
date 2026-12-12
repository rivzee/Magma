"""Catalog of 26 Active Volcanoes Across All 5 Major Indonesian Regions (PVMBG).

Contains authentic geographic coordinates, summit elevations (mdpl), volcano types,
region groupings, characteristic hazard profiles, and nearby villages/posko for
simulation mode when live MAGMA API credentials are not configured.
"""

from __future__ import annotations

from typing import Any, Dict, List


def _v(
    vid: str,
    gunung: str,
    wilayah: str,
    lokasi: str,
    lat: float,
    lon: float,
    elevasi_mdpl: int,
    tipe: str,
    level_kode: int,
    vona: str,
    kolom_abu: str,
    vd: int,
    guguran: int,
    tremor: float,
    r_main: float,
    r_sect: float,
    arah_sect: str,
    arah_kode: str,
    sektor_sudut: List[tuple],
    karakter_bahaya: str,
    dampak_khusus: str,
    posko: str,
    waktu: str,
    desa: List[Dict[str, Any]],
) -> Dict[str, Any]:
    lvl_map = {1: "Level I (Normal)", 2: "Level II (Waspada)", 3: "Level III (Siaga)", 4: "Level IV (Awas)"}
    tz_lbl = waktu.split()[-1] if waktu else "WIB"
    riwayat = [
        {
            "waktu": waktu,
            "status": lvl_map[level_kode],
            "ringkasan": f"Kolom abu {kolom_abu}. Radius bahaya {r_main:g} km & sektoral {r_sect:g} km ({arah_sect}).",
        },
        {
            "waktu": f"2026-12-12 06:00 {tz_lbl}",
            "status": lvl_map[level_kode],
            "ringkasan": f"Kegempaan terekam {max(0, guguran - 3)}x guguran dan {max(0, vd - 1)}x vulkanik dalam; tremor {max(0.2, round(tremor - 0.3, 1))} mm.",
        },
        {
            "waktu": f"2026-12-11 18:00 {tz_lbl}",
            "status": lvl_map[max(1, level_kode - 1)] if level_kode >= 3 else lvl_map[level_kode],
            "ringkasan": f"Pemantauan rutin Pos PGA {gunung}: aktivitas permukaan teramati dalam batas rekomendasi PVMBG.",
        },
    ]
    return {
        "id": vid,
        "is_simulation": True,
        "simulation_banner": "Mode Simulasi",
        "gunung": gunung,
        "wilayah": wilayah,
        "lokasi": lokasi,
        "koordinat": {"lat": lat, "lon": lon},
        "elevasi_mdpl": elevasi_mdpl,
        "tipe_gunung": tipe,
        "level_kode": level_kode,
        "level_aktivitas": lvl_map[level_kode],
        "kode_vona": vona,
        "kolom_abu": kolom_abu,
        "kegempaan": {
            "vulkanik_dalam": vd,
            "guguran": guguran,
            "tremor_amplitudo_mm": tremor,
            "ringkasan": f"{guguran}x Guguran, {vd}x Vulkanik Dalam, Tremor {tremor} mm",
        },
        "radius_utama_km": r_main,
        "radius_sektoral_km": r_sect,
        "arah_sektoral": arah_sect,
        "arah_sektoral_kode": arah_kode,
        "sektor_sudut": sektor_sudut,
        "karakter_bahaya": karakter_bahaya,
        "dampak_khusus": dampak_khusus,
        "posko_utama": posko,
        "waktu_rilis": waktu,
        "riwayat_rilis": riwayat,
        "desa": desa,
    }


INDONESIA_VOLCANOES: Dict[str, Dict[str, Any]] = {
    # ==================== SUMATERA ====================
    "sinabung": _v(
        "sinabung", "G. Sinabung", "Sumatera", "Karo, Sumatera Utara",
        3.1700, 98.3920, 2460, "Stratovulkan", 2, "YELLOW", "300 m Putih-Kelabu ke Tenggara",
        4, 11, 1.8, 3.0, 5.0, "Selatan - Timur", "S-T", [(110, 195)],
        "Kubah lava di puncak berpotensi runtuh menghasilkan awan panas guguran ke lembah Sungai Laborus serta hujan abu ke permukiman sekitar Kabanjahe dan Berastagi.",
        "Material endapan awan panas di hulu Sungai Laborus sangat rawan memicu banjir lahar hujan saat curah hujan tinggi.",
        "Posko Kabanjahe & Berastagi, Kab. Karo (9.5 km di luar area bahaya). Siaga 24 Jam: Pos PGA Sinabung & BPBD Karo.",
        "2026-12-12 12:00 WIB",
        [
            {"id": "bekerah", "nama": "Desa Bekerah", "kecamatan": "Naman Teran", "lat": 3.1440, "lon": 98.4190, "arah": "Tenggara", "bts_data_ok": False},
            {"id": "sukameriah", "nama": "Desa Sukameriah", "kecamatan": "Payung", "lat": 3.1350, "lon": 98.3820, "arah": "Selatan", "bts_data_ok": True},
            {"id": "berastagi", "nama": "Posko Berastagi", "kecamatan": "Berastagi", "lat": 3.1920, "lon": 98.5080, "arah": "Timur", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "marapi": _v(
        "marapi", "G. Marapi", "Sumatera", "Agam & Tanah Datar, Sumatera Barat",
        -0.3810, 100.4730, 2891, "Stratovulkan Kompleks", 3, "ORANGE", "700 m Kelabu Tebal ke Barat Laut",
        9, 16, 3.6, 4.5, 6.0, "Utara - Barat Laut", "U-BL", [(300, 360)],
        "Erupsi eksplosif freatik-magmatik sering terjadi mendadak dengan lontaran batu pijar di sekitar Kawah Verbeek dan hujan abu tebal ke Bukittinggi serta Padang Panjang.",
        "Aliran sungai berhulu di puncak (Batang Malana, Batang Anai) sangat rawan banjir lahar dingin (galodo) saat hujan lebat.",
        "Posko Bukittinggi & Batusangkar (11 km dari puncak). Siaga 24 Jam: Pos PGA Marapi Bukittinggi & BPBD Agam.",
        "2026-12-12 13:15 WIB",
        [
            {"id": "batupalano", "nama": "Nagari Batu Palano", "kecamatan": "Sungai Pua", "lat": -0.3510, "lon": 100.4350, "arah": "Barat Laut", "bts_data_ok": False},
            {"id": "rubai", "nama": "Nagari Koto Baru", "kecamatan": "X Koto", "lat": -0.4090, "lon": 100.4150, "arah": "Barat Daya", "bts_data_ok": True},
            {"id": "bukittinggi", "nama": "Posko Bukittinggi", "kecamatan": "Mandiangin", "lat": -0.3050, "lon": 100.3690, "arah": "Barat Laut", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "kerinci": _v(
        "kerinci", "G. Kerinci", "Sumatera", "Kerinci (Jambi) & Solok Selatan (Sumbar)",
        -1.6970, 101.2640, 3805, "Stratovulkan", 2, "YELLOW", "400 m Putih-Kelabu ke Timur Laut",
        5, 4, 2.0, 3.0, 4.0, "Timur Laut", "TL", [(20, 80)],
        "Sebagai gunung api tertinggi di Indonesia, hembusan abu kawah mudah terbawa angin kencang ke perkebunan teh Kayu Aro dan jalur penerbangan regional Sumatera.",
        "Pendakian ke puncak wajib ditutup total dalam radius 3 km karena potensi lontaran material vulkanik mendadak.",
        "Posko Kayu Aro, Kab. Kerinci (8.5 km selatan puncak). Siaga 24 Jam: Pos PGA Kerinci & BPBD Kerinci.",
        "2026-12-12 11:30 WIB",
        [
            {"id": "kersiktuo", "nama": "Desa Kersik Tuo", "kecamatan": "Kayu Aro", "lat": -1.7680, "lon": 101.2610, "arah": "Selatan", "bts_data_ok": True, "is_posko": True},
            {"id": "batanghari", "nama": "Desa Sungai Bendung Air", "kecamatan": "Kayu Aro", "lat": -1.7350, "lon": 101.2450, "arah": "Barat Daya", "bts_data_ok": True},
        ],
    ),
    "dempo": _v(
        "dempo", "G. Dempo", "Sumatera", "Pagar Alam, Sumatera Selatan",
        -4.0160, 103.1280, 3173, "Stratovulkan", 2, "YELLOW", "150 m Putih Tipis di atas Kawah",
        3, 0, 1.2, 1.0, 2.0, "Utara (Bukaan Kawah)", "U", [(330, 360), (0, 30)],
        "Danau kawah asam di puncak berpotensi menghasilkan erupsi freatik mendadak dan hembusan gas beracun ke arah bukaan kawah utara.",
        "Warga dan wisatawan dilarang mendekati bibir kawah serta dilarang bermalam di dalam radius 1-2 km bukaan kawah.",
        "Posko Pagar Alam (10 km timur puncak). Siaga 24 Jam: Pos PGA Dempo & BPBD Pagar Alam.",
        "2026-12-12 11:00 WIB",
        [
            {"id": "pagaralam", "nama": "Posko Pagar Alam", "kecamatan": "Pagar Alam Utara", "lat": -4.0210, "lon": 103.2450, "arah": "Timur", "bts_data_ok": True, "is_posko": True},
            {"id": "dempo_utara", "nama": "Kel. Gunung Dempo", "kecamatan": "Pagar Alam Selatan", "lat": -4.0350, "lon": 103.1750, "arah": "Tenggara", "bts_data_ok": True},
        ],
    ),
    "anak_krakatau": _v(
        "anak_krakatau", "G. Anak Krakatau", "Sumatera", "Selat Sunda, Lampung Selatan",
        -6.1020, 105.4230, 157, "Kaldera / Kerucut Vulkanik", 2, "ORANGE", "500 m Kelabu ke Barat Daya",
        6, 8, 2.5, 5.0, 5.0, "Keliling Pulau Gunung", "360", [(0, 360)],
        "Aktivitas strombolian dengan lontaran batu pijar dan kolom abu di perairan Selat Sunda. Nelayan dan kapal dilarang mendekat radius 5 km dari kawah.",
        "Pemantauan deformasi tubuh gunung dilakukan ketat bersama BMKG untuk mengantisipasi potensi longsoran lereng bawah laut.",
        "Pos Pantau Pasauran (Banten) & Kalianda (Lampung). Siaga 24 Jam: Pos PGA Anak Krakatau & BPBD Lampung Selatan.",
        "2026-12-12 12:40 WIB",
        [
            {"id": "sebesi", "nama": "Pulau Sebesi", "kecamatan": "Rajabasa", "lat": -5.9480, "lon": 105.4950, "arah": "Utara", "bts_data_ok": True, "is_posko": True},
            {"id": "rakata", "nama": "Perairan Rakata (Zona Steril)", "kecamatan": "Selat Sunda", "lat": -6.1420, "lon": 105.4420, "arah": "Tenggara", "bts_data_ok": False},
        ],
    ),

    # ==================== JAWA ====================
    "tangkuban_parahu": _v(
        "tangkuban_parahu", "G. Tangkuban Parahu", "Jawa", "Bandung Barat & Subang, Jawa Barat",
        -6.7700, 107.6000, 2084, "Stratovulkan", 1, "GREEN", "50 m Asap Putih Tipis",
        1, 0, 0.5, 0.5, 1.0, "Kawah Ratu & Ecoma", "KR", [(0, 90)],
        "Status Normal. Ancaman utama tetap berupa hembusan gas vulkanik konsentrasi tinggi (CO2/H2S) di dasar Kawah Ratu, Kawah Upas, dan Kawah Domas.",
        "Wisatawan dilarang turun ke dasar kawah dan wajib segera menjauh apabila mencium bau belerang menyengat.",
        "Pos Pantau Cikole, Lembang (5.5 km selatan puncak). Siaga 24 Jam: Pos PGA Tangkuban Parahu & BPBD KBB.",
        "2026-12-12 10:00 WIB",
        [
            {"id": "cikole", "nama": "Desa Cikole (Posko Lembang)", "kecamatan": "Lembang", "lat": -6.8080, "lon": 107.6480, "arah": "Tenggara", "bts_data_ok": True, "is_posko": True},
            {"id": "ciater", "nama": "Desa Ciater", "kecamatan": "Ciater", "lat": -6.7380, "lon": 107.6520, "arah": "Timur Laut", "bts_data_ok": True},
        ],
    ),
    "papandayan": _v(
        "papandayan", "G. Papandayan", "Jawa", "Garut, Jawa Barat",
        -7.3200, 107.7300, 2665, "Stratovulkan", 1, "GREEN", "80 m Asap Solfatara Putih",
        1, 0, 0.4, 0.5, 1.0, "Kawah Mas & Baru", "KM", [(20, 110)],
        "Aktivitas solfatara normal dengan potensi gas beracun lokal di sekitar Kawah Mas dan Kawah Baru.",
        "Pengunjung Taman Wisata Alam tetap mengikuti jalur resmi dan menjauhi celah solfatara aktif.",
        "Posko Cisurupan, Garut (8.2 km timur puncak). Siaga 24 Jam: Pos PGA Papandayan & BPBD Garut.",
        "2026-12-12 10:00 WIB",
        [
            {"id": "cisurupan", "nama": "Posko Cisurupan", "kecamatan": "Cisurupan", "lat": -7.3350, "lon": 107.8050, "arah": "Timur", "bts_data_ok": True, "is_posko": True},
            {"id": "karamatwangi", "nama": "Desa Karamatwangi", "kecamatan": "Cisurupan", "lat": -7.3280, "lon": 107.7680, "arah": "Timur", "bts_data_ok": True},
        ],
    ),
    "slamet": _v(
        "slamet", "G. Slamet", "Jawa", "Banyumas, Purbalingga, Pemalang, Tegal, Brebes (Jateng)",
        -7.2420, 109.2080, 3428, "Stratovulkan", 2, "YELLOW", "250 m Putih Tebal ke Barat",
        4, 2, 1.6, 2.0, 3.0, "Barat - Barat Laut", "B-BL", [(250, 320)],
        "Peningkatan kegempaan vulkanik dan embusan asap kawah. Ancaman berupa lontaran batu pijar dan hujan abu di lereng atas.",
        "Seluruh jalur pendakian (Bambangan, Guci, Baturraden) direkomendasikan dibatasi di luar radius 2 km puncak.",
        "Posko Gambuhan (Pemalang) & Baturraden (Banyumas). Siaga 24 Jam: Pos PGA Slamet & BPBD Jateng.",
        "2026-12-12 12:00 WIB",
        [
            {"id": "bambangan", "nama": "Desa Kutabawa (Bambangan)", "kecamatan": "Karangreja", "lat": -7.2350, "lon": 109.2720, "arah": "Timur", "bts_data_ok": True},
            {"id": "guci", "nama": "Posko Guci", "kecamatan": "Bumijawa", "lat": -7.1990, "lon": 109.1640, "arah": "Barat Laut", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "merapi": _v(
        "merapi", "G. Merapi", "Jawa", "DI Yogyakarta & Jawa Tengah",
        -7.5407, 110.4457, 2968, "Stratovulkan", 3, "ORANGE", "600 m Putih-Kelabu ke Barat Daya",
        5, 29, 3.2, 5.0, 7.0, "Selatan - Barat Daya", "S-BD", [(175, 245)],
        "Pertumbuhan kubah lava Barat Daya dan Tengah sangat aktif, memicu guguran lava pijar dan awan panas guguran (wedhus gembel) ke alur Kali Boyong, Bedog, Krasak, Bebeng, serta Woro.",
        "Masyarakat dilarang beraktivitas di lembah sungai berhulu Merapi hingga jarak 7 km saat cuaca mendung atau hujan di puncak karena ancaman lahar hujan.",
        "Barak Pengungsian Glagaharjo & Pakem, Sleman (8.5 km di luar area bahaya). Siaga 24 Jam: BPPTKG Yogyakarta & BPBD Sleman.",
        "2026-12-12 13:45 WIB",
        [
            {"id": "kalitengah", "nama": "Dusun Kalitengah Lor", "kecamatan": "Cangkringan", "lat": -7.5840, "lon": 110.4520, "arah": "Selatan", "bts_data_ok": False},
            {"id": "turgo", "nama": "Dusun Turgo", "kecamatan": "Pakem", "lat": -7.5865, "lon": 110.4220, "arah": "Barat Daya", "bts_data_ok": True},
            {"id": "tlogolele", "nama": "Desa Tlogolele", "kecamatan": "Selo", "lat": -7.5230, "lon": 110.4090, "arah": "Barat Laut", "bts_data_ok": True},
            {"id": "glagaharjo", "nama": "Posko Glagaharjo", "kecamatan": "Cangkringan", "lat": -7.6060, "lon": 110.4580, "arah": "Selatan", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "kelud": _v(
        "kelud", "G. Kelud", "Jawa", "Kediri, Blitar, Malang (Jawa Timur)",
        -7.9300, 112.3080, 1731, "Stratovulkan", 1, "GREEN", "Visual Cerah, Tidak Teramati Asap",
        0, 0, 0.3, 1.0, 2.0, "Area Kawah Danau", "KD", [(0, 360)],
        "Status Normal. Karakter historis G. Kelud adalah erupsi eksplosif singkat dengan lontaran kerikil dan abu luas; saat ini terpantau tenang.",
        "Tetap patuhi batas aman kunjungan di sekitar terowongan dan danau kawah.",
        "Posko Ngancar, Kab. Kediri (7.5 km barat puncak). Siaga 24 Jam: Pos PGA Kelud & BPBD Kediri.",
        "2026-12-12 10:00 WIB",
        [
            {"id": "sugihwaras", "nama": "Desa Sugihwaras (Posko Ngancar)", "kecamatan": "Ngancar", "lat": -7.9420, "lon": 112.2420, "arah": "Barat", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "bromo": _v(
        "bromo", "G. Bromo", "Jawa", "Probolinggo & Pasuruan, Jawa Timur",
        -7.9425, 112.9530, 2329, "Kaldera / Kerucut", 2, "YELLOW", "250 m Putih Tipis ke Barat",
        2, 0, 1.5, 1.0, 2.0, "Kaldera Laut Pasir", "KLP", [(240, 310)],
        "Hembusan asap kawah menerus dengan potensi erupsi freatik mendadak dan hujan abu tipis di kawasan Laut Pasir serta permukiman Tengger.",
        "Wisatawan dan pelaku wisata kuda/jip dilarang mendekati bibir kawah dalam radius 1 km.",
        "Pos Pantau Cemoro Lawang, Probolinggo (3.6 km di luar kawah aktif). Siaga 24 Jam: Pos PGA Bromo & BPBD Probolinggo.",
        "2026-12-12 12:00 WIB",
        [
            {"id": "cemoro", "nama": "Cemoro Lawang", "kecamatan": "Sukapura", "lat": -7.9245, "lon": 112.9610, "arah": "Timur Laut", "bts_data_ok": True},
            {"id": "ngadisari", "nama": "Posko Ngadisari", "kecamatan": "Sukapura", "lat": -7.9160, "lon": 112.9630, "arah": "Utara", "bts_data_ok": True, "is_posko": True},
            {"id": "wonokitri", "nama": "Desa Wonokitri", "kecamatan": "Tosari", "lat": -7.9050, "lon": 112.9110, "arah": "Barat Laut", "bts_data_ok": True},
        ],
    ),
    "semeru": _v(
        "semeru", "G. Semeru", "Jawa", "Lumajang & Malang, Jawa Timur",
        -8.1077, 112.9224, 3676, "Stratovulkan", 2, "ORANGE", "500 m Putih-Kelabu ke Tenggara",
        3, 18, 2.4, 3.0, 8.0, "Tenggara (Besuk Kobokan)", "TG", [(110, 160)],
        "Letusan strombolian rutin di Kawah Jonggring Saloko disertai guguran lava dan potensi awan panas sejauh 8 km menyusuri lembah Besuk Kobokan.",
        "Warga dilarang beraktivitas dalam jarak 500 m dari tepi sungai sepanjang Besuk Kobokan karena risiko lahar hujan dan perluasan awan panas.",
        "Posko Pengungsian Candipuro, Lumajang (10.5 km di luar jalur lahar). Siaga 24 Jam: Pos PGA Semeru & BPBD Lumajang.",
        "2026-12-12 12:30 WIB",
        [
            {"id": "supiturang", "nama": "Desa Supiturang", "kecamatan": "Pronojiwo", "lat": -8.1650, "lon": 112.9760, "arah": "Tenggara", "bts_data_ok": False},
            {"id": "sumberwuluh", "nama": "Desa Sumberwuluh", "kecamatan": "Candipuro", "lat": -8.1790, "lon": 113.0010, "arah": "Tenggara", "bts_data_ok": True},
            {"id": "candipuro", "nama": "Posko Candipuro", "kecamatan": "Candipuro", "lat": -8.1480, "lon": 113.0120, "arah": "Timur", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "raung": _v(
        "raung", "G. Raung", "Jawa", "Banyuwangi, Bondowoso, Jember (Jawa Timur)",
        -8.1250, 114.0420, 3332, "Stratovulkan Kaldera", 2, "YELLOW", "300 m Kelabu Tipis ke Timur",
        3, 5, 1.7, 3.0, 3.0, "Keliling Kaldera Puncak", "360", [(0, 360)],
        "Hembusan abu dari kerucut dalam kaldera berpotensi mengganggu jarak pandang lokal dan operasional bandara Banyuwangi jika kolom abu meningkat.",
        "Pendaki dilarang turun ke dasar kaldera dan berkemah di bibir kaldera dalam radius 3 km.",
        "Posko Songgon, Banyuwangi (12 km tenggara puncak). Siaga 24 Jam: Pos PGA Raung & BPBD Banyuwangi.",
        "2026-12-12 11:45 WIB",
        [
            {"id": "sumberarum", "nama": "Desa Sumberarum", "kecamatan": "Songgon", "lat": -8.1850, "lon": 114.1120, "arah": "Tenggara", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "ijen": _v(
        "ijen", "G. Ijen", "Jawa", "Banyuwangi & Bondowoso, Jawa Timur",
        -8.0580, 114.2420, 2386, "Stratovulkan Danau Kawah", 1, "GREEN", "100 m Asap Solfatara Putih",
        1, 0, 0.6, 1.5, 1.5, "Bibir & Dasar Kawah", "360", [(0, 360)],
        "Ancaman khas G. Ijen adalah bualan gas beracun (CO2, H2S, SO2) dari danau kawah sangat asam yang dapat meluap tiba-tiba ke area penambang belerang dan wisatawan.",
        "Wajib membawa masker respirator gas dan tidak turun ke tepi danau kawah saat bau gas menyengat atau kabut tebal.",
        "Pos Paltuding, Licin (3.2 km barat daya kawah). Siaga 24 Jam: Pos PGA Ijen & BPBD Banyuwangi.",
        "2026-12-12 10:30 WIB",
        [
            {"id": "paltuding", "nama": "Pos Paltuding", "kecamatan": "Licin", "lat": -8.0710, "lon": 114.2150, "arah": "Barat Daya", "bts_data_ok": True, "is_posko": True},
        ],
    ),

    # ==================== BALI & NUSA TENGGARA ====================
    "agung": _v(
        "agung", "G. Agung", "Bali & Nusa Tenggara", "Karangasem, Bali",
        -8.3430, 115.5080, 3031, "Stratovulkan", 1, "GREEN", "Visual Cerah, Asap Tipis 50 m",
        1, 0, 0.4, 2.0, 2.0, "Kawah Puncak", "360", [(0, 360)],
        "Status Normal. Area kawah aktif tetap memiliki risiko gas vulkanik lokal dan potensi longsoran tebing kawah.",
        "Pendaki dan masyarakat diimbau tetap memperhatikan rekomendasi resmi PVMBG dan mematuhi jalur aman Besakih.",
        "Posko Rendang, Karangasem (10 km barat daya puncak). Siaga 24 Jam: Pos PGA Agung Rendang & BPBD Bali.",
        "2026-12-12 10:00 WITA",
        [
            {"id": "besakih", "nama": "Desa Besakih", "kecamatan": "Rendang", "lat": -8.3740, "lon": 115.4510, "arah": "Barat Daya", "bts_data_ok": True},
            {"id": "rendang", "nama": "Posko Rendang", "kecamatan": "Rendang", "lat": -8.4150, "lon": 115.4320, "arah": "Barat Daya", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "rinjani": _v(
        "rinjani", "G. Rinjani", "Bali & Nusa Tenggara", "Lombok Timur, Tengah, Utara (NTB)",
        -8.4110, 116.4570, 3726, "Stratovulkan Kaldera", 1, "GREEN", "Visual Cerah di Kerucut Barujari",
        1, 0, 0.5, 1.5, 2.0, "Kerucut G. Barujari", "BJ", [(240, 330)],
        "Status Normal. Aktivitas vulkanik terpusat di kerucut G. Barujari di dalam Danau Segara Anak.",
        "Pendaki dilarang mendekati kerucut G. Barujari dan wajib waspada perubahan cuaca ekstrem di puncak.",
        "Posko Sembalun, Lombok Timur (11 km timur laut). Siaga 24 Jam: Pos PGA Rinjani & BPBD NTB.",
        "2026-12-12 11:00 WITA",
        [
            {"id": "sembalun", "nama": "Posko Sembalun", "kecamatan": "Sembalun", "lat": -8.3680, "lon": 116.5350, "arah": "Timur Laut", "bts_data_ok": True, "is_posko": True},
            {"id": "senaru", "nama": "Desa Senaru", "kecamatan": "Bayan", "lat": -8.3010, "lon": 116.4050, "arah": "Barat Laut", "bts_data_ok": True},
        ],
    ),
    "sangeangapi": _v(
        "sangeangapi", "G. Sangeangapi", "Bali & Nusa Tenggara", "Bima, Nusa Tenggara Barat",
        -8.1970, 119.0700, 1949, "Stratovulkan Pulau", 2, "YELLOW", "200 m Putih-Kelabu ke Barat",
        3, 4, 1.4, 1.5, 3.0, "Timur - Tenggara (Lembah Sori)", "T-TG", [(80, 150)],
        "Erupsi eksplosif kecil dan aliran lava berpotensi mengarah ke lembah sungai menuju pesisir pulau.",
        "Warga dan petani yang berkebun di Pulau Sangeang dilarang mendekati radius 1.5 km puncak serta lembah Sori.",
        "Posko Wera, Kab. Bima (15 km di daratan Sumbawa). Siaga 24 Jam: Pos PGA Sangeangapi & BPBD Bima.",
        "2026-12-12 12:00 WITA",
        [
            {"id": "wera", "nama": "Posko Wera (Sumbawa)", "kecamatan": "Wera", "lat": -8.3120, "lon": 118.9650, "arah": "Barat Daya", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "ili_lewotolok": _v(
        "ili_lewotolok", "G. Ili Lewotolok", "Bali & Nusa Tenggara", "Lembata, Nusa Tenggara Timur",
        -8.2720, 123.5050, 1423, "Stratovulkan", 2, "ORANGE", "450 m Kelabu ke Barat",
        4, 15, 2.6, 2.0, 3.5, "Selatan - Tenggara - Barat", "S-TG-B", [(120, 260)],
        "Letusan strombolian disertai lontaran lava pijar dan guguran lava menuju sektor selatan-tenggara.",
        "Warga Desa Lamawolo, Lamatokan, dan Jontona diminta mewaspadai bahaya guguran lava, awan panas, serta hujan abu.",
        "Posko Lewoleba, Kab. Lembata (12 km barat daya). Siaga 24 Jam: Pos PGA Ili Lewotolok & BPBD Lembata.",
        "2026-12-12 13:00 WITA",
        [
            {"id": "lamatokan", "nama": "Desa Lamatokan", "kecamatan": "Ile Ape Timur", "lat": -8.2950, "lon": 123.5320, "arah": "Tenggara", "bts_data_ok": False},
            {"id": "jontona", "nama": "Desa Jontona", "kecamatan": "Ile Ape Timur", "lat": -8.3040, "lon": 123.5150, "arah": "Selatan", "bts_data_ok": True},
            {"id": "lewoleba", "nama": "Posko Lewoleba", "kecamatan": "Nubatukan", "lat": -8.3680, "lon": 123.4120, "arah": "Barat Daya", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "lewotobi": _v(
        "lewotobi", "G. Lewotobi Laki-laki", "Bali & Nusa Tenggara", "Flores Timur, NTT",
        -8.5389, 122.7750, 1584, "Stratovulkan Kembar", 3, "ORANGE", "800 m Kelabu ke Barat Daya",
        8, 14, 4.0, 5.0, 6.0, "Barat Daya - Timur Laut", "BD-TL", [(195, 255), (15, 75)],
        "Tekanan magma mendorong naik menghasilkan kolom abu 800 m, lontaran batu pijar, dan potensi guguran awan panas ke arah Barat Daya dan Timur Laut.",
        "Permukiman dalam radius 5 km dan sektor 6 km (Dulipali, Klatanlo, Hokeng Jaya) wajib kosong; waspadai pula lahar hujan di sungai berhulu puncak.",
        "Posko SDK Kemiri, Desa Boru (7.2 km, di luar area bahaya). Siaga 24 Jam: Pusdalops BPBD Flores Timur & Pos PGA Lewotobi.",
        "2026-12-12 14:20 WITA",
        [
            {"id": "dulipali", "nama": "Desa Dulipali", "kecamatan": "Ile Bura", "lat": -8.5260, "lon": 122.7395, "arah": "Barat", "bts_data_ok": True},
            {"id": "klatanlo", "nama": "Desa Klatanlo", "kecamatan": "Wulanggitang", "lat": -8.5688, "lon": 122.7465, "arah": "Barat Daya", "bts_data_ok": False},
            {"id": "hokeng", "nama": "Desa Hokeng Jaya", "kecamatan": "Wulanggitang", "lat": -8.5735, "lon": 122.7540, "arah": "Barat Daya", "bts_data_ok": False},
            {"id": "nawokote", "nama": "Desa Nawokote", "kecamatan": "Wulanggitang", "lat": -8.5780, "lon": 122.7380, "arah": "Barat Daya", "bts_data_ok": True},
            {"id": "boru", "nama": "Desa Boru (Posko SDK Kemiri)", "kecamatan": "Wulanggitang", "lat": -8.5280, "lon": 122.7105, "arah": "Barat", "bts_data_ok": True, "is_posko": True},
            {"id": "pululera", "nama": "Desa Pululera", "kecamatan": "Wulanggitang", "lat": -8.5010, "lon": 122.8165, "arah": "Timur Laut", "bts_data_ok": True},
        ],
    ),

    # ==================== SULAWESI ====================
    "soputan": _v(
        "soputan", "G. Soputan", "Sulawesi", "Minahasa Tenggara, Sulawesi Utara",
        1.1080, 124.7300, 1784, "Stratovulkan", 2, "YELLOW", "300 m Putih-Kelabu ke Barat Daya",
        3, 6, 1.5, 4.0, 6.5, "Barat - Barat Daya", "B-BD", [(210, 285)],
        "Kubah lava puncak berpotensi menghasilkan guguran lava dan awan panas ke arah sektor bukaan barat-barat daya.",
        "Warga di sekitar Sungai Ranowangko, Lawian, dan Popang diimbau mewaspadai lahar hujan.",
        "Posko Tombatu & Silian Raya (9.5 km tenggara). Siaga 24 Jam: Pos PGA Soputan & BPBD Mitra.",
        "2026-12-12 13:00 WITA",
        [
            {"id": "silian", "nama": "Posko Silian Raya", "kecamatan": "Silian Raya", "lat": 1.0450, "lon": 124.7750, "arah": "Tenggara", "bts_data_ok": True, "is_posko": True},
            {"id": "toure", "nama": "Desa Toure", "kecamatan": "Tompaso", "lat": 1.1580, "lon": 124.7820, "arah": "Timur Laut", "bts_data_ok": True},
        ],
    ),
    "lokon": _v(
        "lokon", "G. Lokon", "Sulawesi", "Kota Tomohon, Sulawesi Utara",
        1.3580, 124.7920, 1580, "Stratovulkan", 2, "YELLOW", "150 m Putih Tipis dari Kawah Tompaluan",
        4, 2, 1.3, 1.5, 2.5, "Sektor Kawah Tompaluan", "KT", [(0, 120)],
        "Erupsi freatik mendadak dari Kawah Tompaluan berpotensi melontarkan batu pijar dan hujan abu ke sebagian wilayah Kota Tomohon.",
        "Masyarakat dan wisatawan dilarang mendekati Kawah Tompaluan dalam radius 1.5 km.",
        "Posko Kota Tomohon (5.5 km selatan). Siaga 24 Jam: Pos PGA Lokon Kakaskasen & BPBD Tomohon.",
        "2026-12-12 12:30 WITA",
        [
            {"id": "kakaskasen", "nama": "Posko Kakaskasen (Tomohon)", "kecamatan": "Tomohon Utara", "lat": 1.3350, "lon": 124.8320, "arah": "Tenggara", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "karangetang": _v(
        "karangetang", "G. Karangetang", "Sulawesi", "Kepulauan Sitaro, Sulawesi Utara",
        2.7810, 125.4070, 1784, "Stratovulkan Pulau", 2, "ORANGE", "350 m Putih-Kelabu ke Utara",
        5, 19, 2.3, 2.5, 3.5, "Barat Daya - Selatan", "BD-S", [(160, 240)],
        "Guguran lava pijar aktif dari Kawah Utama menuju lembah Kali Batuawang, Beha Barat, dan Kahetang.",
        "Warga di sepanjang bantaran sungai berhulu puncak wajib waspada awan panas guguran serta banjir lahar saat hujan.",
        "Posko Ondong, Pulau Siau (7.5 km barat). Siaga 24 Jam: Pos PGA Karangetang & BPBD Sitaro.",
        "2026-12-12 13:10 WITA",
        [
            {"id": "kinali", "nama": "Kampung Kinali", "kecamatan": "Siau Barat", "lat": 2.7620, "lon": 125.3820, "arah": "Barat Daya", "bts_data_ok": False},
            {"id": "ondong", "nama": "Posko Ondong", "kecamatan": "Siau Barat", "lat": 2.7550, "lon": 125.3620, "arah": "Barat Daya", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "ruang": _v(
        "ruang", "G. Ruang", "Sulawesi", "Tagulandang, Kepulauan Sitaro, Sulawesi Utara",
        2.3030, 125.3680, 725, "Stratovulkan Pulau", 3, "ORANGE", "900 m Kelabu Tebal ke Barat Laut",
        11, 12, 4.2, 4.0, 6.0, "Pulau Ruang & Pesisir Tagulandang", "PR-TG", [(0, 360)],
        "Erupsi eksplosif pulau gunung api dengan kolom abu tinggi, lontaran batu pijar, dan hujan kerikil hingga ke Pulau Tagulandang.",
        "Seluruh penduduk Pulau Ruang dan pesisir barat Pulau Tagulandang wajib mengungsi menjauhi pantai untuk mengantisipasi potensi awan panas & gelombang tinggi.",
        "Posko Apengsala & Minanga, Pulau Tagulandang (7.5 km timur laut). Siaga 24 Jam: Pos PGA Ruang & BPBD Sitaro.",
        "2026-12-12 14:00 WITA",
        [
            {"id": "pumpente", "nama": "Desa Pumpente (Pulau Ruang)", "kecamatan": "Tagulandang", "lat": 2.3120, "lon": 125.3800, "arah": "Timur Laut", "bts_data_ok": False},
            {"id": "bahoi", "nama": "Kel. Bahoi (Tagulandang)", "kecamatan": "Tagulandang", "lat": 2.3450, "lon": 125.4150, "arah": "Timur Laut", "bts_data_ok": True, "is_posko": True},
        ],
    ),

    # ==================== MALUKU ====================
    "ibu": _v(
        "ibu", "G. Ibu", "Maluku", "Halmahera Barat, Maluku Utara",
        1.4880, 127.6300, 1325, "Stratovulkan", 3, "ORANGE", "1200 m Kelabu Tebal ke Barat",
        10, 22, 3.8, 4.0, 5.5, "Utara (Bukaan Kawah)", "U", [(325, 360), (0, 35)],
        "Erupsi eksplosif berulang disertai lontaran lava pijar dan kolom abu setinggi > 1 km dari puncak ke arah permukiman Kecamatan Ibu dan Tabaru.",
        "Warga dan pengunjung dilarang beraktivitas dalam radius 4 km serta perluasan sektoral 5.5 km ke arah bukaan kawah utara.",
        "Posko Gam Ici & Tongute Ternate, Halmahera Barat (8.5 km barat). Siaga 24 Jam: Pos PGA Ibu & BPBD Halbar.",
        "2026-12-12 15:10 WIT",
        [
            {"id": "sangaji", "nama": "Desa Sangaji Nyeku", "kecamatan": "Tabaru", "lat": 1.5250, "lon": 127.6100, "arah": "Barat Laut", "bts_data_ok": False},
            {"id": "gamici", "nama": "Posko Gam Ici", "kecamatan": "Ibu", "lat": 1.4980, "lon": 127.5520, "arah": "Barat", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "dukono": _v(
        "dukono", "G. Dukono", "Maluku", "Halmahera Utara, Maluku Utara",
        1.6930, 127.8940, 1229, "Kompleks Vulkanik", 2, "ORANGE", "600 m Putih-Kelabu ke Timur",
        4, 9, 2.8, 3.0, 4.0, "Kawah Malupang Warirang", "MW", [(45, 135)],
        "Erupsi abu menerus dari Kawah Malupang Warirang yang kerap menurunkan hujan abu ke wilayah Tobelo dan Galela sesuai arah angin.",
        "Masyarakat disarankan selalu menyediakan masker di rumah dan menghindari pendakian dalam radius 3 km kawah.",
        "Posko Tobelo, Halmahera Utara (13 km timur laut). Siaga 24 Jam: Pos PGA Dukono & BPBD Halut.",
        "2026-12-12 14:30 WIT",
        [
            {"id": "mamuya", "nama": "Desa Mamuya", "kecamatan": "Galela", "lat": 1.7750, "lon": 127.9320, "arah": "Timur Laut", "bts_data_ok": True},
            {"id": "tobelo", "nama": "Posko Tobelo", "kecamatan": "Tobelo", "lat": 1.7320, "lon": 128.0050, "arah": "Timur Laut", "bts_data_ok": True, "is_posko": True},
        ],
    ),
    "gamalama": _v(
        "gamalama", "G. Gamalama", "Maluku", "Kota Ternate, Maluku Utara",
        0.8080, 127.3300, 1715, "Stratovulkan Pulau", 2, "YELLOW", "200 m Putih Tipis ke Tenggara",
        3, 2, 1.4, 1.5, 2.5, "Sektor Puncak & Sungai Berhulu Puncak", "360", [(0, 360)],
        "Gunung api pulau yang dikelilingi permukiman padat Kota Ternate; ancaman utama berupa erupsi freatik, hujan abu, dan lahar hujan di alur sungai (barangka).",
        "Warga yang tinggal di dekat alur barangka (sungai kering) wajib meningkatkan kewaspadaan saat hujan deras di puncak.",
        "Posko Kota Ternate (6.5 km tenggara puncak). Siaga 24 Jam: Pos PGA Gamalama & BPBD Kota Ternate.",
        "2026-12-12 14:00 WIT",
        [
            {"id": "tubo", "nama": "Kel. Tubo", "kecamatan": "Ternate Utara", "lat": 0.8220, "lon": 127.3720, "arah": "Timur", "bts_data_ok": True},
            {"id": "ternate", "nama": "Posko Kota Ternate", "kecamatan": "Ternate Tengah", "lat": 0.7890, "lon": 127.3820, "arah": "Tenggara", "bts_data_ok": True, "is_posko": True},
        ],
    ),
}



# ==================== 42 GUNUNG API AKTIF TIPE A PVMBG TAMBAHAN (TOTAL 68 SE-INDONESIA) ====================
_ADDITIONAL_TYPE_A = [
    # Sumatera (8 tambahan -> 13)
    ("seulawah_agam", "G. Seulawah Agam", "Sumatera", "Aceh Besar, Aceh", 5.4480, 95.6580, 1810, 1, "WIB"),
    ("peuet_sague", "G. Peuet Sague", "Sumatera", "Pidie, Aceh", 4.9140, 96.3290, 2801, 1, "WIB"),
    ("burni_telong", "G. Burni Telong", "Sumatera", "Bener Meriah, Aceh", 4.7700, 96.8210, 2624, 1, "WIB"),
    ("sorik_marapi", "G. Sorik Marapi", "Sumatera", "Mandailing Natal, Sumatera Utara", 0.6860, 99.5390, 2145, 1, "WIB"),
    ("tandikat", "G. Tandikat", "Sumatera", "Padang Pariaman, Sumatera Barat", -0.4330, 100.3170, 2438, 1, "WIB"),
    ("talang", "G. Talang", "Sumatera", "Solok, Sumatera Barat", -0.9780, 100.6790, 2597, 1, "WIB"),
    ("kaba", "G. Kaba", "Sumatera", "Rejang Lebong, Bengkulu", -3.5200, 102.6200, 1952, 1, "WIB"),
    ("sibayak", "G. Sibayak", "Sumatera", "Karo, Sumatera Utara", 3.2380, 98.5040, 2094, 1, "WIB"),
    # Jawa (10 tambahan -> 19)
    ("salak", "G. Salak", "Jawa", "Bogor & Sukabumi, Jawa Barat", -6.7200, 106.7300, 2211, 1, "WIB"),
    ("gede", "G. Gede", "Jawa", "Cianjur, Bogor, Sukabumi (Jawa Barat)", -6.7800, 106.9800, 2958, 1, "WIB"),
    ("guntur", "G. Guntur", "Jawa", "Garut, Jawa Barat", -7.1430, 107.8400, 2249, 1, "WIB"),
    ("galunggung", "G. Galunggung", "Jawa", "Tasikmalaya, Jawa Barat", -7.2500, 108.0580, 2168, 1, "WIB"),
    ("ciremai", "G. Ciremai", "Jawa", "Kuningan & Majalengka, Jawa Barat", -6.8920, 108.4000, 3078, 1, "WIB"),
    ("dieng", "G. Dieng", "Jawa", "Banjarnegara & Wonosobo, Jawa Tengah", -7.2000, 109.9200, 2565, 1, "WIB"),
    ("sundoro", "G. Sundoro", "Jawa", "Temanggung & Wonosobo, Jawa Tengah", -7.3000, 109.9920, 3136, 1, "WIB"),
    ("sumbing", "G. Sumbing", "Jawa", "Magelang, Temanggung, Wonosobo (Jateng)", -7.3840, 110.0700, 3371, 1, "WIB"),
    ("arjuno_welirang", "G. Arjuno-Welirang", "Jawa", "Malang, Pasuruan, Mojokerto (Jatim)", -7.7250, 112.5800, 3339, 1, "WIB"),
    ("lamongan", "G. Lamongan", "Jawa", "Lumajang & Probolinggo, Jawa Timur", -7.9790, 113.3420, 1651, 1, "WIB"),
    # Bali & Nusa Tenggara (11 tambahan -> 16)
    ("batur", "G. Batur", "Bali & Nusa Tenggara", "Bangli, Bali", -8.2420, 115.3750, 1717, 1, "WITA"),
    ("tambora", "G. Tambora", "Bali & Nusa Tenggara", "Dompu & Bima, NTB", -8.2500, 118.0000, 2850, 1, "WITA"),
    ("anak_ranakah", "G. Anak Ranakah", "Bali & Nusa Tenggara", "Manggarai, NTT", -8.6200, 120.5200, 2350, 1, "WITA"),
    ("inierie", "G. Inierie", "Bali & Nusa Tenggara", "Ngada, NTT", -8.8750, 120.9500, 2245, 1, "WITA"),
    ("inelika", "G. Inelika", "Bali & Nusa Tenggara", "Ngada, NTT", -8.7300, 120.9800, 1559, 1, "WITA"),
    ("ebulobo", "G. Ebulobo", "Bali & Nusa Tenggara", "Nagekeo, NTT", -8.8200, 121.1800, 2124, 1, "WITA"),
    ("iya", "G. Iya", "Bali & Nusa Tenggara", "Ende, NTT", -8.8970, 121.6450, 637, 2, "WITA"),
    ("kelimutu", "G. Kelimutu", "Bali & Nusa Tenggara", "Ende, NTT", -8.7700, 121.8200, 1639, 1, "WITA"),
    ("rokah_palue", "G. Rokatenda", "Bali & Nusa Tenggara", "Sikka (Pulau Palue), NTT", -8.3200, 121.7080, 875, 2, "WITA"),
    ("egon", "G. Egon", "Bali & Nusa Tenggara", "Sikka, NTT", -8.6700, 122.4500, 1703, 1, "WITA"),
    ("sirung", "G. Sirung", "Bali & Nusa Tenggara", "Alor (Pulau Pantar), NTT", -8.5080, 124.1300, 862, 1, "WITA"),
    # Sulawesi (5 tambahan -> 9)
    ("mahawu", "G. Mahawu", "Sulawesi", "Kota Tomohon, Sulawesi Utara", 1.3580, 124.8580, 1324, 1, "WITA"),
    ("tangkoko", "G. Tangkoko", "Sulawesi", "Kota Bitung, Sulawesi Utara", 1.5170, 125.2000, 1149, 1, "WITA"),
    ("awu", "G. Awu", "Sulawesi", "Kepulauan Sangihe, Sulawesi Utara", 3.6700, 125.5000, 1320, 2, "WITA"),
    ("ambang", "G. Ambang", "Sulawesi", "Bolaang Mongondow Timur, Sulawesi Utara", 0.7500, 124.4200, 1795, 1, "WITA"),
    ("colo", "G. Colo", "Sulawesi", "Tojo Una-Una (Pulau Una-Una), Sulteng", -0.1700, 121.6080, 507, 1, "WITA"),
    # Maluku (8 tambahan -> 11)
    ("gamkonora", "G. Gamkonora", "Maluku", "Halmahera Barat, Maluku Utara", 1.3800, 127.5300, 1635, 2, "WIT"),
    ("kie_besi", "G. Kie Besi", "Maluku", "Halmahera Selatan (Pulau Makian), Malut", 0.3200, 127.4000, 1357, 1, "WIT"),
    ("banda_api", "G. Banda Api", "Maluku", "Maluku Tengah (Kep. Banda), Maluku", -4.5250, 129.8710, 640, 1, "WIT"),
    ("wurlali", "G. Wurlali", "Maluku", "Maluku Barat Daya (Pulau Damar), Maluku", -7.1250, 128.6750, 868, 1, "WIT"),
    ("teon", "G. Teon", "Maluku", "Maluku Tengah, Maluku", -6.9200, 129.1250, 655, 1, "WIT"),
    ("nila", "G. Nila", "Maluku", "Maluku Tengah, Maluku", -6.7300, 129.5000, 781, 1, "WIT"),
    ("serua", "G. Serua", "Maluku", "Maluku Tengah, Maluku", -6.3000, 130.0000, 641, 1, "WIT"),
    ("batutara", "G. Batutara", "Bali & Nusa Tenggara", "Lembata (Pulau Komba), NTT", -7.7920, 123.5790, 748, 1, "WITA"),
]

for _vid, _nm, _wil, _lok, _lat, _lon, _elv, _lvl, _tz in _ADDITIONAL_TYPE_A:
    _r_m = 2.0 if _lvl == 2 else 1.0
    _r_s = 3.0 if _lvl == 2 else 1.5
    _vona = "YELLOW" if _lvl == 2 else "GREEN"
    _abu = "200 m Putih-Kelabu Tipis" if _lvl == 2 else "Visual Cerah, Asap Tipis 50 m"
    _vd, _gug, _trm = (3, 4, 1.4) if _lvl == 2 else (1, 0, 0.4)
    INDONESIA_VOLCANOES[_vid] = _v(
        _vid, _nm, _wil, _lok, _lat, _lon, _elv, "Stratovulkan Tipe A", _lvl, _vona, _abu,
        _vd, _gug, _trm, _r_m, _r_s, "Area Kawah Puncak", "360", [(0, 360)],
        f"{_nm} merupakan gunung api aktif Tipe A pantauan PVMBG di {_lok}. Aktivitas utama berupa embusan gas kawah dan potensi lontaran material di sekitar puncak.",
        f"Masyarakat dan pendaki direkomendasikan mematuhi batas aman radius {_r_m:g}-{_r_s:g} km dari kawah serta mewaspadai lahar hujan di alur sungai berhulu puncak.",
        f"Pos Pengamatan Gunung Api (PGA) {_nm} & Pusdalops BPBD {_lok.split(',')[0]}.",
        f"2026-12-12 11:00 {_tz}",
        [
            {"id": f"{_vid}_lereng", "nama": f"Pemukiman Lereng {_nm.replace('G. ', '')}", "kecamatan": _lok.split(",")[0], "lat": round(_lat - 0.025, 4), "lon": round(_lon + 0.022, 4), "arah": "Tenggara", "bts_data_ok": True},
            {"id": f"{_vid}_posko", "nama": f"Pos Pantau {_nm.replace('G. ', '')}", "kecamatan": _lok.split(",")[0], "lat": round(_lat + 0.048, 4), "lon": round(_lon - 0.038, 4), "arah": "Barat Laut", "bts_data_ok": True, "is_posko": True},
        ],
    )
