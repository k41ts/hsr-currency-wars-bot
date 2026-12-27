# Hasil simulator Currency Wars

Diukur pada 27 Desember 2026 dengan `frozen_1350/`: `brain.py` sha1 `e2413ebeea`, `config.json` `78173faf1c`, `reader.py` `858feb130a`. Kalau file itu berubah lagi, angka di bawah tidak berlaku untuk versi barunya.

**Perubahan setelah pengukuran ini:** menurut session bot, kedua diff di bawah sudah dipasang dan `save_tiers` di `config.json` diganti dari [20] ke [0] atas keputusan pemilik bot. Semua bagian memakai versi lama di atas, kecuali "Comp untuk misi Stellar Jade".

## Kesimpulan

1. **Jangan ubah `config.json`.** Tidak ada setelan yang terbukti lebih bagus. Kandidat terbaik ada di dalam rentang ketidakpastian, dan menjadi jauh lebih buruk kalau musuh sedikit lebih kuat dari tebakan.
2. **Usulan: ubah aturan beli dan jual di `brain.py`** (diff di bawah). Di simulator, match yang mencapai 5 Lima Petinggi Cloud dan 4 Serangan Balasan naik dari 72,8% ke 81,6%, selisih +8,8 poin (95%: +3,9 sampai +13,7). Harganya: rata-rata bintang tim turun 0,18. Bintang tiga penyerang utama hampir tetap (turun 0,03).
3. **Tabungan 20 koin tidak menghasilkan bunga** di 12 ronde rekaman yang bisa dicek. Aturan itu milik pemilik bot, jadi tidak diusulkan untuk diubah di sini.
4. Semua ini hasil simulator. Usulan belum pernah dimainkan di game.

## Perbandingan 500 match

Seed 900000-900499, tidak dipakai untuk memilih apa pun. `config.json` sama untuk kedua kolom. Angka dalam kurung adalah rentang 95%.

| | Sekarang | Usulan (diff `brain.py`) |
|---|---|---|
| Kedua ikatan tercapai | 72,8% (68,7-76,5) | **81,6% (78,0-84,8)** |
| 5 Lima Petinggi Cloud | 72,8% (68,7-76,5) | 81,6% (78,0-84,8) |
| 4 Serangan Balasan | 99,6% (98,6-99,9) | 99,8% (98,9-100) |
| Karakter di luar comp | 0,00 | 0,00 |
| Match selesai tanpa HP habis | 100% | 100% |
| HP akhir | 76 | 75 |
| Rata-rata bintang tim | 1,84 | 1,66 |
| Bintang Dan Heng IL, Jingliu, Blade (0 kalau tidak ada) | 1,72 | 1,69 |
| Level akhir | 8,80 | 8,80 |
| Refresh per match | 46 | 53 |

Selisih per seed: kedua ikatan +8,8 poin (+3,9 sampai +13,7), bintang tim -0,18 (-0,20 sampai -0,16), bintang inti -0,03 (-0,06 sampai -0,01).

### Varian lain yang dicoba

1000 match, seed 800000-800999. Varian dipilih di sini, lalu diuji ulang di tabel atas.

| Varian | Kedua ikatan | Selisih | Bintang tim | Bintang inti |
|---|---|---|---|---|
| Sekarang | 77,8% | | 1,82 | 1,73 |
| Hanya jual salinan cadangan mulai 3-3 | 83,1% | +5,3 (+2,7 sampai +7,9) | 1,78 | 1,70 |
| Sama, tapi salinan penyerang utama tidak dijual | 77,9% | +0,1 (-2,0 sampai +2,2) | 1,81 | 1,73 |
| Tidak beli salinan sama sekali, dan jual cadangan | 87,4% | +9,6 (+6,6 sampai +12,6) | 1,55 | 1,50 |
| Sama, kecuali salinan yang menyelesaikan bintang penyerang utama | 86,3% | +8,5 (+5,4 sampai +11,6) | 1,58 | 1,54 |
| Sama, dan salinan penyerang utama tidak dijual | 86,0% | +8,2 (+5,0 sampai +11,4) | 1,59 | 1,55 |
| **Usulan: salinan penyerang utama boleh dibeli sampai bintang 2, dan tidak dijual** | 85,6% | +7,8 (+4,7 sampai +10,9) | 1,66 | 1,70 |

Kalau hanya ikatan yang penting, baris keempat paling tinggi. Usulan dipilih karena tiga penyerang utama juga harus naik bintang. Selisih antarvarian teratas (85,6% sampai 87,4%) kecil dan tidak diuji langsung satu lawan satu.

### Apakah usulan bergantung pada tebakan?

| Kondisi | Sekarang | Usulan | Selisih (95%) |
|---|---|---|---|
| Peluang kartu Lv7-10 digeser ke isi toko rekaman | 83,4% | 89,8% | +6,4 (+2,4 sampai +10,4) |
| Kehilangan HP saat kalah 40/50/60, bukan 20/30/40 | 69,0% | 76,6% | +7,6 (+2,7 sampai +12,5) |
| Refresh babak 3 dibatasi 3 (1000 match) | 75,7% | 83,1% | +7,4 (+4,1 sampai +10,7) |

## Pencarian setelan

240 kombinasi `search_from_level`, `max_refresh`, `level_goal`, `level_up_rush`, dan `goals` x 50 match, lalu 8 terbaik ditambah setelan sekarang x 500 match, lalu pemenangnya x 500 match lagi. Setiap tahap memakai seed baru.

Dengan `brain.py` sekarang, pemenangnya `search_from_level` 10, `max_refresh` 0/0/20, `level_goal` 7/8/9, `level_up_rush` 8, tujuan tetap 5 dan 4:

| | Sekarang | Kandidat | Selisih (95%) |
|---|---|---|---|
| Kedua ikatan | 76,2% | 80,8% | +4,6 (-0,2 sampai +9,4), **tidak terbukti** |
| Match selesai | 100% | 94,2% | |
| Kedua ikatan, musuh tidak pernah menang (NEED 0) | 80,4% | 92,2% | +11,8 (+7,5 sampai +16,1) |
| Kedua ikatan, musuh lebih kuat (NEED 1,0) | 73,2% | 64,2% | -9,0 (-14,5 sampai -3,5) |

Dengan `brain.py` usulan, pemenangnya hampir sama (`search_from_level` 9) dan hasilnya juga tidak terbukti: 87,2% lawan 88,8%, selisih +1,6 (-2,3 sampai +5,5), dan -15,8 poin pada NEED 1,0. Arah hasilnya bergantung pada tebakan yang tidak bisa dicek, jadi kandidat ini tidak diusulkan.

## Kesulitan yang lebih tinggi

NEED adalah kekuatan tim yang dibutuhkan untuk menang, dihitung terhadap tim terlemah yang menang di rekaman. **NEED murni tebakan**: tidak ada satu pun pertarungan yang kalah di rekaman. Tabel ini menunjukkan arah, bukan ramalan untuk tingkat kesulitan tertentu. 500 match, seed 900000-900499.

