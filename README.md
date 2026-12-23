# FixtureLab: Football Tournament Scheduler

Simulator penjadwalan turnamen sepak bola berbasis **greedy graph coloring** (Python + Streamlit). Data pertandingan sintetis, menggunakan delapan nama klub Liga Inggris untuk demonstrasi. **Bukan jadwal resmi Premier League.**

## Fitur
- Edit klub (2–20 peserta), generate single round robin otomatis.
- Graf konflik dan pewarnaan greedy **ditulis sendiri**, urutan derajat menurun lalu ID pertandingan.
- Kalender dark mode dengan aksen hijau, filter jadwal per klub, tampilan graf interaktif.
- Log langkah greedy, validasi konflik klub/lapangan, ekspor CSV.
- Alokasi kapasitas lapangan setelah pewarnaan. Jika satu warna memuat lebih banyak pertandingan daripada lapangan, dibagi ke slot tambahan. Warna graf dan slot aktual dilaporkan terpisah.

## Menjalankan secara lokal
1. Instal Python **3.11 atau 3.12**.
2. Ekstrak ZIP, buka terminal di folder `football_scheduler` (folder yang berisi `app.py`).
3. Buat lingkungan virtual:
   - Windows PowerShell: `py -m venv .venv` lalu `.venv\Scripts\Activate.ps1`
   - macOS/Linux: `python3 -m venv .venv` lalu `source .venv/bin/activate`
4. Instal dependensi: `python -m pip install -r requirements.txt`
5. Jalankan: `python -m streamlit run app.py`
6. Buka alamat lokal yang ditampilkan, biasanya `http://localhost:8501`.
7. Opsional: jalankan pengujian `python -m pytest -q`.

## Deployment ke Streamlit Community Cloud
1. Buat repository GitHub baru, misalnya `fixturelab-scheduler`.
2. Upload **isi folder `football_scheduler`** ke root repository (pastikan `app.py`, `scheduler.py`, `requirements.txt`, dan `.streamlit/config.toml` berada pada lokasi yang benar).
3. Login ke [Streamlit Community Cloud](https://share.streamlit.io/) menggunakan GitHub.
4. Klik **Create app** / **New app**, pilih repository dan branch yang sudah di-push.
5. Isi **Main file path** dengan `app.py`, lalu klik **Deploy**.
6. Setelah deployment, buka URL aplikasi dan klik **Generate jadwal**. Coba ekspor CSV dan cek tab **Data & validasi**.
7. Jika gagal build, lihat log deployment. Pastikan `requirements.txt` berada di root repo dan Python versi yang dipilih kompatibel.

> Label tombol di dashboard Streamlit Cloud dapat berubah. Ikuti opsi membuat aplikasi dari GitHub repository.

## Aturan inti
- Vertex = pertandingan; edge = dua pertandingan memiliki klub sama; warna = kelompok slot bebas konflik.
- Pilihan greedy: urut degree terbesar; tie-break `match_id`; ambil warna terkecil yang belum dipakai tetangga yang sudah berwarna.
- Jadwal untuk 8 klub memuat **28 pertandingan**. Secara matematis 7 ronde dengan 4 pertandingan mungkin, tetapi implementasi greedy tidak dijamin memakai hanya 7 warna.
- Jadwal tidak mengoptimalkan jeda istirahat antarklub, stadion nyata, atau home-away resmi.
- Session State tidak menyimpan data secara permanen setelah sesi berakhir. Gunakan CSV untuk menyimpan hasil.

## Struktur berkas
- `app.py`: UI Streamlit.
- `scheduler.py`: algoritma, generator, alokasi dan validasi.
- `tests/test_scheduler.py`: pengujian otomatis.
- `.streamlit/config.toml`: tema.
- `PRD_Penjadwalan_Turnamen_Sepak_Bola.docx`: spesifikasi proyek.
- `requirements.txt`: dependensi.

## Referensi
Metode mengikuti `Aplikasi_Teori_Graf_ok.pdf` halaman 24–32 (graf konflik dan greedy coloring). PRD dilampirkan sebagai acuan implementasi.
