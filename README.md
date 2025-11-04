# CLIX - CLInical forms to eXcel

Tauri + React tabanlı GUI ve FastAPI backend ile klinik formları Excel'e dönüştüren monorepo projesi.

## Proje Yapısı

```
.
├── apps/
│   ├── gui/          # Tauri + React frontend
│   └── api/          # FastAPI backend
├── packages/
│   ├── core/         # Core business logic (parsers, mapping, validation, export, audit)
│   └── schemas/      # Pydantic models ve YAML schema örnekleri
├── pyproject.toml    # Python dependencies ve tool konfigürasyonu
├── Makefile          # Geliştirme komutları
├── docker-compose.yml
└── .github/
    └── workflows/    # CI/CD pipeline
```

## Gereksinimler

- Python 3.11+
- Node.js 18+ (GUI için)
- Rust (Tauri için)
- Make (opsiyonel)

## Kurulum

### Python Bağımlılıkları

```bash
# Virtual environment oluştur
python -m venv .venv

# Aktive et (Windows)
.venv\Scripts\activate

# Aktive et (Linux/Mac)
source .venv/bin/activate

# Bağımlılıkları yükle
pip install -e ".[dev]"
```

### GUI Bağımlılıkları

```bash
cd apps/gui
npm install
```

## Kullanım

### Geliştirme

```bash
# API ve GUI'yi birlikte çalıştır
make dev

# Sadece API
make dev-api

# Sadece GUI
make dev-gui
```

### Test

```bash
# Tüm testleri çalıştır
make test

# Coverage raporu ile
make test-coverage
```

### Linting ve Formatting

```bash
# Ruff ile lint
make lint

# Black ile format
make format

# Her ikisi
make check
```

### Build

```bash
# Tauri GUI build
make build-gui

# API için PyInstaller ile tek dosya
make build-api

# Her ikisi
make build
```

## Docker

```bash
# Servisleri başlat
docker-compose up -d

# Logları görüntüle
docker-compose logs -f

# Durdur
docker-compose down
```

## API Endpointleri

API varsayılan olarak `http://localhost:8000` adresinde çalışır.

- `GET /health` - Health check
- `GET /docs` - Swagger UI
- `POST /api/v1/parse/pdf` - PDF parse
- `POST /api/v1/parse/docx` - DOCX parse
- `GET /api/v1/schemas` - Kullanılabilir schema listesi

## Paketler

### `packages/core`

Core business logic:
- `parsers/` - PDF, DOCX, Excel parsers
- `mapping/` - Field mapping logic
- `validation/` - Data validation
- `export/` - Export fonksiyonları
- `audit/` - Audit trail

### `packages/schemas`

- Pydantic modelleri
- YAML schema tanımları
- Örnek veri yapıları

## Lisans

MIT