| NEED | Kedua ikatan, sekarang | Kedua ikatan, usulan | Match selesai, sekarang / usulan | HP akhir | Pertarungan kalah per match |
|---|---|---|---|---|---|
| 0,7 (dipakai) | 72,8% | 81,6% | 100 / 100 | 76 / 75 | 3,0 / 3,1 |
| 0,85 | 74,6% | 81,2% | 99,0 / 99,0 | 63 / 62 | 4,2 / 4,2 |
| 1,0 | 71,8% | 80,4% | 95,4 / 96,8 | 50 / 50 | 5,3 / 5,1 |
| 1,15 | 69,0% | 76,8% | 87,8 / 88,4 | 38 / 39 | 6,0 / 5,8 |
| 1,3 | 65,0% | 72,8% | 77,2 / 77,6 | 27 / 30 | 6,7 / 6,4 |
| 1,5 | 54,4% | 58,4% | 57,4 / 59,6 | 14 / 16 | 7,5 / 7,4 |

Pada NEED 1,5 selisihnya tidak terbukti (+4,0, -0,6 sampai +8,6).

**Yang gagal duluan adalah babak 1.** Pada NEED 0,7, ronde 1-2 kalah di 73% match, 1-4 di 62%, 1-5 di 55%. Pada NEED 1,0 ke atas, kekalahan pertama paling sering sudah di 1-1. Penyebabnya `only_comp_from` [1,1]: tempat kosong dibiarkan kosong, jadi tim babak 1 kecil. Usulan di atas tidak memperbaiki ini.

Dengan usulan terpasang, mengizinkan karakter luar di babak 1 (`only_comp_from` [2,1]) memberi:

| NEED | Kedua ikatan | Match selesai |
|---|---|---|
| 0,7 | +2,4 (-2,1 sampai +6,9), tidak terbukti | -2,4 (-3,7 sampai -1,1) |
| 1,0 | -0,4 (-5,0 sampai +4,2), tidak terbukti | +0,8 (-1,3 sampai +2,9), tidak terbukti |
| 1,3 | +7,2 (+2,3 sampai +12,1) | +15,6 (+11,5 sampai +19,7) |

Jadi [1,1] cukup untuk tingkat kesulitan sekarang, tetapi menjadi titik lemah pertama kalau musuh lebih kuat. [1,1] adalah permintaan pemilik bot, jadi ini hanya catatan.

## Tabungan dan bunga

Semua ronde rekaman yang ditinggal dengan 20 koin atau lebih, dan yang koin ronde berikutnya terbaca:

| Match | Ronde | Koin tersisa | Pendapatan tanpa bunga (dasar + beruntun + bonus) | Seharusnya | Terbaca | Kalau bunga 1 per 10 koin ada |
|---|---|---|---|---|---|---|
| Manual 16:31 | 1-5 | 22 | 10 + 2 + 5 | 39 | 39 | 41 |
| Bot 17:44 | 1-6 | 32 | 15 + 2, Ahli Strategi 4 | 53 | 53 | 56 |
| Bot 17:44 | 2-1 | 20 | 10 + 2 | 32 | 32 | 34 |
| Bot 17:44 | 2-3 | 20 | 10 + 3 | 33 | 33 | 35 |
| Bot 17:44 | 2-4 | 22 | 10 + 3 + 5, Coin of Whimsy 2 | 42 | 42 | 44 |
| Bot 17:44 | 2-5 | 25 | 15 + 3, Ahli Strategi dan Peppy 21 | 64 | 64 | 66 |
| Bot 17:44 | 3-1 | 23 | 10 + 3 | 36 | 36 | 38 |
| Bot 12:48 | 2-1 | 21 | 10 + 2 | 33 | 33 | 35 |
| Bot 12:48 | 2-4 | 22 | 10 + 3 + 5 | 40 | 40 | 42 |
| Bot 12:48 | 2-5 | 22 | 15 + 3, modul Clara -1 | 39 | 39 | 41 |
| Bot 12:48 | 3-1 | 30 | 10 + 3 | 43 | 43 | 46 |
| Bot 12:48 | 3-4 | 22 | 10 + 3 + 5 | 40 | 40 | 42 |

Panel hasil pertarungan juga hanya menampilkan hadiah dasar dan kemenangan beruntun. Empat baris punya koin tambahan dari strategi atau modul; delapan baris lain cocok tanpa tambahan apa pun. Contoh yang mudah dicek: `shots/131712_result.jpg` (30 menjadi 43).

Pengaruh tabungan sebelum 3-3 di simulator, 1000 match, seed 910000-910999. **Tabungan 0 dan 10 melanggar aturan sekarang, jadi ini pembanding, bukan usulan.**

| Tabungan | `brain.py` sekarang | `brain.py` usulan |
|---|---|---|
| 20 (aturan) | 77,8% | 85,0% |
| 10 | 83,2%, +5,4 (+2,1 sampai +8,7) | 86,8%, +1,8 (-1,0 sampai +4,6), tidak terbukti |
| 0 | 82,1%, +4,3 (+1,0 sampai +7,6) | 89,7%, +4,7 (+1,9 sampai +7,5) |

## Seberapa mirip simulator dengan rekaman

Tiga match: satu manual (`captures/`), dua oleh bot (`shots/` 17:44 dan 12:48).

- **Pendapatan koin:** 29 dari 34 ronde tepat. Lima lainnya meleset +1, +2, -3, -3 (match manual) dan +4 (bot 17:44, 3-4).
- **EXP pertarungan:** 26 dari 26 tepat.
- **Isi toko: kurang cocok.** Harga kartu di 88 toko rekaman dibandingkan dengan tabel peluang di layar game memberi p = 0,005. Penyumbang terbesar Lv7: 2 kartu harga 5 dari 30, padahal harapannya 0,3. Sebabnya tidak diketahui.
- **Koin dan level per ronde,** rata-rata selisih mutlak mulai babak 2:

| Match | Koin awal ronde | Koin tersisa | Level awal | Level saat bertarung |
|---|---|---|---|---|
| Bot 17:44 | 4,3 | 1,1 | 0,28 | 0,15 |
| Bot 12:48, sampai 3-1 | 2,3 | 1,3 | 0,02 | 0,09 |
| Bot 12:48, babak 3 | **10,8** | **9,3** | 0,38 | 0,42 |

Celah yang diketahui:

- **Babak 3 match 12:48 tidak cocok.** Bot asli menyisakan 30, 11, 22, dan 7 koin; simulator 22, 3, 2, dan 4. Bench bot saat itu 9/9 di 3-1 dan 3-4, dan bot tidak refresh dengan bench penuh. Log juga menunjukkan brain masih memakai ronde 3-3 saat layar sudah 3-4. Meniru kesalahan ronde itu di simulator tidak menutup selisihnya, jadi sebabnya belum jelas. Simulator kemungkinan terlalu banyak belanja di babak 3. `test_sim.py` sengaja tidak memeriksa koin untuk bagian ini.
- **Babak 1 tidak bisa divalidasi lewat keputusan bot.** Bot saat itu memakai aturan menabung yang lebih lama dan tidak tersimpan.
- Aturan baru (hanya comp, prioritas bintang) belum punya rekaman pembanding.
- Match 12:48 berakhir dengan 4 dari 5 Lima Petinggi Cloud karena bot menjual Jing Yuan. Versi `brain.py` yang diukur sudah melarang menjual salinan terakhir anggota comp.

