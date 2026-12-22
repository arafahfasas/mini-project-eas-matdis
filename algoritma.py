from itertools import combinations

HARI_DEFAULT = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")

KRS_CONTOH = {
    "Andi":  ["Kalkulus", "Fisika Dasar", "Logika Informatika",
              "Bahasa Inggris", "Dasar Pemrograman"],
    "Budi":  ["Kalkulus", "Kimia Dasar", "Bahasa Inggris"],
    "Citra": ["Fisika Dasar", "Struktur Data"],
    "Dewi":  ["Logika Informatika", "Struktur Data"],
    "Eka":   ["Kimia Dasar", "Dasar Pemrograman"],
}


class DataTidakValid(ValueError):
    """Input KRS tidak bisa diproses. Pesannya boleh ditampilkan ke pengguna."""


def bersihkan_krs(krs):
    """Rapikan spasi, buang mata kuliah kosong/ganda, dan validasi input."""
    if not isinstance(krs, dict) or not krs:
        raise DataTidakValid("Data KRS masih kosong.")

    hasil = {}
    for nama, daftar in krs.items():
        nama = str(nama).strip()
        if not nama:
            raise DataTidakValid("Nama mahasiswa tidak boleh kosong.")
        if nama in hasil:
            raise DataTidakValid(f"Nama mahasiswa ganda: {nama}.")
        if not isinstance(daftar, (list, tuple)):
            raise DataTidakValid(f"Mata kuliah {nama} harus berupa list.")
        unik = list(dict.fromkeys(str(mk).strip() for mk in daftar
                                  if str(mk).strip()))
        if not unik:
            raise DataTidakValid(f"{nama} belum mengambil mata kuliah.")
        hasil[nama] = unik
    return hasil


def bangun_graf(krs):
    """Kembalikan (graf, konflik).

    graf    : {matkul: set(matkul yang bentrok)}
    konflik : {(matkul_a, matkul_b): [mahasiswa penyebab]}
    """
    graf = {mk: set() for daftar in krs.values() for mk in daftar}
    konflik = {}
    for mahasiswa, daftar in krs.items():
        for a, b in combinations(daftar, 2):
            graf[a].add(b)
            graf[b].add(a)
            kunci = (a, b) if (b, a) not in konflik else (b, a)
            konflik.setdefault(kunci, []).append(mahasiswa)
    return graf, konflik


def welsh_powell(graf):
    """Warnai graf. Kembalikan (warna, langkah) untuk simulasi bertahap."""
    # sorted() stabil: derajat sama mengikuti urutan input
    urutan = sorted(graf, key=lambda v: len(graf[v]), reverse=True)
    warna, langkah = {}, []
    for nomor, mk in enumerate(urutan, 1):
        terpakai = {warna[t] for t in graf[mk] if t in warna}
        w = 0
        while w in terpakai:
            w += 1
        warna[mk] = w
        langkah.append({
            "nomor": nomor,
            "matkul": mk,
            "derajat": len(graf[mk]),
            "warna_terpakai_tetangga": sorted(terpakai),
            "warna_dipilih": w,
            "pewarnaan_sementara": dict(warna),
        })
    return warna, langkah


def klik_maksimum(graf):
    """Klik terbesar (Bron-Kerbosch). Ukurannya = batas bawah jumlah hari."""
    terbaik = []

    def cari(klik, kandidat, dikecualikan):
        nonlocal terbaik
        if not kandidat and not dikecualikan:
            if len(klik) > len(terbaik):
                terbaik = klik
            return
        for v in list(kandidat):
            cari(klik + [v], kandidat & graf[v], dikecualikan & graf[v])
            kandidat.remove(v)
            dikecualikan.add(v)

    cari([], set(graf), set())
    return [mk for mk in graf if mk in terbaik]


def jadwalkan(krs, nama_hari=HARI_DEFAULT):
    """Fungsi utama yang dipanggil website."""
    krs = bersihkan_krs(krs)
    graf, konflik = bangun_graf(krs)
    warna, langkah = welsh_powell(graf)

    jumlah_hari = max(warna.values()) + 1
    hari = [nama_hari[i] if i < len(nama_hari) else f"Hari {i + 1}"
            for i in range(jumlah_hari)]
    klik = klik_maksimum(graf)

    return {
        "simpul": [{"matkul": mk, "derajat": len(graf[mk]),
                    "warna": warna[mk], "hari": hari[warna[mk]]}
                   for mk in graf],
        "sisi": [{"a": a, "b": b, "mahasiswa": siapa}
                 for (a, b), siapa in konflik.items()],
        "langkah": langkah,
        "jumlah_hari": jumlah_hari,
        "jadwal": {hari[w]: [mk for mk in warna if warna[mk] == w]
                   for w in range(jumlah_hari)},
        "jadwal_mahasiswa": {
            nama: {mk: hari[warna[mk]]
                   for mk in sorted(daftar, key=warna.get)}
            for nama, daftar in krs.items()
        },
        "klik_maksimum": klik,
        # False artinya belum terbukti optimal, bukan pasti tidak optimal
        "terbukti_minimum": len(klik) == jumlah_hari,
    }
