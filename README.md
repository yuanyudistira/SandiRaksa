<p align="center">
  <img src="docs/sandiraksa-hero-banner.png" alt="SandiRaksa" width="720">
</p>

# SandiRaksa — Privacy Protection Framework for AI Systems

SandiRaksa membantu Anda memeriksa data sensitif sebelum membagikan dokumen atau teks ke layanan AI. Gunakan **aplikasi desktop** untuk meninjau berkas di komputer Anda, atau **SDK Python** untuk memeriksa teks di dalam aplikasi.

[Unduh aplikasi](https://github.com/yuanyudistira/SandiRaksa/releases/latest) · [Panduan desktop](docs/README.md) · [Mulai dengan SDK](docs/sdk/QUICKSTART.md) · [Arsitektur](docs/architecture/README.md)

## 🖥️ Aplikasi desktop

Misalnya, Anda ingin meminta bantuan AI untuk merangkum laporan. SandiRaksa dapat mengganti nama dan nomor identitas yang Anda pilih dengan token. Setelah menerima ringkasan, Anda dapat memulihkan token yang masih utuh menggunakan proyek asal.

### Fitur utama

- **Pemindaian lokal** memproses dokumen di komputer Anda. Tinjau temuan sebelum membuat salinan terlindungi.
- **Pengenalan data Indonesia** mencakup NIK, NPWP, nomor KK, BPJS, dan nomor telepon Indonesia.
- **Deteksi kontekstual** menggunakan petunjuk seperti label nama, struktur catatan, dan konteks tanggal lahir.
- **Pola kustom** membantu mengenali format khusus organisasi, misalnya nomor pegawai.
- **Tokenisasi per proyek** menjaga konsistensi penggantian nilai sejenis dan menyimpan pemetaan terenkripsi untuk pemulihan.
- **Clipboard Privacy Guard** dapat diaktifkan untuk menyamarkan teks yang disalin pada sistem yang didukung. Redaksi ini tidak menyediakan pemetaan untuk pemulihan.

### Format yang didukung

| Dokumen | Ekstensi | Panduan |
| --- | --- | --- |
| CSV dan Microsoft Excel | `.csv`, `.xlsx` | [Tinjau kolom yang akan dipindai](docs/README.md#deteksi-kolom-otomatis-excelcsv) |
| Microsoft Word dan PowerPoint | `.docx`, `.pptx` | [Pindai isi dokumen](docs/README.md#memindai-dokumen) |
| Teks biasa | `.txt` | [Tinjau hasil pemindaian](docs/README.md#meninjau-temuan) |

PDF belum didukung. Periksa kembali bagian dokumen yang tidak terbaca sebagai teks.

### Mulai menggunakan desktop

1. Pilih paket yang sesuai di [GitHub Releases](https://github.com/yuanyudistira/SandiRaksa/releases). Untuk Windows, gunakan installer atau versi portabel jika tersedia.
2. Buat proyek dan tambahkan [berkas contoh](example_file/README.md) untuk mencoba alur kerja.
3. Pindai dokumen, periksa temuan, lalu pilih data yang perlu dilindungi.
4. Buka salinan hasil proteksi dan periksa kembali sebelum membagikannya. Simpan dokumen asli secara terpisah.
5. Untuk [memulihkan data](docs/README.md#memulihkan-data), gunakan proyek asal beserta pemetaan dan kuncinya. Perubahan token oleh AI dapat menghambat pemulihan.

## 🔒 Headless Privacy SDK

SDK Python memproses teks tanpa antarmuka desktop. Versi `1.1.0.dev6` masih dalam tahap **pratinjau pengembangan**. Gunakan data sintetis untuk evaluasi.

Setelah mengikuti [panduan instalasi SDK](docs/sdk/INSTALLATION.md), coba contoh redaksi berikut.

```python
from sandiraksa.sdk import ProtectionResult, TextPrivacyEngine, TextPrivacyPolicy

policy = TextPrivacyPolicy.strict(required_recognizers=frozenset({"regex"}))
engine = TextPrivacyEngine(policy)
result = engine.protect("Kontak: demo@example.org")

if not isinstance(result, ProtectionResult):
    raise RuntimeError(result.reason_code)

assert result.protected_text == "Kontak: [EMAIL_REDACTED]"
```

| Kebutuhan | API | Hasil |
| --- | --- | --- |
| Menghapus nilai tanpa menyimpan pemetaan | `TextPrivacyEngine.protect()` | Teks dengan label redaksi |
| Mengganti nilai agar bisa dipulihkan | `ReversibleTextPrivacyEngine.tokenize()` | Token yang terikat pada satu lingkup pemrosesan |
| Memulihkan nilai untuk penerima yang berhak | `restore()` | Teks asli untuk token yang valid dalam lingkup aktif |

Aplikasi pemanggil harus memeriksa bukti proteksi sebelum mengirim teks dan memverifikasi hak akses sebelum pemulihan serta penyerahan hasil. Hentikan pengiriman jika pemeriksaan gagal. Jangan mengirim teks asli sebagai cadangan.

Pelajari [contoh pemeriksaan bukti](docs/sdk/QUICKSTART.md), [tokenisasi dan pemulihan](docs/sdk/REVERSIBLE_PREVIEW.md), [referensi API](docs/sdk/API_REFERENCE.md), dan [lima contoh Python](examples/sdk).

## 🎯 Data yang dapat dikenali

Delapan pengenal bawaan mencakup 13 tipe entitas dalam pemindaian teks.

| Kelompok | Identitas entitas SDK |
| --- | --- |
| Identitas Indonesia | `ID_NIK`, `ID_NPWP`, `ID_KK`, `ID_BPJS` |
| Nama dan tanggal lahir | `PERSON`, `DATE_OF_BIRTH` |
| Kontak | `EMAIL_ADDRESS`, `ID_PHONE`, `PHONE_NUMBER` |
| Keuangan | `CREDIT_CARD`, `IBAN_CODE` |
| Jaringan dan web | `IP_ADDRESS`, `URL` |

Nama tanpa petunjuk konteks dapat terlewat. Pengenalan BPJS dan pola khusus rekam medis tidak mencakup seluruh informasi kesehatan. Skor keyakinan aturan dan target F1 berbeda dari hasil pengukuran akurasi. Lihat [rincian pengenal](docs/sdk/SUPPORTED_ENTITIES.md) dan [metode evaluasi](docs/architecture/BENCHMARKS.md).

## 🏗️ Arsitektur dan status pengembangan

| Area | Status | Cakupan |
| --- | --- | --- |
| Desktop privacy protection | Tersedia | Dokumen lokal, pemulihan per proyek, dan proteksi clipboard |
| Headless Privacy SDK | Pratinjau pengembangan | Redaksi, tokenisasi, bukti proteksi, dan pemulihan teks |
| Enterprise privacy gateway | Usulan | Gateway HTTP wajib serta integrasi LibreChat dan LiteLLM |
| Agentic AI | Eksperimental | [SandiYudha](docs/sdk/INTEGRATION_GUIDE.md) menguji satu skenario sintetis melalui koneksi lokal |

Desktop dan SDK menggunakan daftar pengenal yang sama untuk pemindaian teks. SDK memanggil pengenal secara langsung. Proyek juga memiliki adaptor Microsoft Presidio, tetapi jalur standar SDK tidak memanggil analyzer Presidio.

**Usulan integrasi enterprise**

```text
LibreChat / aplikasi → SandiRaksa Privacy Gateway → LiteLLM + Presidio → LLM yang disetujui
```

Rancangan ini mewajibkan pemeriksaan permintaan, respons, dan hasil alat. Gateway HTTP mandiri dan integrasi native LiteLLM belum tersedia. Lihat [proposal gateway](docs/architecture/GATEWAY.md), [diagram sistem](docs/architecture/README.md), serta [rencana evaluasi dan pengembangan](docs/architecture/README.md#roadmap).

## 🛡️ Keamanan dan batas perlindungan

- Jaga akses ke proyek desktop, penyimpanan kunci sistem operasi, berkas asli, dan hasil pemulihan.
- SDK menyimpan pemetaan reversibel di memori selama lingkup aktif. Tutup lingkup setelah pemrosesan selesai.
- Kebijakan `default()` dapat melanjutkan pemrosesan setelah sebagian pengenal gagal. Kebijakan `strict()` memblokir kegagalan pemindaian yang terdeteksi. Pemindaian ulang dapat melewatkan pola yang sama.
- Hindari mencatat isi dokumen, prompt, token, atau hasil pemulihan dalam log. Keberhasilan pemindaian tidak menjamin data bebas dari informasi sensitif atau memenuhi persyaratan kepatuhan.

Baca [kebijakan privasi SDK](docs/sdk/PRIVACY_POLICIES.md) dan [model keamanan](docs/sdk/SECURITY_MODEL.md). Laporkan kerentanan secara privat melalui [panduan keamanan](SECURITY.md).

## 🔧 Pengembangan dari kode sumber

Gunakan Python 3.11 atau lebih baru dan Git. Jalankan perintah berikut untuk menyiapkan lingkungan pengembangan desktop.

```sh
git clone https://github.com/yuanyudistira/SandiRaksa.git
cd SandiRaksa
python -m venv .venv
source .venv/bin/activate
```

Di Windows PowerShell, ganti perintah aktivasi terakhir dengan `.\.venv\Scripts\Activate.ps1`.

```sh
python -m pip install -e ".[desktop,documents,dev]"
```

Siapkan model spaCy sesuai [panduan instalasi](docs/sdk/INSTALLATION.md), lalu jalankan aplikasi.

```sh
python -m sandiraksa
```

### Pengujian dan pemeriksaan kode

```sh
python -m pytest tests/unit/test_sdk_*.py tests/sdk
python -m pytest tests/unit
ruff check src/sandiraksa/sdk
ruff format --check src/sandiraksa/sdk
```

Untuk menguji SDK tanpa dependensi desktop, gunakan lingkungan terpisah sesuai [panduan SDK](docs/sdk/README.md).

### Struktur repositori

| Direktori | Isi |
| --- | --- |
| [src/sandiraksa/detection](src/sandiraksa/detection) | Mesin deteksi, pengenal, dan pola kustom |
| [src/sandiraksa/sdk](src/sandiraksa/sdk) | Kebijakan, proteksi teks, lingkup, dan pemulihan |
| [src/sandiraksa/documents](src/sandiraksa/documents) | Pembaca dan adaptor dokumen |
| [src/sandiraksa/clipboard](src/sandiraksa/clipboard) | Pemrosesan clipboard |
| [src/sandiraksa/security](src/sandiraksa/security) | Enkripsi dan pengelolaan kunci desktop |
| [tests](tests) | Pengujian unit, integrasi, keamanan, dan performa |

## 🤝 Kontribusi, lisensi, dan kontak

Baca [panduan kontribusi](CONTRIBUTING.md), [panduan build](BUILD.md), dan [catatan perubahan](CHANGELOG.md). Proyek ini menggunakan [lisensi MIT](LICENSE).

Untuk pertanyaan umum, hubungi [infosecguru.id@gmail.com](mailto:infosecguru.id@gmail.com) atau buka [GitHub Issues](https://github.com/yuanyudistira/SandiRaksa/issues) tanpa menyertakan data pribadi.