## Terukur dan tebakan

**Terukur:** tabel peluang Lv1-10 (`captures/164026_0143.jpg`), EXP per level, harga EXP (4 koin untuk 4 EXP) dan refresh (2 koin), pendapatan, EXP pertarungan, 13 ronde bertoko dan 3 ronde suplai, harga jual bintang 1 sama dengan harga beli, penggabungan 3 salinan.

**Contoh yang sangat sedikit (2-3 match):** isi orb, pilihan suplai, hadiah strategi, kartu lingkungan, peluang EXP terbaca oleh bot.

**Tebakan:**

- NEED 0,7, keberuntungan pertarungan 0,15, kehilangan HP 20/30/40 per babak, tiap bintang menambah kekuatan 50%.
- Rumus kekuatan tim dari `synergy.py`. Rumus ini belum pernah dibandingkan dengan damage asli.
- Harga jual bintang 2 ke atas (hanya terlihat sekali), kartu toko tidak pernah habis, King Pom-Pom tidak dijual.
- 10% tarikan karakter gagal; bintang dan nama karakter selalu terbaca benar.

**Tidak dimodelkan:** equipment, Plot Armor, market, modul Clara, emblem, kotak senjata, refresh di ronde suplai, strategi yang menambah ukuran tim, dan tempat yang dipakai pendamping Dan Heng IL.

## Usulan 1: `brain.py`

- Selama ikatan belum lengkap (mulai `search_from_level`), jangan beli salinan karakter yang sudah dimiliki. Pengecualian: penyerang utama yang belum bintang 2.
- Mulai `spend_all_from` (3-3), kalau ikatan belum lengkap, jual salinan cadangan di bench untuk membayar refresh. Penyerang utama tidak dijual.

Tabungan 20 koin sampai 3-3 tidak berubah, dan tidak ada pembelian dengan HP. Diff ini sudah dicoba pada salinan proyek: bisa ditempel, dan tes lama yang dijalankan di sana lolos (`test_brain`, `test_saving`, `test_seed`, `test_last_round`, `test_sequence`, `test_items`, `test_advice`, `test_synergy`, `test_bag`, `test_numbers`, `test_faces`).

```diff
--- a/brain.py
+++ b/brain.py
@@ -435,8 +435,13 @@
         offers = sorted((c for c in view.cards if c and c["name"]),
                         key=lambda c: (c["name"] in self.team, c["name"] not in self.core(),
                                        self.copies[c["name"]] % 3 != 2, -self.value(c["name"]), -gain[c["name"]]))
+        # while the comp has gaps, coins go to the missing members and not to more copies,
+        # except for the second star of a main damage dealer
+        gaps = level >= self.config["search_from_level"] and self.missing()
         for card in offers:
             name, cost = card["name"], UNITS[card["name"]][0]
+            if gaps and name in self.team and not (name in self.core() and self.copies[name] < 3):
+                continue
             # outsiders only stand in while there are not enough characters for the team
             nobody_in_front = not any("on" in rows(n) for n in self.team)
             if nobody_in_front and "on" in rows(name) and cost <= coins and free > 0:  # no battle without a front
@@ -560,6 +565,10 @@
         bench = [(self.value(n), s, n) for s, n in names.items()
                  if s[0] == "bench" and n in UNITS and ("sell", s, n) not in self.failed]
         choice = [b for b in bench if b[2] not in keep and not self.wanted(b[2])]
+        if not choice and self.node >= tuple(self.config["spend_all_from"]) and self.missing():
+            # the last rounds: spare copies pay for more searching
+            fielded = {n for s, n in names.items() if s[0] != "bench"}
+            choice = [b for b in bench if b[2] in fielded and b[2] not in self.core()]
         if not choice and sum(1 for s in view.empty if s[0] == "bench") < 2:
             # only spare copies may go: the last copy of a comp member is never sold
             choice = [b for b in bench if sum(n == b[2] for n in names.values()) > 1]
```

## Usulan 2: `reader.py`

Perbaikan salah baca, bukan kenaikan yang terbukti. `parse_exp` menuntut dua angka setelah garis miring, jadi EXP di Lv3 dan Lv4 (`2/4`, `0/6`) tidak pernah terbaca. Di Lv7, `48` kadang terbaca `68` dan tetap diterima. Dengan EXP yang selalu terbaca benar, simulator memberi +1,7 poin (-1,5 sampai +4,9), jadi manfaatnya **tidak terbukti**. Fungsi baru diperiksa untuk semua pasangan EXP dan total Lv3-9, dengan garis miring maupun yang terbaca sebagai angka 1.

```diff
--- a/reader.py
+++ b/reader.py
@@ -214,11 +214,12 @@
 
 def parse_exp(text):
     """EXP still missing for the next level from "22/36"; the slash is often read as 1."""
-    found = re.fullmatch(r"(\d{1,2})[/1](\d{2})", text.replace(" ", ""))
-    if not found:
-        return None
-    now, total = int(found[1]), int(found[2])
-    return total - now if now < total and total % 4 == 0 else None
+    text = text.replace(" ", "")
+    for digits in (1, 2):  # "2116" is 2/16, "1016" is 10/16
+        found = re.fullmatch(r"(\d{%d})[/1](\d{1,2})" % digits, text)
+        if found and int(found[1]) < int(found[2]) in (4, 6, 16, 36, 48, 60, 72):  # the totals of levels 3 to 9
+            return int(found[2]) - int(found[1])
+    return None
 
 
 def exp_missing(image):
```

## Comp untuk misi Stellar Jade

Diukur dengan `brain.py` sha1 `6c4fa8c334` dan `config.json` `b066af05b7`: `only_comp_from` [1,1] dan **`save_tiers` [0]**. Session bot menyampaikan bahwa pemilik bot sudah mematikan tabungan 20 koin. Hasil dengan 20 koin ada di tabel pertama sebagai pembanding.

Daftar misi berasal dari catatan session bot. Sebagian mungkin sudah diambil, jadi pilih baris yang masih perlu saja.

### Rangkaian match paling sedikit

Delapan match mencakup semua 15 misi. Satu match dihitung berhasil kalau semua ikatannya aktif di akhir dan tim tidak kehabisan HP. 400 match per angka, seed 1200000-1200399, tidak dipakai saat memilih.

| Match | Misi yang tercakup | `level_goal` | Berhasil, tabungan 0 | Berhasil, tabungan 20 | Berhasil di NEED 1,0, tabungan 0 |
|---|---|---|---|---|---|
| Lima Petinggi Cloud 5 + Armada Xianzhou 4 | 2 | 7/9/10 | 86% (82-89) | 74% (70-78) | 82% (78-86) |
| Permainan Bulan Imajinasi 7 + Perlindungan 3 | 3 | 7/8/9 | 88% (84-90) | 77% (72-81) | 72% (68-76) |
| Raksasa Kecil 5 + Band 4 | 2 | 7/8/9 | 90% (87-93) | 87% (83-90) | 66% (61-71) |
| Taman Monster 7 | 2 | 7/8/9 | 86% (82-89) | 87% (83-90) | 63% (58-67) |
| Pengembara Antarbintang 6 + Pemulihan 4 | 3 | 7/8/9 | 90% (87-93) | 91% (88-94) | 55% (50-59) |
| Armada Xianzhou 4 + Pemulihan 6 | 3 | 7/8/10 | 89% (86-92) | 90% (87-93) | 50% (45-55) |
| Armada Xianzhou 6 + Perlindungan 3 | 3 | 7/9/10 | 92% (89-94) | 84% (80-87) | 46% (41-51) |
| Merintis Jalur Perak 6 + Perlindungan 3 | 2 | 7/8/9 | 71% (66-75) | 62% (57-67) | 29% (25-34) |

