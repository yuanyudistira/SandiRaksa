<p align="center">
  <img src="docs/sandiraksa-hero-banner.png" alt="SandiRaksa" width="720">
</p>

# SandiRaksa

**Local Privacy Gateway for AI**

SandiRaksa protects sensitive information before you share it with public AI systems. All processing happens locally on your machine — your data never leaves.

## Two Ways to Use SandiRaksa

| | SandiRaksa Desktop | SandiRaksa Privacy SDK |
|---|---|---|
| **For** | Individuals and professionals | Software developers |
| **Interface** | Standalone Windows application | Python library (headless) |
| **Documents** | CSV, Excel, Word, PowerPoint, TXT | Text strings |
| **Reversible** | ✅ Restore original data after AI response | ❌ One-way redaction |
| **Features** | Token vault, encryption, project management | Fail-closed design, protection evidence |
| **Install** | Download from [Releases](https://github.com/yuanyudistira/SandiRaksa/releases) | `pip install -e ".[sdk-headless]"` |

## 🔒 Privacy SDK Quickstart

For developers building privacy-aware applications:

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy, ProtectionResult

policy = TextPrivacyPolicy.default()
engine = TextPrivacyEngine(policy)

result = engine.protect("Contact Budi at budi@example.com or 08123456789")

if isinstance(result, ProtectionResult):
    print(result.protected_text)
    # "Contact Budi at [EMAIL_ADDRESS_REDACTED] or [ID_PHONE_REDACTED]"
```

For high-assurance scenarios, use strict mode:

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy, BlockedResult

policy = TextPrivacyPolicy.strict(
    policy_id="my_gateway",
    required_recognizers=frozenset({"nik", "regex"}),
)
engine = TextPrivacyEngine(policy)

result = engine.protect("NIK: 3171234505880001")

if isinstance(result, BlockedResult):
    # Fail-closed: protection failed, do NOT use original text
    print(f"Blocked: {result.reason_code}")
```

**SDK Documentation:** [docs/sdk/README.md](docs/sdk/README.md)

## 🖥️ Desktop Application

> Lindungi Data Sebelum Berbagi ke AI

### Fitur Utama

- 🔒 **100% Lokal** — Semua pemrosesan dilakukan di komputer Anda
- 📋 **Clipboard Privacy Guard** — Proteksi real-time (opsional) untuk teks yang Anda salin
- 🔄 **Perlindungan Reversibel** — Kembalikan data asli setelah menerima hasil dari AI
- 🇮🇩 **Dukungan Indonesia** — Deteksi NIK, NPWP, No. KK, BPJS, dan data Indonesia lainnya
- 📄 **Multi-Format** — Dukung CSV, Excel, Word, PowerPoint, TXT
- 🛡️ **Aman** — Enkripsi AES-256-GCM untuk pemetaan reversibel
- 🧠 **Deteksi Nama Kontekstual** — Mengenali nama orang dari label, pola EMR, dan header kolom
- 📅 **Tanggal Lahir Cerdas** — Membedakan tanggal lahir dari tanggal kunjungan/janji temu

### Format yang Didukung

| Format | Ekstensi | Status |
|--------|----------|--------|
| CSV | `.csv` | ✅ Stable |
| Excel | `.xlsx` | ✅ Stable |
| Word | `.docx` | ✅ Stable |
| PowerPoint | `.pptx` | ✅ Stable |
| TXT | `.txt` | ✅ Stable |
| PDF | `.pdf` | 🔮 Future |

### Instalasi Desktop

Download versi terbaru dari [Release Page](https://github.com/yuanyudistira/SandiRaksa/releases/latest):
- `SandiRaksa-Setup-<versi>.exe` (installer — membuat shortcut Start Menu/desktop) **atau**
- `SandiRaksa-<versi>-windows-x64.exe` (portable, jalankan langsung)

> ⚠️ **Windows SmartScreen:** Saat pertama kali run, Windows mungkin menampilkan warning "Windows protected your PC" karena aplikasi belum ditandatangani secara komersial. Klik **"More info"** → **"Run anyway"** untuk melanjutkan. Jangan nonaktifkan SmartScreen secara global — ini adalah fitur keamanan Windows yang penting.

> ℹ️ Saat ini hanya tersedia build untuk **Windows**. Dukungan platform lain dapat menyusul di kemudian hari.

## 🎯 Entitas yang Dideteksi

| Entitas | Deskripsi | Akurasi Target |
|---------|-----------|----------------|
| NIK | Nomor Induk Kependudukan (16 digit) | ≥95% F1 |
| NPWP | Nomor Pokok Wajib Pajak | ≥90% F1 |
| KK | Nomor Kartu Keluarga | ≥90% F1 |
| BPJS | Nomor BPJS Kesehatan | ≥85% F1 |
| EMAIL | Alamat email | ≥95% F1 |
| PHONE | Nomor telepon Indonesia | ≥90% F1 |
| PERSON | Nama orang (NER) | ≥80% F1 |
| DATE_OF_BIRTH | Tanggal lahir | ≥80% F1 |
| CREDIT_CARD | Nomor kartu kredit | ≥95% F1 |
| IP_ADDRESS | Alamat IP | ≥95% F1 |

## 🧪 File Contoh untuk Testing

Folder [`example_file/`](example_file/) berisi file mockup untuk mencoba SandiRaksa:

| File | Format | Deskripsi |
|------|--------|-----------|
| `Data export CSV.csv` | CSV | Data tabular dengan kolom PII |
| `Data_Pasien_dan_EMR_3000.xlsx` | Excel | Mockup data pasien 3000 baris |
| `Mockup_Data_Sensitif_Pasien.docx` | Word | Dokumen dengan data sensitif |
| `Mockup_Data_Sensitif_Pasien 1.pptx` | PowerPoint | Presentasi dengan PII |
| `Mockup_Data_Sensitif_Pasien.txt` | Text | File teks dengan data PII |

> ⚠️ Semua data dalam file contoh adalah **100% fiktif** untuk keperluan demo.

## 🔧 Development

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) atau pip

### Setup

```bash
# Clone repository
git clone https://github.com/yuanyudistira/SandiRaksa.git
cd SandiRaksa

# Install with uv (recommended)
uv sync

# Or with pip - choose your profile:
pip install -e ".[sdk-headless]"      # Headless SDK only
pip install -e ".[desktop,documents]" # Full desktop app
pip install -e ".[dev]"               # Development with tests

# Download spaCy model
python -m spacy download en_core_web_sm
```

### Running

```bash
# Run desktop application
python -m sandiraksa

# Or after install
sandiraksa
```

### Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=sandiraksa --cov-report=html
```

### Linting

```bash
# Check code style
ruff check src tests

# Format code
ruff format src tests

# Type checking
mypy src
```

## 🏗️ Build

See [BUILD.md](BUILD.md) for complete build instructions including:
- Desktop executable (PyInstaller, Nuitka)
- SDK wheel distribution
- Windows installer

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [docs/README.md](docs/README.md) | Panduan pengguna desktop (Indonesian) |
| [docs/sdk/](docs/sdk/) | SDK developer documentation (English) |
| [BUILD.md](BUILD.md) | Build instructions |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guidelines |
| [SECURITY.md](SECURITY.md) | Security policy |
| [CHANGELOG.md](CHANGELOG.md) | Version history |

## 🔗 Related Projects

- [SandiYudha](https://github.com/yuanyudistira/sandiyudha) — PII detection benchmark corpus and accuracy tooling

## 🏗️ Arsitektur

```
SandiRaksa/
├── src/sandiraksa/
│   ├── app/          # Application core (commands, events, i18n)
│   ├── ui/           # PySide6 GUI
│   ├── domain/       # Domain models (finding, token, policy)
│   ├── detection/    # PII detection engine
│   │   ├── recognizers/  # Indonesian ID recognizers
│   │   ├── ner/          # Named Entity Recognition
│   │   └── confidence/   # Confidence scoring
│   ├── sdk/          # Headless Privacy SDK
│   ├── documents/    # Document handlers
│   ├── protection/   # Protection pipeline
│   ├── restore/      # Restore pipeline
│   ├── storage/      # Database & vault
│   ├── security/     # Crypto & security
│   └── config/       # Configuration
├── tests/            # Test suites
├── docs/             # Documentation
│   └── sdk/          # SDK documentation
├── examples/         # Example code
│   └── sdk/          # SDK examples
└── scripts/          # Build scripts
```

## 🔐 Keamanan

- Tidak ada upload dokumen ke server eksternal
- Tidak ada telemetri atau crash reporting dengan konten dokumen
- Enkripsi AES-256-GCM untuk pemetaan reversibel
- OS keychain untuk penyimpanan kunci
- XML parsing yang aman terhadap XXE attacks

## 📝 Lisensi

MIT License - Lihat [LICENSE](LICENSE) untuk detail.

Copyright (c) 2024 Yuan Yudistira

## 🤝 Kontribusi

Lihat [CONTRIBUTING.md](CONTRIBUTING.md) untuk panduan kontribusi.

## 📧 Kontak

- Email: infosecguru.id@gmail.com
- GitHub: https://github.com/yuanyudistira/SandiRaksa
- Website: https://sandiraksa.infosecguru.id
