# PRD — SMPN 37 Jakarta (Tahap 1)

## Original problem statement
Buatkan aplikasi web untuk SMPN 37 Jakarta. Tahap pertama: sistem login dan manajemen profil.
Semua pengguna (guru dan admin) login dengan username: guru37JUARA dan password: @123Smp37
Setelah login, pengguna memilih tahun ajaran. Tahun ajaran dimulai dari 2026/2027. Tahun ajaran baru otomatis muncul setiap tanggal 1 Juli.
Setelah memilih tahun ajaran, pengguna masuk ke halaman pilih profil.
Profil Admin: sudah tersedia otomatis, PIN admin 012569, admin bisa mengakses semua data, melihat dan mereset PIN semua guru.
Profil Guru: guru membuat profil baru jika belum punya. Data: nama lengkap + gelar, NIP, mata pelajaran (bisa >1), kelas yang diampu, status wali kelas, PIN 6 digit angka. Jika wali kelas, wajib memilih kelas yang diwali. Setelah profil dibuat, guru masuk dengan PIN. Guru bisa mengedit profilnya.
Belum perlu input nilai, raport, atau leger.

User choices: kelas & mapel dari Excel (7A–9H, 10 mapel), admin bisa tambah/ubah; profil permanen, data mapel/kelas/wali per tahun ajaran; tampilan formal warna sekolah.

## Architecture
- FastAPI + MongoDB (teachers, assignments per year, master, login_attempts); JWT session + profile tokens (httpOnly cookie + header fallback); PIN bcrypt hash + Fernet-encrypted copy for admin view
- React + shadcn; routes /login, /tahun-ajaran, /profil, /guru, /admin

## Personas
Guru SMPN 37, Admin sekolah

## Implemented (2026-10-10)
- Shared login with lockout (5 tries/15 min), academic years computed (2026/2027 start, new on 1 July)
- Netflix-style profile picker, PIN dialog, teacher create/edit (per-year assignment, unique homeroom per class/year, unique NIP)
- Admin panel: teacher table (search, view PIN, reset PIN custom/random, edit, delete), class & subject CRUD
- Tested: backend + frontend all pass (iteration_1)

## Update (2026-10-10)
- Form profil guru: pilih mapel lalu kelasnya per mapel (teaching=[{subject, classes}]); daftar mapel + kelas bisa diedit/dihapus; dashboard guru & tabel admin menampilkan format mapel (kelas). Tested iteration_2 + edit bug fixed.

## Update 2 (2026-10-10)
- Admin: Data Murid per TA (upload Excel template No/Nama Lengkap/Jenis Kelamin/Agama/NISN/Kelas, unduh template, CRUD manual, daftar per kelas) — students.py
- Guru: Input Nilai (/guru/nilai): semester, mapel-kelas dari profil, formatif/sumatif + deskripsi, label otomatis F#/S# (renumber on delete), input manual & paste (kolom/baris), validasi 0-100 atau karakter non-angka, Clear — grades.py
- Tested iteration_3; route-shadowing bug on /admin/students fixed and verified via curl

- Data Murid: pilihan tampilan Per Kelas / Seluruh Kelas 7 / 8 / 9 / Semua Kelas (2026-10-16)

- Input nilai: penilaian baru otomatis dibuat juga di kelas selevel (mapel sama, diampu guru yang sama) via group_id; edit deskripsi & hapus ikut tersinkron (2026-10-16)

- Rekap nilai (guru: mode Rekap di Input Nilai; admin: tab Rekap Nilai) + unduh Excel header 2 baris Formatif/Sumatif (2026-10-16)

- Raport (pengaturan identitas/logo/kepsek oleh admin; PDF per murid & per kelas; wali kelas pilih nilai per mapel, tiap nilai kolom sendiri) & Leger (pratinjau + Excel, F lalu S per mapel) — report.py, /guru/wali, tab admin (2026-10-28). Layout raport masih standar: MENUNGGU template dari user.

- Raport PDF mengikuti contoh raport.xlsx (kop, NILAI AKADEMIK + KKTP + F1-F3/S1-S3, ketidakhadiran & catatan wali kelas, tanda tangan); KKTP per mapel di pengaturan; default identitas dari template (2026-10-28)

- Raport PDF digambar ulang (rapor_pdf.py, canvas absolut) agar identik dengan contoh raport.pdf: kertas F4, Times (Liberation Serif), bingkai dekoratif, logo Jaya Raya default dari contoh, posisi/ukuran tabel & border sama (2026-10-28)

## Backlog
- P1: Input nilai, raport, leger (next phases)
- P1: Admin change own PIN from UI
- P2: Copy last year's data when teacher fills new year; explicit CORS origin for production