- Kolom "misi yang tercakup" menganggap tingkat 7 juga menyelesaikan misi tingkat 5, dan tingkat 6 menyelesaikan tingkat 4. **Ini belum dicek di game.** Beberapa misi tercakup lebih dari sekali.
- Karena ada match yang gagal, perkiraan jumlah match untuk menyelesaikan semuanya sekitar 9 sampai 10, bukan 8.
- Tanpa Merintis Jalur Perak 6, cukup 7 match.
- Secara teori 6 match bisa, tetapi butuh Lima Petinggi Cloud 5 + Merintis Jalur Perak 6 (6%) dan Pengembara Antarbintang 6 + Pemulihan 6 (sekitar 13%), jadi totalnya malah lebih banyak.
- Kalau hanya mau sedikit match: dua match pertama yang paling banyak hasilnya adalah Permainan Bulan Imajinasi 7 + Perlindungan 3 dan Armada Xianzhou 4 + Pemulihan 6, bersama-sama 6 misi.

### Hasil per ikatan

Peluang ikatan itu aktif di akhir match yang tidak kalah. "Comp yang disarankan" adalah pilihan yang juga kuat di NEED 1,0. 400 match, seed 1100000-1100399, tabungan 0.

| Misi | Dimainkan sendirian | Comp yang disarankan | Peluang, NEED 0,7 | Peluang, NEED 1,0 |
|---|---|---|---|---|
| Lima Petinggi Cloud 5 | 88% | Lima Petinggi Cloud 5 + Armada Xianzhou 4 | 82% (78-86) | 82% (78-85) |
| Permainan Bulan Imajinasi 5 | 96% | Permainan Bulan Imajinasi 5 + Pengembara Antarbintang 4 | 99% (97-100) | 97% (95-98) |
| Permainan Bulan Imajinasi 7 | 86% | Permainan Bulan Imajinasi 7 + Perlindungan 3 | 84% (80-87) | 72% (67-76) |
| Taman Monster 5 | 97% | Taman Monster 5 + Pengembara Antarbintang 4 | 99% (98-100) | 99% (97-100) |
| Taman Monster 7 | 88% | Taman Monster 7 | 88% (84-90) | 64% (59-69) |
| Armada Xianzhou 4 | 78% | Armada Xianzhou 4 + Pengembara Antarbintang 4 | 99% (97-99) | 95% (93-97) |
| Armada Xianzhou 6 | 78% | Armada Xianzhou 6 + Pemulihan 4 | 89% (86-92) | 54% (49-58) |
| Merintis Jalur Perak 6 | 57% | Merintis Jalur Perak 6 + Perlindungan 3 | 70% (65-74) | 25% (21-30) |
| Pengembara Antarbintang 4 | 85% | Armada Xianzhou 4 + Pengembara Antarbintang 4 | 100% (99-100) | 96% (94-98) |
| Pengembara Antarbintang 6 | 84% | Pengembara Antarbintang 6 + Pemulihan 4 | 86% (83-90) | 54% (49-59) |
| Raksasa Kecil 5 | hampir 0%* | Pengembara Antarbintang 4 + Raksasa Kecil 5 | 94% (91-96) | 78% (74-82) |
| Band Perempuan 4 | 10% | Armada Xianzhou 4 + Band Perempuan 4 | 99% (97-99) | 94% (91-96) |
| Pemulihan 4 | hampir 0%* | Lima Petinggi Cloud 5 + Pemulihan 4 | 94% (91-96) | 82% (77-85) |
| Pemulihan 6 | hampir 0%* | Pengembara Antarbintang 4 + Pemulihan 6 | 86% (82-89) | 52% (47-57) |
| Perlindungan 3 | hampir 0%* | Permainan Bulan Imajinasi 7 + Perlindungan 3 | 97% (95-98) | 81% (77-85) |

\* Hanya dari penyaringan 60 match dengan tabungan 20. Tim yang isinya hampir semua pendukung kalah sebelum match selesai.

Yang **bertahan di NEED 1,0** (di atas 80%): Lima Petinggi Cloud 5, Permainan Bulan Imajinasi 5, Taman Monster 5, Armada Xianzhou 4, Pengembara Antarbintang 4, Band 4, Pemulihan 4, dan Perlindungan 3 (tipis, 81%). Yang **tidak bertahan** (di bawah 60%): Armada Xianzhou 6, Pengembara Antarbintang 6, Pemulihan 6, dan terutama Merintis Jalur Perak 6. Sisanya di antaranya.

### Semua calon yang diuji ulang

Kekuatan tim dan kalah-menang bergantung pada NEED, yang tetap tebakan. "Tim" adalah jumlah anggota paling sedikit, sama dengan level tim yang dibutuhkan. Penyerang utama: anggota tim akhir dengan peringkat tertinggi menurut `brain.py`.

