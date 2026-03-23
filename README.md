# File Transfer Server

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-blue?style=flat&logo=python" alt="Python">
  <img src="https://img.shields.io/badge/Platform-Linux-orange?style=flat&logo=linux" alt="Platform">
</p>

Server transfer file berbasis web yang dibangun dengan Python, memungkinkan pengguna untuk mengupload, mendownload, dan mengelola file melalui antarmuka yang modern dan responsif.

## 📋 Daftar Isi

- [Fitur](#fitur)
- [Persyaratan](#persyaratan)
- [Instalasi](#instalasi)
- [Konfigurasi](#konfigurasi)
- [Cara Menjalankan](#cara-menjalankan)
- [Struktur Proyek](#struktur-proyek)
- [API Reference](#api-reference)
- [Troubleshooting](#troubleshooting)

## ✨ Fitur

### 🚀 Upload File

- Mendukung **multiple file** sekaligus
- Mendukung **file besar** (lebih dari 1GB)
- Drag & drop support
- Progress bar dengan informasi kecepatan upload

### ⬇️ Download File

- Streaming download untuk file besar
- Dukungan HEAD request untuk browser

### 📁 Manajemen Folder

- Buat folder baru
- Navigasi folder dengan breadcrumb
- Download folder sebagai file ZIP
- Hapus file atau folder

### 🎨 Antarmuka Pengguna (UI)

- **Dark theme** modern dengan gradient
- **Responsive design** (mobile-friendly)
- Ikon file berdasarkan ekstensi
- Toast notifications untuk feedback
- Modal dialog untuk konfirmasi aksi

## 📦 Persyaratan

| Komponen | Minimum               |
| -------- | --------------------- |
| Python   | 3.7+                  |
| OS       | Linux/Unix            |
| Disk     | Tergantung penggunaan |

## 🔧 Instalasi

### 1. Clone atau Download Project

```bash
git clone https://github.com/okidesu19/file-transfer.git
cd file-server
```

### 2. Install Dependencies

Tidak ada dependencies tambahan yang diperlukan karena project menggunakan library standar Python.

## ⚙️ Konfigurasi

Konfigurasi utama berada di file [`config.py`](config.py). Berikut beberapa pengaturan yang dapat diubah:

```python
# Server Configuration
PORT = 8012                      # Port server
SERVER_HOST = ""                 # Host (kosong = semua interface)

# Upload Directory
UPLOAD_DIR = "/home/tan/Unduhan/Uploads"  # Folder upload

# Upload Settings
MAX_UPLOAD_SIZE = 10 * 1024 * 1024 * 1024  # 10GB - max upload

# File Settings
BLOCKED_EXTENSIONS = ['exe', 'bat', 'sh', 'cmd', 'ps1', 'scr']  # Ekstensi yang diblokir

# UI Settings
APP_TITLE = "File Transfer - Garuda Linux"
APP_SUBTITLE = "Upload, organize & share your files"
```

### Mengubah Folder Upload

Edit baris berikut di [`config.py`](config.py:11):

```python
UPLOAD_DIR = "/path/to/your/upload/folder"
# Pastikan folder tersebut ada dan memiliki izin tulis
```

### Mengubah Port Server

```python
PORT = 8080  # Ganti dengan port yang diinginkan
```

## 🚀 Cara Menjalankan

### Menjalankan Server

```bash
# Mode normal
python3 server.py

# Atau dengan execute permission
chmod +x server.py
./server.py
```

### Mengakses Server

Setelah server berjalan, buka browser dan akses:

```
http://localhost:8012
```

atau

```
http://<ip-address>:8012
```

Jika ingin dapat diakses dari perangkat lain dalam jaringan:

```
http://192.168.1.100:8012
```

### Menghentikan Server

Tekan `Ctrl + C` di terminal tempat server berjalan.

## 📂 Struktur Proyek

```
file-server/
├── config.py           # Konfigurasi server
├── server.py           # Main entry point & HTTP handler
├── upload_handler.py  # Handler untuk upload file
├── download_handler.py # Handler untuk download file & folder
├── file_manager.py    # Manajemen file sistem
├── utils.py           # Fungsi utility
├── .gitignore         # File yang diabaikan git
└── README.md          # Dokumentasi ini
```

### Penjelasan File

| File                                         | Deskripsi                                             |
| -------------------------------------------- | ----------------------------------------------------- |
| [`config.py`](config.py)                     | Semua konfigurasi server                              |
| [`server.py`](server.py)                     | Main server dengan HTTP handler, routing, dan HTML UI |
| [`upload_handler.py`](upload_handler.py)     | 处理 upload file, parsing multipart                   |
| [`download_handler.py`](download_handler.py) | 处理 download file & folder ZIP                       |
| [`file_manager.py`](file_manager.py)         | Operasi file sistem (list, create, delete)            |
| [`utils.py`](utils.py)                       | Utility functions (sanitasi, format, dll)             |

## 📡 API Reference

### Endpoint API

| Method | Endpoint                                     | Deskripsi                      |
| ------ | -------------------------------------------- | ------------------------------ |
| GET    | `/api/files?path=<path>`                     | Mendapatkan daftar file/folder |
| POST   | `/upload`                                    | Upload file(s)                 |
| GET    | `/download/<filename>?path=<path>`           | Download file                  |
| GET    | `/download-folder/<foldername>?path=<path>`  | Download folder sebagai ZIP    |
| GET    | `/api/create-folder?name=<name>&path=<path>` | Buat folder baru               |
| GET    | `/api/delete?name=<name>&path=<path>`        | Hapus file/folder              |

### Contoh Penggunaan API

#### Mendapatkan Daftar File

```bash
curl "http://localhost:8012/api/files?path=documents"
```

#### Upload File

```bash
curl -X POST -F "files=@/path/to/file.txt" -F "path=" http://localhost:8012/upload
```

#### Download File

```bash
curl -o file.txt "http://localhost:8012/download/file.txt?path="
```

## ❓ Troubleshooting

### Server tidak bisa start

**Error:** `Permission denied`

```bash
# Pastikan port tidak digunakan
sudo lsof -i :8012

# Gunakan port lain
# Edit config.py PORT = 8080
```

**Error:** `File not found`

```bash
# Pastikan UPLOAD_DIR ada
mkdir -p /home/tan/Unduhan/Uploads
```

### Upload gagal

**Cek:**

1. Apakah folder upload ada dan dapat ditulis?
2. Apakah ukuran file melebihi batas (10GB)?
3. Apakah ekstensi file diblokir?

### Download gagal

**Cek:**

1. Apakah file ada di server?
2. Apakah path yang diberikan benar?
3. Cek log server untuk error details

### UI tidak muncul

**Cek:**

1. Apakah server berjalan di port yang benar?
2. Apakah browser mengakses URL yang benar?
3. Coba clear cache browser

---

<p align="center">Server ini digunakan untuk transfer file dalam satu jaringan lokal</p>
