# Situs MasHIRO Labs

Situs statis tanpa pustaka luar. Bangun dengan `python3 bangun.py`, lalu terbitkan isi `keluaran/`.

- `situs.json`: alamat situs, email, tautan dukungan, daftar bahasa, dan urutan aplikasi. Aplikasi pertama menjadi unggulan di beranda.
- `isi/<bahasa>.json`: teks beranda, katalog, footer, dan privasi situs.
- `aplikasi/<nama>/`: satu folder per aplikasi. `aplikasi.json` berisi data teknis dan rilis, `<bahasa>.json` berisi teks laman, panduan, dan kebijakan privasinya.
- Gambar tiap aplikasi ada di `aset/<nama>/`: `ikon.svg` dan tangkapan layar.

Rilis baru: isi `rilis` di `aplikasi.json`. Selama kosong, laman menampilkan "Segera hadir". APK ditaruh di `unduh/` dan dilayani situs ini juga; build berhenti bila SHA-256 atau ukurannya tidak cocok.
`{"versi": "1.0.0", "tanggal": "2027-01-15", "ukuran_mb": 12.5, "sha256": "...", "unduh": "https://...", "catatan": {"id": ["..."], "en": ["..."]}}`

Aplikasi baru: salin folder `aplikasi/rakit`, ganti isinya, tambahkan gambar, lalu tambahkan namanya ke `aplikasi` di `situs.json`. Bagian `gagal`, `format`, dan `komputer` boleh dihapus bila tidak cocok.

Tangkapan layar hanya ada untuk bahasa aplikasi yang sudah terbit (`aset/<nama>/beranda-<bahasa>-720.webp`); bahasa lain otomatis memakai yang Inggris. Setelah versi aplikasi berbahasa baru terbit, tambahkan gambarnya, ubah `bahasa_nilai`, kalimat "gambar menunjukkan antarmuka Inggris" di `layar_catatan`, dan nama tombol Inggris ("Install", "Why?") di teks laman.

Bahasa baru: terjemahkan semua `id.json` mengikuti `glosarium.md`, lalu tambahkan kodenya ke `bahasa`. Build berhenti bila ada teks yang kurang.

- `alat/cek.js` memeriksa tautan, lebar layar, gambar, dan area sentuh. Jalankan juga setelah `bangun.py --contoh-rilis`.
- `alat/gambar.py` mengolah tangkapan layar, `alat/bagikan.js` membuat gambar bagikan (butuh Playwright).

Huruf: Plus Jakarta Sans (OFL). Ikon: Lucide (ISC).

Terbit: isi `keluaran/` disalin ke cabang `main`, yang dilayani GitHub Pages.