| Comp | Tim | `level_goal` | Semua ikatan | Tiap ikatan | Match selesai | HP | Penyerang utama | Semua ikatan, NEED 1,0 | Match selesai, NEED 1,0 |
|---|---|---|---|---|---|---|---|---|---|
| Armada Xianzhou 4 + Pengembara Antarbintang 4 | 8 | 7/8/9 | 99% (97-99) | 99% / 100% | 100% | 83 | Yunli, Clara, Xueyi | 95% (93-97) | 96% |
| Armada Xianzhou 4 + Band Perempuan 4 | 8 | 7/8/9 | 98% (97-99) | 99% / 99% | 100% | 79 | Serval, Sparxie, Xueyi | 94% (91-96) | 95% |
| Permainan Bulan Imajinasi 5 + Pengembara Antarbintang 4 | 9 | 7/8/9 | 98% (96-99) | 99% / 98% | 99% | 85 | Silver Wolf, Mortenax Blade, Clara | 97% (95-98) | 98% |
| Permainan Bulan Imajinasi 5 + Armada Xianzhou 4 | 9 | 7/8/10 | 98% (96-99) | 99% / 98% | 99% | 72 | Yunli, Feixiao, Xueyi | 93% (90-95) | 95% |
| Taman Monster 5 | 5 | 7/8/9 | 97% (95-98) | 97% | 97% | 65 | Hysilens, Anaxa, Aglaea | 64% (59-68) | 64% |
| Permainan Bulan Imajinasi 5 + Band Perempuan 4 | 8 | 7/8/9 | 97% (95-98) | 99% / 97% | 99% | 76 | Silver Wolf, Mortenax Blade, Serval | 88% (84-91) | 89% |
| Permainan Bulan Imajinasi 5 + Perlindungan 3 | 7 | 7/8/9 | 96% (94-98) | 98% / 96% | 98% | 70 | Silver Wolf, Evanescia, Mortenax Blade | 81% (77-85) | 82% |
| Permainan Bulan Imajinasi 5 | 5 | 7/8/9 | 96% (94-98) | 96% | 96% | 63 | Silver Wolf, Evanescia, Mortenax Blade | 70% (66-75) | 70% |
| Taman Monster 5 + Pengembara Antarbintang 4 | 9 | 7/8/9 | 96% (94-98) | 99% / 97% | 100% | 88 | Aglaea, Clara, The Herta | 97% (95-98) | 100% |
| Armada Xianzhou 4 + Raksasa Kecil 5 | 9 | 7/9/10 | 96% (93-97) | 98% / 96% | 98% | 60 | Feixiao, Yunli, Xueyi | 75% (71-79) | 76% |
| Taman Monster 5 + Band Perempuan 4 | 9 | 7/9/10 | 96% (93-97) | 99% / 96% | 100% | 87 | Serval, Anaxa, Aglaea | 93% (90-95) | 97% |
| Taman Monster 5 + Armada Xianzhou 4 | 9 | 7/8/9 | 94% (92-96) | 100% / 95% | 100% | 87 | Yunli, Aglaea, Xueyi | 94% (92-96) | 100% |
| Pengembara Antarbintang 4 + Raksasa Kecil 5 | 9 | 7/8/9 | 93% (90-95) | 94% / 94% | 95% | 68 | The Herta, Boothill, Clara | 78% (73-81) | 80% |
| Permainan Bulan Imajinasi 5 + Pemulihan 4 | 9 | 7/8/9 | 93% (90-95) | 96% / 93% | 97% | 67 | Silver Wolf, Evanescia, Mortenax Blade | 82% (77-85) | 84% |
| Raksasa Kecil 5 + Band Perempuan 4 | 9 | 7/8/9 | 90% (87-93) | 91% / 92% | 92% | 55 | Rappa, Serval, Sparxie | 67% (62-71) | 67% |
| Armada Xianzhou 4 + Pemulihan 6 | 9 | 7/8/10 | 90% (87-93) | 92% / 90% | 92% | 45 | Feixiao, Bailu, Xueyi | 48% (43-53) | 48% |
| Armada Xianzhou 6 + Perlindungan 3 | 9 | 7/9/10 | 89% (85-91) | 89% / 90% | 90% | 41 | Feixiao, Yunli, Xueyi | 44% (39-49) | 44% |
| Pengembara Antarbintang 6 + Perlindungan 3 | 8 | 7/8/9 | 88% (85-91) | 89% / 88% | 89% | 50 | The Herta, Boothill, Clara | 49% (44-54) | 49% |
| Armada Xianzhou 6 + Pemulihan 4 | 9 | 7/8/10 | 88% (84-91) | 89% / 90% | 91% | 44 | Feixiao, Guinaifen, Xueyi | 52% (48-57) | 54% |
| Lima Petinggi Cloud 5 | 5 | 7/9/10 | 88% (84-91) | 88% | 95% | 56 | Jingliu, Blade, Dan Heng IL | 70% (65-74) | 70% |
| Taman Monster 7 | 7 | 7/8/9 | 88% (84-90) | 88% | 97% | 64 | Hysilens, Anaxa, Aglaea | 64% (59-69) | 66% |
| Pengembara Antarbintang 6 + Pemulihan 4 | 8 | 7/8/9 | 86% (83-90) | 86% / 86% | 86% | 48 | The Herta, Boothill, Clara | 54% (49-59) | 54% |
| Pengembara Antarbintang 4 + Pemulihan 6 | 8 | 7/8/9 | 86% (82-89) | 86% / 86% | 86% | 50 | The Herta, Boothill, Clara | 52% (47-57) | 53% |
| Permainan Bulan Imajinasi 7 | 7 | 7/8/9 | 86% (82-89) | 86% | 96% | 60 | Silver Wolf, Evanescia, Mortenax Blade | 63% (58-67) | 68% |
| Pengembara Antarbintang 4 | 4 | 7/8/9 | 85% (81-88) | 85% | 85% | 39 | The Herta, Boothill, Clara | 34% (30-39) | 34% |
| Pengembara Antarbintang 4 + Pemulihan 4 + Perlindungan 3 | 8 | 7/9/10 | 84% (81-88) | 85% / 85% / 85% | 85% | 41 | The Herta, Aventurine, Clara | 44% (39-49) | 44% |
| Pengembara Antarbintang 6 | 6 | 7/8/9 | 84% (80-87) | 84% | 84% | 39 | The Herta, Boothill, Clara | 36% (32-41) | 36% |
| Permainan Bulan Imajinasi 7 + Perlindungan 3 | 9 | 7/8/9 | 84% (80-87) | 84% / 97% | 98% | 69 | Silver Wolf, Evanescia, Mortenax Blade | 72% (67-76) | 82% |
| Lima Petinggi Cloud 5 + Armada Xianzhou 4 | 9 | 7/9/10 | 82% (78-86) | 82% / 100% | 100% | 79 | Jingliu, Blade, Dan Heng IL | 82% (78-85) | 98% |
| Lima Petinggi Cloud 5 + Pemulihan 4 | 8 | 7/8/9 | 81% (77-85) | 81% / 94% | 94% | 61 | Jingliu, Blade, Dan Heng IL | 73% (68-77) | 82% |
| Lima Petinggi Cloud 5 + Perlindungan 3 | 8 | 7/8/9 | 81% (77-85) | 82% / 93% | 95% | 55 | Jingliu, Blade, Dan Heng IL | 70% (65-74) | 74% |
| Armada Xianzhou 4 | 4 | 7/8/9 | 78% (74-82) | 78% | 78% | 25 | Feixiao, Yunli, Xueyi | 16% (12-19) | 16% |
| Armada Xianzhou 6 | 6 | 7/8/9 | 78% (73-81) | 78% | 78% | 25 | Feixiao, Yunli, Xueyi | 14% (11-18) | 14% |
| Merintis Jalur Perak 6 + Perlindungan 3 | 9 | 7/8/9 | 69% (64-73) | 70% / 78% | 80% | 32 | Welt, Himeko Nova, Dan Heng IL | 24% (21-29) | 27% |
| Merintis Jalur Perak 6 | 6 | 7/8/9 | 57% (52-62) | 57% | 60% | 17 | Welt, Himeko Nova, Dan Heng IL | 14% (11-17) | 14% |
| Band Perempuan 4 | 4 | 7/8/9 | 10% (7-13) | 10% | 10% | -9 | Rappa, Sparxie, Serval | 0% (0-1) | 0% |
| Lima Petinggi Cloud 5 + Merintis Jalur Perak 6 | 10 | 7/8/10 | 6% (4-9) | 86% / 6% | 100% | 78 | Jingliu, Blade, Dan Heng IL | 6% (4-8) | 97% |

Cara memilih: 93 kombinasi (15 tunggal, 63 pasang, 15 tiga ikatan) muat di tim 10 orang. Semuanya disaring dengan 60 match di seed 1000000-1000059 memakai tabungan 20, dengan sampai tiga pilihan `level_goal`. 37 calon lalu diuji ulang di tabel ini. Kombinasi yang hanya bagus dengan tabungan 0 bisa terlewat di penyaringan.

### Data damage yang tidak ada

