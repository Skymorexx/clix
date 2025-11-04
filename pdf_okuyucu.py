import fitz  # PyMuPDF
import os
from pathlib import Path


def pdf_oku_ve_yazdir(klasor_yolu):
    """
    Belirtilen klasördeki tüm PDF dosyalarını bulur ve içeriklerini yazdırır.

    Args:
        klasor_yolu: PDF dosyalarının bulunduğu klasörün yolu
    """
    klasor = Path(klasor_yolu)

    # Klasörün var olup olmadığını kontrol et
    if not klasor.exists():
        print(f"HATA: '{klasor_yolu}' klasörü bulunamadı!")
        return

    # Klasördeki tüm PDF dosyalarını bul
    pdf_dosyalari = list(klasor.glob("*.pdf"))

    if not pdf_dosyalari:
        print(f"'{klasor_yolu}' klasöründe PDF dosyası bulunamadı.")
        return

    print(f"{len(pdf_dosyalari)} adet PDF dosyası bulundu.\n")
    print("=" * 80)

    # Her PDF dosyasını oku ve yazdır
    for pdf_yolu in pdf_dosyalari:
        print(f"\n📄 Dosya: {pdf_yolu.name}")
        print("-" * 80)

        try:
            # PDF dosyasını aç
            doc = fitz.open(pdf_yolu)

            print(f"Sayfa sayısı: {len(doc)}\n")

            # Her sayfayı oku
            for sayfa_no in range(len(doc)):
                sayfa = doc[sayfa_no]
                metin = sayfa.get_text()

                print(f"--- Sayfa {sayfa_no + 1} ---")
                print(metin)
                print()

            # Dosyayı kapat
            doc.close()

        except Exception as e:
            print(f"HATA: '{pdf_yolu.name}' dosyası okunurken hata oluştu: {e}")

        print("=" * 80)


if __name__ == "__main__":
    # Anketler klasörünün yolu
    anketler_klasoru = "Anketler"

    # PDF dosyalarını oku ve yazdır
    pdf_oku_ve_yazdir(anketler_klasoru)
