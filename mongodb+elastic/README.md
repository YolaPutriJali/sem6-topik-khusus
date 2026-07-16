# Implementasi Sinkronisasi Data Transaksional & Pencarian Cepat dengan MongoDB & Elasticsearch

## 1. Penjelasan Teknologi (Apa itu MongoDB & Elasticsearch?)

### Apa itu MongoDB?
MongoDB adalah database NoSQL berbasis dokumen (Document-Oriented Store) yang menyimpan data dalam format BSON (Binary JSON) yang fleksibel. Tidak seperti database relasional (SQL) yang kaku dengan tabel dan baris, MongoDB memungkinkan data dengan struktur dinamis disimpan secara efisien. 

Dalam arsitektur aplikasi backend, MongoDB bertindak sebagai Primary Database (Source of Truth). Semua data transaksional yang bersifat krusial—seperti manifes penumpang, data master tiket, dan detail inventaris kapal—wajib disimpan secara permanen di sini untuk menjamin persistensi data yang aman dan konsisten.

### Apa itu Elasticsearch?
Elasticsearch adalah mesin pencari dan analisis data (Search Engine) terdistribusi berskala enterprise yang dibangun di atas Apache Lucene. Elasticsearch bekerja menggunakan konsep Inverted Index (indeks terbalik), yang dirancang khusus untuk melakukan pencarian teks lengkap (Full-Text Search) dengan kecepatan luar biasa tinggi (satuan milidetik).

Dalam sistem modern, Elasticsearch digunakan sebagai Search Optimizer. Semua kueri pencarian bebas yang diketik oleh pengguna di kolom pencarian aplikasi akan diarahkan ke Elasticsearch, bukan ke database utama, guna menghindari bottleneck performa.

---

## 2. Tujuan Penerapan Pola "Dual-Write" pada Sistem Tiket Kapal
Pada sistem pemesanan tiket kapal penyeberangan dan paket wisata pulau, kolaborasi MongoDB dan Elasticsearch melalui mekanisme Dual-Write bertujuan untuk:
1.  Pemisahan Tanggung Jawab (Separation of Concerns): MongoDB menangani operasi tulis dan penyimpanan data transaksional utama yang membutuhkan konsistensi tinggi. Sementara Elasticsearch menangani komputasi berat untuk kueri pencarian teks yang kompleks dari pengguna.
2.  Pencarian Pintar & Toleransi Typo (Fuzzy Search): Elasticsearch memungkinkan sistem mencari kata kunci di banyak kolom sekaligus secara fleksibel. Fitur Fuzziness mendeteksi kesalahan ketik dari wisatawan secara otomatis (misalnya, mencari `"Pasumpan"` tetap dapat memunculkan `"Pulau Pasumpahan"`).
3.  Skalabilitas Performa: Melakukan pencarian teks menggunakan kueri `regex` atau `LIKE` langsung pada database transaksional biasa akan memakan beban CPU yang tinggi saat data menyentuh jutaan baris. Elasticsearch menyelesaikan masalah performa tersebut dengan mengindeks data terlebih dahulu.

---

## 3. Apa Saja yang Ada di Dalam Proyek Ini?
Proyek ini dibangun menggunakan framework Python (Flask) dengan pustaka `pymongo` untuk komunikasi ke MongoDB, serta `elasticsearch` (versi 8.x client) untuk indexing dan kueri ke mesin pencari.
* `app_main.py`: Berisi 2 endpoint utama:
    1.  `POST /api/tickets` -> Menyimpan data tiket baru secara permanen ke MongoDB, lalu langsung menyalin data tersebut ke dalam index Elasticsearch dengan ID yang sama (Dual-Write Synchronous).
    2.  `GET /api/tickets/search?q=<keyword>` -> Melakukan pencarian cepat berbasis teks menggunakan DSL Query Elasticsearch dengan toleransi salah ketik (Fuzzy Match).
* Struktur Folder:
    ```text
    tugas-mongodb-elastic/
    ├── app_main.py
    └── README.md
    ```

---

## 4. Cara Menjalankan & Menggunakan

### Prasyarat:
* Database MongoDB Server lokal telah terinstal dan aktif di port `27017`.
* Server Elasticsearch lokal telah diekstrak dan aktif di port `9200` (melalui file `elasticsearch.bat`).
* Sudah menginstal Python 3.8+.

### Langkah-langkah Menjalankan:
1.  Buka terminal atau Command Prompt (CMD) di dalam folder proyek Anda:
    ```bash
    cd mongodb+elastic
    ```
2.  Instal pustaka driver Python yang diperlukan (Pastikan menggunakan client library versi 8 untuk menjamin kompatibilitas):
    ```bash
    pip install flask pymongo "elasticsearch>=8.0.0,<9.0.0"
    ```
3.  Jalankan aplikasi Python Flask:
    ```bash
    python app_main.py
    ```
    *(Aplikasi Anda sekarang aktif di URL `http://localhost:5000`)*

---

## 5. Dokumentasi Output Pengujian (Request & Response via Thunder Client)

### A. Menyimpan Data Tiket Baru (POST - Dual Write Action)
Endpoint ini menguji penyimpanan data ke MongoDB sekaligus melakukan indexing otomatis ke Elasticsearch.
* Method: `POST`
* URL: `http://localhost:5000/api/tickets`
* Request Body (JSON):
    ```json
    {
      "destination": "Pulau Pagang & Pasumpahan",
      "shipName": "Sirandah Express Speedboat",
      "price": 150000,
      "departureTime": "08:00 WIB",
      "description": "Paket tour satu hari penuh keliling Pulau Pagang dan Pasumpahan dengan fasilitas pelampung dan alat snorkeling."
    }
    ```
* Output Response (JSON - 201 Created):
    ```json
    {
      "data": {
        "_id": "66fb9e90a5d4f2019c627f31",
        "departureTime": "08:00 WIB",
        "description": "Paket tour satu hari penuh keliling Pulau Pagang dan Pasumpahan dengan fasilitas pelampung dan alat snorkeling.",
        "destination": "Pulau Pagang & Pasumpahan",
        "price": 150000,
        "shipName": "Sirandah Express Speedboat"
      },
      "message": "Data tiket sukses disimpan di MongoDB dan disalin ke Elasticsearch!",
      "status": "success"
    }
    ```

### B. Pencarian Kata Kunci Tiket (GET - Elasticsearch Query)
Endpoint ini menguji performa mesin pencari Elasticsearch dalam menemukan dokumen berdasarkan kata kunci teks bebas.
* Method: `GET`
* URL: `http://localhost:5000/api/tickets/search?q=Sirandah`
* Output Response (JSON - 200 OK):
    ```json
    {
      "results": [
        {
          "id": "66fb9e90a5d4f2019c627f31",
          "departureTime": "08:00 WIB",
          "description": "Paket tour satu hari penuh keliling Pulau Pagang dan Pasumpahan dengan fasilitas pelampung dan alat snorkeling.",
          "destination": "Pulau Pagang & Pasumpahan",
          "price": 150000,
          "shipName": "Sirandah Express Speedboat"
        }
      ],
      "search_engine": "Elasticsearch Engine",
      "status": "success",
      "total_found": 1
    }
    ```