- Damage di match asli hanya pernah diukur untuk **Dan Heng IL, Jingliu, Blade, dan Clara** (Clara tidak memberi damage di bos terakhir). `brain.py` juga menaruh Yunli di daftar terukur.
- Hanya comp dengan Lima Petinggi Cloud 5 yang tiga penyerang utamanya terukur.
- Untuk semua comp lain, kekuatan tim di `synergy.py` adalah perkiraan. Itu termasuk Silver Wolf, Mortenax Blade, dan Evanescia (Permainan Bulan Imajinasi), Hysilens, Anaxa, dan Aglaea (Taman Monster), The Herta dan Boothill (Pengembara Antarbintang), Feixiao dan Xueyi (Armada Xianzhou), Serval, Rappa, dan Sparxie (Band), serta Welt dan Himeko Nova (Merintis Jalur Perak).
- Akibatnya, peluang mengumpulkan ikatan lebih bisa dipercaya daripada angka match selesai dan HP.
- King Pom-Pom dianggap tidak dijual di toko (tebakan). Kalau ternyata dijual, Merintis Jalur Perak 6 lebih mudah dari angka di atas.
- Emblem dan strategi yang menambah anggota ikatan tidak dimodelkan.

### Mengulang

```
python tune.py --missions screen --out s.json
python tune.py --missions confirm --input s.json --out c.json
```

Tambahkan `--savings 20` untuk mengukur dengan tabungan 20 koin.

## Babak 1: tempat kosong dan karakter yang dijual

Diukur dengan `brain.py` sha1 `a738d7d134` dan `config.json` `b23cfe739b` (Lima Petinggi Cloud 5 + Armada Xianzhou 4, `only_comp_from` dan `fill_first_until` [2,1], `save_tiers` [0]).

**Penyebab.** `best_team` mulai dari skor -1,0. Tim yang berisi orang luar tanpa ikatan aktif mendapat potongan 4 per orang, jadi skornya bisa di bawah -1. Hasilnya tim kosong, lalu `spare` menganggap semua orang di bench tidak terpakai dan menjualnya. Hal yang sama terjadi kalau tidak ada tim berukuran penuh yang muat, misalnya karena lebih dari 4 karakter hanya bisa on-field.

Contoh dari simulator, sebelum diperbaiki:

- Seed 1, ronde 1-1: Welt dan dua Topaz dijual saat baru 1 dari 3 tempat terisi. Welt lain dibeli lalu langsung dijual.
- Seed 3 dan 6, ronde 1-6: 6 dari 7 tempat terisi, padahal ada karakter di bench yang bisa mengisi.
- Satu tarikan yang gagal membuat tempat itu tidak dicoba lagi sampai ronde berikutnya.

**Efek**, 1000 match, seed 1500000-1500999, tidak dipakai saat memilih:

| Per match, babak 1, NEED 0,7 | Sebelum | Sesudah |
|---|---|---|
| Tempat kosong saat bertarung (jumlah semua ronde) | 0,32 | 0,03 |
| Kosong padahal bench bisa mengisi | 0,20 | 0,01 |
| Karakter dijual saat ada tempat kosong | 0,57 | 0,04 |
| Orang luar dibeli lalu dijual di ronde yang sama | 0,12 | 0,01 |

| | Sebelum | Sesudah | Selisih (95%) |
|---|---|---|---|
| Kedua ikatan, NEED 0,7 | 84,0% | 84,2% | +0,2 (-1,7 sampai +2,1) |
| Match selesai, NEED 0,7 | 99,6% | 99,9% | +0,3 (0,0 sampai +0,6) |
| HP saat masuk 2-1, NEED 0,7 | 98,7 | 99,0 | +0,3 (-0,1 sampai +0,6) |
| Kedua ikatan, NEED 1,0 | 83,0% | 84,0% | +1,0 (-1,0 sampai +3,0) |
| HP saat masuk 2-1, NEED 1,0 | 96,8 | 97,0 | +0,3 (-0,2 sampai +0,7) |

Perbaikan ini menghilangkan keputusan yang salah, tetapi **kenaikan peluang ikatan, kemenangan, dan HP tidak terbukti**.

Tidak ditemukan di simulator: membeli orang luar saat anggota comp di toko yang sama terbayar, membeli EXP saat karakter yang dimiliki kurang dari level, dan orang luar yang masih di lapangan pada pertarungan 2-1.

Aturan tambahan "jangan jual orang luar sebelum 2-1 kecuali bench hampir penuh" juga dicoba. Penjualan turun dari sekitar 3 ke 0,3 per match, tetapi peluang ikatan -1,7 poin (-4,4 sampai +1,0), jadi tidak diusulkan.

```diff
--- a/brain.py
+++ b/brain.py
@@ -69,24 +69,27 @@
     fixed = [n for n in sorted(fielded) if locked(n)]
     pool = sorted((n for n in owned if n not in fixed), key=lambda n: (-single(n), n))[:12]
     members = [n for n in pool if UNITS[n][1] & set(goals)]
-    if members and (strict or len(members) >= size - len(fixed)):
+    if members and strict:
         pool = members
     take = max(0, min(size - len(fixed), len(pool)))
-    fillers = max(0, take - len(members))
-    best = (-1.0, ())
-    for some in itertools.combinations(pool, take):
-        if sum(n not in members for n in some) > fillers:
-            continue
-        team = fixed + list(some)
-        if sum(rows(n) == ("on",) for n in team) > 4 or sum(rows(n) == ("off",) for n in team) > off_slots:
-            continue
-        count = collections.Counter(b for n in team for b in UNITS[n][1])
-        score = synergy.power(team) + 0.3 * len(fielded & set(team))
-        for bond, goal in goals.items():  # members beyond the goal bring nothing more
-            score += 3 * min(count[bond], goal) + 3 * synergy.reached(bond, min(count[bond], goal))
-        score -= 4 * len(synergy.idle(team))
-        best = max(best, (score, tuple(team)))
-    return best[1]
+    best = (-1, -1e9, ())
+    for take in range(take, 0, -1):  # a smaller team when the rows have no place for a full one
+        for some in itertools.combinations(pool, take):
+            inside = sum(n in members for n in some)
+            if inside < best[0]:
+                continue
+            team = fixed + list(some)
+            if sum(rows(n) == ("on",) for n in team) > 4 or sum(rows(n) == ("off",) for n in team) > off_slots:
+                continue
+            count = collections.Counter(b for n in team for b in UNITS[n][1])
+            score = synergy.power(team) + 0.3 * len(fielded & set(team))
+            for bond, goal in goals.items():  # members beyond the goal bring nothing more
+                score += 3 * min(count[bond], goal) + 3 * synergy.reached(bond, min(count[bond], goal))
+            score -= 4 * len(synergy.idle(team))
+            best = max(best, (inside, score, tuple(team)))
+        if best[2]:
+            return best[2]
+    return tuple(fixed)
 
 
 class Brain:
@@ -118,6 +121,7 @@
         self.halo_index = None
         self.halo_asks = 0
         self.failed = set()       # moves that changed nothing
+        self.refilled = False     # the free places were tried a second time
         self.last_move = None
         self.asked = {}           # slot -> times inspected
         self.pending = None       # slot whose detail card was requested
@@ -720,4 +724,8 @@
             self.refreshes = 0
             return [click(*SHOP, 1.2)]
         self.front_tries = 0
+        if not self.strict() and view.room and self.failed and not self.refilled:
+            self.refilled = True  # a drag can fail once without being impossible: try the free places again
+            self.failed.clear()
+            return self.arrange(view) or [click(*FIGHT, 1.5)]
         return [click(*FIGHT, 1.5)]
```

