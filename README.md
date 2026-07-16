# Implementasi Caching Sistem Tiket dengan Redis & Docker

## 1. Penjelasan Teknologi (Apa itu Redis & Docker?)

### Apa itu Redis?
Redis (Remote Dictionary Server) adalah database NoSQL bertipe Key-Value Store yang bekerja secara penuh di dalam RAM (In-Memory Data Store). Karena semua datanya dialokasikan langsung di RAM (tanpa pembacaan hard disk/SSD), kecepatan baca-tulis data di Redis sangat cepat (satuan mikrodetik). 

Pada arsitektur aplikasi backend, Redis paling sering digunakan sebagai Lapisan Caching (Penyimpanan Sementara). Tujuannya adalah mempercepat waktu respons aplikasi untuk request data yang berulang-ulang, sehingga server tidak perlu melakukan komputasi berat ke database utama terus-menerus.

### Apa itu Docker?
Docker adalah platform teknologi kontainerisasi (containerization). Docker memungkinkan kita mengemas aplikasi (seperti database Redis) beserta seluruh pustaka pendukungnya ke dalam satu wadah mandiri yang disebut Container. Dengan Docker, kita bisa menjalankan Redis secara instan hanya dengan satu baris perintah tanpa perlu menginstal Redis secara manual di Windows.

---

## 2. Tujuan Penerapan Redis pada Sistem Pemesanan Tiket
Pada sistem pemesanan tiket kapal penyeberangan dan paket wisata pulau, Redis memiliki peran penting untuk:
1.  Mengurangi Beban Database Utama: Informasi detail pulau/jadwal kapal yang dicari ribuan kali oleh wisatawan tidak perlu ditarik dari database fisik berulang kali. Cukup ditarik dari memory cache Redis yang super cepat.
2.  Manajemen Tiket Sementara (Booking Lock): Menyimpan status pemilihan kursi kapal yang sedang dipesan sementara oleh pengguna. Jika pengguna tidak melakukan transaksi pembayaran dalam waktu tertentu (misal 5 menit), data di Redis otomatis terhapus (expired) dan tiket kursi kapal tersebut bisa dipesan kembali oleh orang lain.
3.  Mempelajari Waktu Kedaluwarsa Data (Time-To-Live / TTL): Memahami penerapan efisiensi memori RAM dengan menghapus otomatis data cache lama setelah masa aktifnya habis.

---

## 3. Apa Saja yang Ada di Dalam Proyek Ini?
Proyek ini dibangun menggunakan Python (Flask) dengan pustaka redis-py sebagai jembatan koneksi ke container Docker.
* `app_redis.py`: Berisi 3 endpoint utama:
    1.  `POST /api/cache/ticket` -> Menyimpan data tiket sementara beserta pengaturan waktu kedaluwarsa (TTL) menggunakan perintah `SETEX`.
    2.  `GET /api/cache/ticket/<id>` -> Mengambil data cache dari Redis RAM (`GET`). Jika masa aktif habis, mengembalikan respon `cache_miss`.
    3.  `DELETE /api/cache/ticket/<id>` -> Menghapus data cache secara paksa sebelum waktunya habis menggunakan perintah `DEL`.
* Struktur Folder:
    ```text
    redis/
    ├── app_redis.py
    └── README.md
    ```

---

## 4. Cara Menjalankan & Menggunakan

### Prasyarat:
* Sudah menginstal Docker Desktop dan dalam keadaan aktif di Windows.
* Sudah menginstal Python 3.8+.

### Langkah-langkah Menjalankan:
1.  Nyalakan Container Redis di Docker:
    Buka CMD Windows Anda, lalu ketik perintah berikut:
    ```cmd
    docker run -d --name redis -p 6379:6379 redis
    ```
2.  Masuk ke folder tugas dan instal library Python:
    ```bash
    cd redis
    pip install flask redis
    ```
3.  Jalankan aplikasi Python Flask:
    ```bash
    python app_redis.py
    ```
    *(Aplikasi Anda sekarang aktif di URL `http://localhost:5001`)*

---

## 5. Dokumentasi Output Pengujian (Request & Response)

Lakukan pengujian API menggunakan Thunder Client.

### A. Menyimpan Cache dengan Expire Time (POST)
Endpoint ini mensimulasikan penyimpanan data tiket ke Redis dengan masa aktif 30 detik.
* Method: `POST`
* URL: `http://localhost:5001/api/cache/ticket`
* Request Body (JSON):
    ```json
    {
      "ticket_id": "TKT-001",
      "details": "Tiket Kapal Sirandah Express rute Padang -> Pulau Pagang. Kelas: VIP",
      "expire": 30
    }
    ```
* Output Response (JSON - 201 Created):
    ```json
    {
      "expires_in": "30 detik",
      "key_saved": "ticket:cache:TKT-001",
      "message": "Data tiket 'TKT-001' berhasil disimpan di Redis Cache (Docker)!",
      "status": "success"
    }
    ```

### B. Membaca Cache Sebelum Expired (GET - Cache Hit)
Panggil data segera dalam kurun waktu kurang dari 30 detik.
* Method: `GET`
* URL: `http://localhost:5001/api/cache/ticket/TKT-001`
* Output Response (JSON - 200 OK):
    ```json
    {
      "data": "Tiket Kapal Sirandah Express rute Padang -> Pulau Pagang. Kelas: VIP",
      "status": "cache_hit",
      "ticket_id": "TKT-001"
    }
    ```

### C. Membaca Cache Setelah Expired (GET - Cache Miss)
Tunggu selama 35 detik hingga data kedaluwarsa dan terhapus otomatis dari RAM Docker Redis, lalu panggil kembali URL tadi.
* Method: `GET`
* URL: `http://localhost:5001/api/cache/ticket/TKT-001`
* Output Response (JSON - 404 Not Found):
    ```json
    {
      "message": "Data tiket dengan ID 'TKT-001' tidak ditemukan di cache (mungkin sudah expired/nil)",
      "status": "cache_miss"
    }
    ```

### D. Menghapus Cache Secara Manual (DELETE)
Menghapus data tiket dari cache sebelum batas waktu kedaluwarsanya selesai.
* Method: `DELETE`
* URL: `http://localhost:5001/api/cache/ticket/TKT-001`
* Output Response (JSON - 200 OK):
    ```json
    {
      "message": "Data cache untuk tiket ID 'TKT-001' berhasil dihapus secara manual!",
      "status": "success"
    }
    ```