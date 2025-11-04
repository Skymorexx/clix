# Anket Parser GUI

Tauri + React tabanlı masaüstü uygulaması.

## Gereksinimler

- Node.js 18+
- Rust (Tauri için)
- npm veya yarn

## Kurulum

```bash
npm install
```

## Geliştirme

```bash
# Tauri development mode (hot reload)
npm run tauri:dev

# Sadece web UI geliştirmek için
npm run dev
```

## Build

```bash
# Tauri uygulamasını build et
npm run tauri:build
```

Build edilen uygulama `src-tauri/target/release` klasöründe bulunur.

## Özellikler

- PDF, DOCX, Excel dosyalarını parse etme
- Schema seçimi ile alan eşleştirme
- FastAPI backend ile entegrasyon
- Modern ve responsive UI

## Yapılacaklar

- [ ] FastAPI backend entegrasyonunu tamamla
- [ ] Gerçek zamanlı parse progress gösterimi
- [ ] Export fonksiyonları (JSON, Excel, CSV)
- [ ] Schema yönetimi UI
- [ ] Batch processing desteği