## Kartu strategi dan refresh babak 1

Diukur dengan `brain.py` sha1 `4122a79941` dan `config.json` `7b52f48d91` (Permainan Bulan Imajinasi 7 + Perlindungan 3).

**Kartu strategi.** Semua gambar strategi dan environment di `shots/` dinilai ulang dengan `card_scores`. Dua kesalahan:

- `151151_strategy.jpg` dan `151153_strategy.jpg` (ronde 2-1): "Perkumpulan Bulan Imajinasi" memberi setengah anggota Permainan Bulan Imajinasi, lalu setengah sisanya. Nilainya hanya 6,0 karena nama ikatan baru dihitung kalau kartu memuat kata "ikatan", "emblem", atau "undangan". Bot mengambil "Kekuatan Panutan Emas" (9).
- `143158_strategy.jpg` (ronde 3-1): "Keputusan yang Efisien" mendapat 10, bukan 3, karena kata "hanya" dibaca sebagai karakter Hanya. Untuk comp tanpa Hanya, kata yang sama membuat kartu bernilai 0.

Sesudah diperbaiki, nilai kartu comp menjadi 10 dan dipilih. Dari semua gambar itu, hanya nilai kartu "Perkumpulan Bulan Imajinasi" dan dua kartu yang memuat kata "hanya" yang berubah. Simulator tidak memodelkan kartu ini, jadi efeknya pada kemenangan tidak diukur.

```diff
--- a/brain.py
+++ b/brain.py
@@ -164,7 +164,10 @@
         bonds = set()
         if any(word in text for word in ("ikatan", "emblem", "undangan")):  # "energy" alone is not the bond
             bonds = {b for _, all_bonds in UNITS.values() for b in all_bonds if reader.clean(b) in text}
-        names = {n for n in UNITS if len(n) > 4 and re.search(rf"\b{re.escape(reader.clean(n))}\b", text)}
+        # the full name of a goal bond is enough when it is longer than one word
+        bonds |= {b for b in self.config["goals"] if " " in reader.clean(b) and reader.clean(b) in text}
+        # "hanya" is also the Indonesian word for "only": the character is meant after a number ("1 hanya")
+        names = {n for n in UNITS if len(n) > 4 and re.search(rf"{r'[0-9] ' if n == 'Hanya' else ''}\b{re.escape(reader.clean(n))}\b", text)}
         if not bonds and not names:
             return None
         return 10 if bonds & set(self.config["goals"]) or any(self.wanted(n) for n in names) else 0
```

**Setelan (tidak berlaku lagi, diukur dengan aturan lama yang membiarkan tempat kosong).** Usulan: `max_refresh` 5/10/20 (sekarang 0/10/20) dan `search_from_level` 9 (sekarang 8). Dipilih dengan seed 1700000-1700149 dan 1800000-1800699, diuji dengan seed baru 1900000-1901199 dan 1950000-1950499:

| Comp, kekuatan musuh (NEED) | Kedua ikatan, sekarang | Usulan | Selisih (95%) |
|---|---|---|---|
| Permainan Bulan 7 + Perlindungan 3, 0,7 | 85,5% | 89,5% | +4,0 (+1,5 sampai +6,5) |
| sama, 1,0 | 85,4% | 86,1% | +0,7 (-2,0 sampai +3,4) |
| sama, 1,3 | 74,5% | 78,3% | +3,8 (+0,8 sampai +6,9) |
| Lima Petinggi 5 + Xianzhou 4, 0,7 | 85,2% | 85,8% | +0,6 (-3,6 sampai +4,8) |
| sama, 1,3 | 79,6% | 85,4% | +5,8 (+1,4 sampai +10,2) |

Rata-rata bintang tim naik sekitar 0,1 di semua baris (di luar rentang ketidakpastian). Match selesai pada NEED 1,3 untuk comp pertama: 82,3% menjadi 85,8% (+3,5, +1,1 sampai +5,9); pada NEED 1,0: 99,0% menjadi 98,3% (-0,7, -1,6 sampai +0,2). NEED adalah tebakan, jadi angka ini tidak menunjukkan peluang menang pada tingkat kesulitan tertentu.

**Pengenalan wajah.** Pada 145 klik yang membuka kartu detail, nama dari gambar wajah selalu sama dengan nama di kartu. Nama yang sesaat salah hanya ditemukan di `142314_board.jpg` dan `142451_board.jpg`.

## Belanja saat anggota comp masih kurang

Diukur dengan aturan baru "tempat tidak boleh kosong" (`only_comp_from` dan `fill_first_until` [9,9]), `config.json` `5446ec5ad3`, `brain.py` `11338e743e` dan `e5bdee7d01`. Permainan Bulan Imajinasi 7 + Perlindungan 3, kecuali disebut lain.

**Penyebab comp tidak jadi.** Dari 400 match pada NEED 1,3, 57 bertahan sampai akhir tanpa kedua ikatan. Pada 79% dari 57 itu Ashveil (biaya 5) tidak ada di tim. Bot me-refresh dengan 4 koin, jadi sisanya 2 dan karakter biaya 5 tidak terbeli walaupun muncul. Bot juga mencari di level 8, tempat peluang karakter biaya 5 hanya 3% per kartu (level 9: 10%).

**Perubahan `brain.py`:**

1. Refresh hanya kalau sisa koinnya cukup untuk anggota termurah yang masih kurang.
2. Kalau yang kurang hanya karakter biaya 5, naik ke level 9 dulu, baru mencari.
3. Salinan karakter utama hanya dibeli kalau koin untuk anggota yang kurang tetap ada.

**Hasil** pada seed yang tidak dipakai saat memilih:

| Seed, NEED | Kedua ikatan, sebelum | Sesudah | Selisih (95%) |
|---|---|---|---|
| 2600000-2601999, 1,0 | 84,5% | 88,5% | +4,1 (+2,2 sampai +5,9) |
| 2600000-2601999, 1,3 | 83,7% | 88,2% | +4,5 (+2,7 sampai +6,4) |
| 2300000-2301199, 0,7 | 85,7% | 90,3% | +4,7 (+2,4 sampai +6,9) |
| 2300000-2301199, 1,0 | 84,8% | 89,6% | +4,8 (+2,5 sampai +7,2) |
| 2300000-2301199, 1,3 | 82,1% | 88,8% | +6,7 (+4,2 sampai +9,1) |
| 2500000-2500499, 1,0 | 86,6% | 87,2% | +0,6 (-2,9 sampai +4,1) |
| 2500000-2500499, 1,3 | 82,8% | 85,6% | +2,8 (-0,9 sampai +6,5) |
| Lima Petinggi 5 + Xianzhou 4, 2400000-2400599, 1,0 | 87,7% | 92,2% | +4,5 (+1,4 sampai +7,6) |
| sama, 1,3 | 84,8% | 91,8% | +7,0 (+3,7 sampai +10,3) |

