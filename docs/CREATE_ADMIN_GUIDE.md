# Panduan Penggunaan create_admin.py

## Deskripsi
Script `create_admin.py` adalah utilitas untuk membuat akun administrator pada sistem File Transfer Server. Script ini mendukung dua mode operasi: mode interaktif dan mode dengan parameter.

## Prasyarat
- Python 3.6 atau lebih tinggi
- Database sudah diinisialisasi (file `db/filetransfer.db` sudah ada)
- Pastikan Anda berada di direktori root project saat menjalankan script

## Cara Penggunaan

### Mode 1: Mode Interaktif
Mode interaktif memungkinkan Anda membuat akun admin dengan input satu per satu.

**Perintah:**
```bash
python create_admin.py
```

**Contoh sesi interaktif:**
```
==================================================
Admin Account Creator
==================================================

Enter admin username: admin
Enter admin email: admin@example.com
Enter admin password: admin123
Confirm admin password: admin123

Creating admin account...
✅ Admin account 'admin' created successfully!
   User ID: 1
```

### Mode 2: Mode dengan Parameter
Mode ini memungkinkan Anda membuat akun admin langsung dengan memberikan parameter melalui command line.

**Perintah:**
```bash
python create_admin.py <username> <email> <password>
```

**Contoh:**
```bash
python create_admin.py admin admin@example.com admin123
```

**Output:**
```
==================================================
Admin Account Creator
==================================================

Creating admin account 'admin'...
✅ Admin account 'admin' created successfully!
   User ID: 1
```

## Parameter

| Parameter | Deskripsi | Wajib | Contoh |
|-----------|-----------|-------|--------|
| `username` | Nama pengguna untuk akun admin | Ya | `admin` |
| `email` | Alamat email untuk akun admin | Ya | `admin@example.com` |
| `password` | Password untuk akun admin | Ya | `admin123` |

## Validasi yang Dilakukan

Script ini melakukan validasi berikut:

1. **Username tidak boleh kosong** - Script akan menolak jika username kosong
2. **Email tidak boleh kosong** - Script akan menolak jika email kosong
3. **Password tidak boleh kosong** - Script akan menolak jika password kosong
4. **Password harus sama** - Pada mode interaktif, konfirmasi password harus sama dengan password

## Contoh Penggunaan dalam Berbagai Skenario

### Skenario 1: Membuat Admin Pertama Kali
```bash
# Pastikan database sudah diinisialisasi
python db/init_db.py

# Buat akun admin
python create_admin.py admin admin@example.com SecurePass123!
```

### Skenario 2: Membuat Admin Tambahan
```bash
python create_admin.py superadmin superadmin@example.com SuperSecure456!
```

### Skenario 3: Mode Interaktif untuk Keamanan Lebih
```bash
# Mode interaktif lebih aman karena password tidak tersimpan di history command
python create_admin.py
```

## Troubleshooting

### Error: "Failed to create admin account"
**Penyebab:** 
- Username atau email sudah digunakan
- Database tidak dapat diakses
- Koneksi database bermasalah

**Solusi:**
1. Pastikan database file (`db/filetransfer.db`) ada dan dapat diakses
2. Cek apakah username atau email sudah digunakan
3. Pastikan permission file database sudah benar

### Error: "Passwords do not match!"
**Penyebab:** Password dan konfirmasi password berbeda pada mode interaktif

**Solusi:** Masukkan password yang sama untuk kedua kalanya

### Error: "Username cannot be empty!"
**Penyebab:** Username dikosongkan

**Solusi:** Masukkan username yang valid

## Keamanan

### Rekomendasi Keamanan:
1. **Gunakan password yang kuat** - Minimal 8 karakter, kombinasi huruf besar, kecil, angka, dan simbol
2. **Jangan simpan password di history command** - Gunakan mode interaktif untuk keamanan lebih
3. **Batasi akses ke script** - Hanya administrator yang boleh menjalankan script ini
4. **Gunakan email yang valid** - Untuk keperluan reset password dan notifikasi

### Contoh Password yang Kuat:
```bash
# Contoh password kuat
python create_admin.py admin admin@example.com "Admin@2024!Secure"
```

## Integrasi dengan Sistem

Setelah akun admin dibuat, Anda dapat:
1. Login ke sistem menggunakan username dan password yang telah dibuat
2. Mengakses dashboard admin di `/admin`
3. Mengelola pengguna, file, dan pengaturan sistem

## Catatan Penting

- Script ini hanya dapat dijalankan oleh orang yang memiliki akses ke server
- Pastikan untuk mengganti password default setelah login pertama
- Backup database secara berkala untuk mencegah kehilangan data
- Jangan menjalankan script ini di production environment tanpa pengawasan

## Dukungan

Jika mengalami masalah, silakan:
1. Cek log error di console
2. Pastikan semua dependency sudah terinstall
3. Verifikasi konfigurasi database
4. Hubungi administrator sistem jika masalah berlanjut