HP akhir naik di semua baris (+1,3 sampai +4,9). Kemenangan tidak berubah secara terukur, bintang rata-rata tidak turun, dan tempat kosong tetap sekitar 0,1 per match.

**Setelan `config.json`: tidak ada usulan.** Usulan `max_refresh` 5/10/20 dengan `search_from_level` 9 di bagian "Kartu strategi dan refresh babak 1" diukur dengan aturan lama dan tidak berlaku lagi. Pada 200 match saringan, `core` 1, `max_refresh` 5/10/20, dan `spend_all_from` [2,1] tampak lebih baik, tetapi pada 400 match baru tidak satu pun terbukti di kedua kekuatan musuh. `core` 1 juga menurunkan bintang sekitar 0,1 dan HP 2 sampai 3.

```diff
--- a/brain.py
+++ b/brain.py
@@ -471,6 +471,11 @@
         """The characters that carry the comp: the best damage dealers owned."""
         return sorted((n for n in self.team if self.wanted(n)), key=lambda n: (carry_rank(n), n))[:self.config["core"]]
 
+    def cheapest_gap(self):
+        """Cost of the cheapest character that would bring an unfinished goal bond closer, 0 without a gap."""
+        gaps = set(self.missing())
+        return min((UNITS[n][0] for n in UNITS if n not in self.team and UNITS[n][1] & gaps), default=0)
+
     def copies_wanted(self, name):
         """Two stars for everybody in the comp, three stars for cheap core characters."""
         return 9 if name in self.core() and UNITS[name][0] <= 3 else 3
@@ -503,7 +508,8 @@
         gaps = level >= self.config["search_from_level"] and self.missing()
         for card in offers:
             name, cost = card["name"], UNITS[card["name"]][0]
-            if gaps and name in self.team and not (name in self.core() and self.copies[name] < 3):
+            if gaps and name in self.team and not (name in self.core() and self.copies[name] < 3
+                                                   and coins - cost >= self.cheapest_gap()):
                 continue
             # outsiders only stand in while there are not enough characters for the team
             nobody_in_front = not any("on" in rows(n) for n in self.team)
@@ -519,9 +525,9 @@
                 self.copies[name] += 1
                 return [click(card["x"], 0.15, 0.6)]
         # an unfinished comp needs its missing members more than another level
-        search = level >= self.config["search_from_level"] and (self.missing() or self.weak_core())
+        search = level >= self.config["search_from_level"] + (self.cheapest_gap() >= 5) and (self.missing() or self.weak_core())
         if (search and self.refreshes < self.config["max_refresh"][stage] and free > 0
-                and coins - self.reserve(coins, level, characters=False) >= 4):
+                and coins - self.reserve(coins, level, characters=False) >= max(4, 2 + self.cheapest_gap())):
             self.refreshes += 1
             return [click(*REFRESH, 1)]
         # a level brings one more place, which is worth nothing while the places there are stay empty
@@ -536,7 +542,7 @@
         if self.front_tries and not any("on" in rows(n) for n in self.team) and coins >= 3 and self.refreshes < 5:
             self.refreshes += 1
             return [click(*REFRESH, 1)]
-        if self.refreshes < self.config["max_refresh"][stage] and budget >= 6 and free > 0:
+        if self.refreshes < self.config["max_refresh"][stage] and budget >= max(6, 2 + self.cheapest_gap()) and free > 0:
             self.refreshes += 1
             return [click(*REFRESH, 1)]
         self.shopped = True
```

## Plot Armor yang mengeluarkan anggota comp

Match Taman Monster 7, tingkat kesulitan 4, `brain.py` `7e74bad834`.

Di ronde 1-6 (`155745_armor.jpg`) bot memberi Hysilens, anggota comp, Plot Armor "Menyendiri": "Karakter ini meninggalkan arena untuk sementara", lalu kembali sebagai versi bintang 3. Kartu detailnya menulis "Pengerahan dibuka setelah Node 5" (`155755_detail.jpg`). Pertarungan 1-6 berjalan dengan 6 dari 7 tempat terisi, dan Hysilens masih di bench pada ronde 2-5.

"Warisan Tekad" (`152131_armor.jpg`) juga merugikan comp: karakter berubah menjadi karakter lain dengan bintang yang sama.

Perbaikan memberi kedua jenis Plot Armor ini nilai -100. Pada 13 gambar Plot Armor di `shots/`, hanya pilihan di `155745` yang berubah: Hysilens mendapat "Tamu Pesta Gesit". Simulator tidak memodelkan Plot Armor, jadi efeknya pada kemenangan tidak diukur.

```diff
--- a/brain.py
+++ b/brain.py
@@ -432,6 +432,9 @@
             for side, text in texts.items():
                 fit, rank = items.halo_score(view.image, side, items.ADVICE.get(name, ([], []))[1])
                 score = 12 - rank if fit >= 0.72 else 0.5 * self.text_score(text)
+                # these take the wearer out of the team: away for some rounds, or turned into somebody else
+                if "meninggalkan" in text or "berubah menjadi" in text:
+                    score = -100
                 bonus = -1.5 * carry_rank(name) if name else -abs(index - self.main_index)
                 options.append((score + bonus, -index, side))
         _, index, side = max(options) if options else (0, -self.main_index, "left")
```

**Setelan untuk Taman Monster 7.** Pada 400 match (seed 2700000-2700399) kedua kekuatan musuh, `core` 1, `search_from_level` 9, `level_goal` 7/9/9, dan `max_refresh` 5/20/20 tidak terbukti menaikkan peluang ikatan. Dengan setelan sekarang ikatan tercapai pada 92,8% (NEED 1,0) dan 90,8% (NEED 1,3) match simulator.

## Koin sisa sesudah comp lengkap: tidak ada usulan

Pada match Taman Monster 7 (tingkat kesulitan 4, menang, 67 HP) comp lengkap sejak ronde 3-1. Sesudah itu bot terus me-refresh dan melewatkan tiga kartu Mydei (16:18:32, 16:22:18, 16:24:56), padahal 6 dari 9 salinan untuk bintang 3 sudah ada.

Tiga aturan untuk membeli salinan sampai bintang 3 sesudah comp lengkap, dan `level_goal` babak 3 = 10, dicoba dengan `brain.py` `be9f70d06b`: 400 match biasa (seed 2800000-2800399; NEED 1,0, 1,3, dan 1,6) dan 400 match dengan 80 koin tambahan di 3-1 (seed 2900000-2900399; NEED 1,3 dan 1,6). Tidak satu pun terbukti menaikkan peluang ikatan atau kemenangan. Membeli salinan untuk semua anggota sekaligus dan level 10 menurunkan bintang rata-rata. Karena itu tidak ada perubahan yang diusulkan. Simulator menebak nilai bintang (`STAR_POWER` 0,5).

## Mengulang pengukuran

```
python test_sim.py                              tes simulator
python sim.py                                   bandingkan simulator dengan rekaman
python tune.py                                  cari setelan
python tune.py --search-with brain_usulan.py    cari setelan dengan salinan brain.py yang diubah
python tune.py --brain brain_usulan.py          bandingkan salinan brain.py dengan yang asli
```
