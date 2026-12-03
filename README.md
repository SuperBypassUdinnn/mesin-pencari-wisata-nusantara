# Mesin Pencari Wisata Nusantara

**Indonesian Tourism Vertical Search Engine**

[Bahasa Indonesia](#bahasa-indonesia) | [English](#english)

---

<a id="bahasa-indonesia"></a>

## Bahasa Indonesia

Mesin pencari vertikal untuk menemukan artikel dan ulasan destinasi wisata di Indonesia. Sistem membandingkan tiga pendekatan penelusuran informasi, yaitu **Okapi BM25**, **Language Model (LM) Dirichlet**, dan **Lucene StandardAnalyzer sebagai baseline**.

Proyek ini dikembangkan untuk mata kuliah **Praktikum Penelusuran Informasi** di **FMIPA, Universitas Syiah Kuala (USK)**.

* **Kelompok:** 10
* **Kategori:** 9 — Artikel Wisata Nusantara (Travel Blogs & Indonesian Tourism Portals)

---

### 1. Anggota Kelompok

| No. | Nama Anggota | NPM | Tanggung Jawab |
| :--- | :--- | :--- | :--- |
| 1 | Thahira Riska | 2308107010024 | Frontend dan antarmuka pencarian |
| 2 | Fadhlurrahman Alaudin | 2408107010053 | Backend, preprocessing, indexing, dan model retrieval |
| 3 | M.Anis Fathin | 2408107010045 | Crawling, pengumpulan data, dan deduplikasi |
| 4 | Teuku Fikram Al-Syahbanna | 2408107010044 | Evaluasi sistem, pengujian, dan laporan |

---

### 2. Deskripsi Proyek

Mesin Pencari Wisata Nusantara merupakan aplikasi pencarian yang berfokus pada artikel wisata Indonesia. Pengguna dapat memasukkan kata kunci, kemudian sistem menampilkan dokumen yang paling relevan berdasarkan model pencarian yang dipilih.

Fitur utama:

* Pencarian artikel wisata berdasarkan kata kunci.
* Perbandingan hasil pencarian BM25, LM Dirichlet, dan baseline.
* Preprocessing teks bahasa Indonesia menggunakan PySastrawi.
* Perluasan query menggunakan kamus sinonim wisata.
* Relevance feedback menggunakan algoritma Rocchio.
* Antarmuka web untuk melihat hasil pencarian dan perbandingan model.
* Evaluasi hasil pencarian menggunakan metrik seperti Precision@10, Recall, F1, dan MAP.

#### Teknologi yang digunakan

| Bagian | Teknologi |
| :--- | :--- |
| Frontend | React 18, Vite, Tailwind CSS |
| Visualisasi | Recharts, Lucide Icons |
| Backend API | Python 3.11, FastAPI, Uvicorn |
| Text preprocessing | PySastrawi |
| Search engine | Elasticsearch 8.13.x |
| Information Retrieval library | Apache Lucene (digunakan oleh Elasticsearch) |
| HTTP client Elasticsearch | `elasticsearch-py` |
| Container | Docker dan Docker Compose |

**Catatan PyLucene dan Elasticsearch:** proyek ini menggunakan **Elasticsearch**, yang di dalamnya memakai Apache Lucene sebagai mesin indexing dan retrieval. Karena itu, PyLucene tidak perlu diinstal untuk menjalankan konfigurasi proyek ini. PyLucene merupakan binding Python untuk Apache Lucene dan merupakan pendekatan integrasi yang berbeda.

---

### 3. Dependencies dan Persyaratan Sistem

Pastikan perangkat telah memiliki:

* Python **3.11 atau lebih baru**.
* Docker Desktop dan Docker Compose.
* Node.js **18 atau lebih baru** serta npm.
* Git (jika mengambil proyek dari GitHub).

Library Python utama yang digunakan:

* `fastapi` — membuat REST API.
* `uvicorn` — menjalankan server backend.
* `elasticsearch` — menghubungkan Python dengan Elasticsearch.
* `PySastrawi` — stemming bahasa Indonesia.
* `pydantic` — validasi data API.

Daftar dependency lengkap backend berada di `requirements.txt`. Dependency frontend dikelola melalui `frontend/package.json` dan `frontend/package-lock.json`.

---

### 4. Instalasi dan Menjalankan Elasticsearch

#### 4.1 Menjalankan Elasticsearch dengan Docker

Pastikan Docker Desktop sudah berjalan. Dari direktori utama proyek, jalankan:

```bash
docker compose up -d elasticsearch
```

Periksa apakah container aktif:

```bash
docker compose ps
```

Periksa status Elasticsearch:

```bash
curl http://localhost:9200/_cluster/health
```

Jika menggunakan PowerShell Windows, perintah berikut juga dapat digunakan:

```powershell
Invoke-RestMethod http://localhost:9200/_cluster/health
```

Elasticsearch secara default diakses melalui:

```text
http://localhost:9200
```

> Elasticsearch dijalankan melalui Docker Compose agar versi dan konfigurasinya konsisten. Tidak perlu menginstal Elasticsearch secara manual apabila menggunakan konfigurasi Docker proyek ini.

---

### 5. Instalasi dan Menjalankan Backend

Jalankan perintah berikut dari direktori utama repository.

#### Windows PowerShell

```powershell
# Membuat virtual environment
py -3.11 -m venv .venv

# Mengaktifkan virtual environment
.\.venv\Scripts\Activate.ps1

# Menginstal dependency Python
python -m pip install --upgrade pip
pip install -r requirements.txt

# Memasukkan corpus awal ke Elasticsearch dan membuat index
python -m backend.app.engine.seed

# Menjalankan backend API
uvicorn backend.app.main:app --reload --port 8000
```

Jika PowerShell menolak aktivasi virtual environment, jalankan perintah berikut pada terminal yang sama:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

#### Linux / macOS

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m backend.app.engine.seed
uvicorn backend.app.main:app --reload --port 8000
```

Setelah backend berjalan, endpoint berikut dapat dibuka:

* Dokumentasi API: http://localhost:8000/docs
* Health check: http://localhost:8000/api/health

---

### 6. Menjalankan Frontend

Buka terminal baru, kemudian jalankan dari direktori utama proyek:

```bash
cd frontend
npm install
npm run dev
```

Vite akan menampilkan alamat lokal pada terminal. Umumnya aplikasi dapat dibuka melalui:

```text
http://localhost:3000
```

Gunakan alamat yang benar-benar ditampilkan oleh Vite jika port tersebut berubah.

---

### 7. Menjalankan Seluruh Aplikasi dengan Docker Compose

Jika konfigurasi `docker-compose.yml` menyediakan service frontend, backend, dan Elasticsearch, seluruh aplikasi dapat dijalankan dari direktori utama:

```bash
docker compose up --build
```

Untuk menjalankannya di latar belakang:

```bash
docker compose up -d --build
```

Periksa status service:

```bash
docker compose ps
```

Untuk menghentikan service:

```bash
docker compose down
```

Untuk melihat log:

```bash
docker compose logs -f
```

---

### 8. Cara Menggunakan Search Engine

1. Pastikan Elasticsearch sudah aktif.
2. Pastikan data corpus sudah dimasukkan ke Elasticsearch dengan menjalankan proses seed.
3. Jalankan backend FastAPI pada port `8000`.
4. Jalankan frontend melalui Vite atau jalankan seluruh service menggunakan Docker Compose.
5. Buka alamat frontend di browser.
6. Masukkan kata kunci wisata pada kolom pencarian.
7. Pilih model pencarian atau mode perbandingan yang tersedia.
8. Periksa daftar dokumen, skor relevansi, dan cuplikan teks hasil pencarian.

---

### 9. Contoh Query dan Hasil Pencarian

Berikut contoh query dan contoh dokumen teratas yang tercantum dalam demonstrasi proyek.

| Query | Kategori | Hasil teratas BM25 | Hasil teratas LM Dirichlet |
| :--- | :--- | :--- | :--- |
| `curug bogor alami` | Wisata alam | Pesona Keindahan Curug Leuwi Hejo Bogor | Sensasi Sejuk Tujuh Tingkat Air Terjun Curug Cilember Bogor |
| `pantai pasir putih bali` | Wisata bahari | Eksotisme Pasir Putih Pantai Kuta Bali | Romantisme Senja dan Mistisisme Pantai Parangtritis Jogja |
| `candi peninggalan mataram kuno` | Wisata budaya | Kemegahan Candi Borobudur Warisan Mataram Kuno di Magelang | Situs Sejarah Candi Gedong Songo di Lereng Gunung Ungaran |
| `snorkeling terumbu karang` | Wisata bahari | Surga Bawah Laut dan Snorkeling di Kepulauan Raja Ampat | Berenang Bersama Ubur-ubur Tanpa Sengat di Pulau Kakaban Derawan |
| `kawah belerang danau toska` | Wisata alam | Pesona Api Biru dan Danau Kawah Ijen Banyuwangi | Pesona Kawah Ratu dan Gunung Tangkuban Parahu Bandung |

**Catatan:** tabel di atas merupakan contoh hasil demonstrasi yang didokumentasikan pada proyek. Hasil aktual dapat berubah sesuai isi index, corpus, dan konfigurasi pencarian saat sistem dijalankan.

---

### 10. Crawling dan Pengolahan Dataset

Corpus artikel dikumpulkan dari beberapa portal wisata. Jika ingin menjalankan ulang proses pengumpulan data:

```bash
# Mengambil daftar URL artikel dari sitemap
python -m crawler.sitemap_harvester --per-source 300 250 200

# Melakukan crawling artikel
python -m crawler.run_crawler --per-source 300 250 200 --workers 3

# Memeriksa duplikasi dan menghasilkan corpus bersih
python scripts/check_duplicates.py
```

File data utama:

* `data/raw/` — data hasil crawling sebelum dibersihkan.
* `data/processed/` — data corpus yang telah diproses dan dideduplikasi.
* `data/ground_truth/` — query pengujian dan penilaian relevansi.

---

### 11. Pengujian

Menjalankan unit test:

```bash
pytest tests/ -v
```

Atau:

```bash
make test
```

Menjalankan pemeriksaan pipeline:

```bash
python scripts/verify_pipeline.py
```

Atau:

```bash
make verify
```

---

### 12. Struktur Repository

```text
mesin-pencari-wisata-nusantara/
├── backend/
│   └── app/
│       ├── engine/          # Preprocessing, indexing, search, dan model IR
│       ├── api/             # Endpoint dan schema FastAPI
│       └── main.py          # Entry point backend
├── crawler/                 # Sitemap harvester dan crawler artikel
├── data/
│   ├── raw/                 # Corpus mentah
│   ├── processed/           # Corpus hasil preprocessing
│   └── ground_truth/        # Query dan penilaian relevansi
├── docs/
│   ├── evidence/            # Bukti pengujian dan laporan deduplikasi
│   ├── report/              # Laporan proyek
│   └── slides/              # Materi presentasi
├── frontend/                # Aplikasi React dan Vite
├── scripts/                 # Script verifikasi dan utilitas
├── tests/                   # Unit test
├── docker-compose.yml       # Konfigurasi service Docker
├── requirements.txt         # Dependency Python
├── Makefile                 # Perintah otomasi
└── README.md                # Dokumentasi proyek
```

---

### 13. Lisensi dan Keterangan Akademik

Proyek ini dibuat untuk keperluan akademik pada mata kuliah **Praktikum Penelusuran Informasi 2025/2026**, FMIPA, Universitas Syiah Kuala. Konten artikel yang dikumpulkan melalui crawling tetap merupakan milik dan hak cipta masing-masing sumber publikasi.

---

<a id="english"></a>

## English

A vertical search engine for discovering Indonesian tourism articles and destination reviews. The system compares three information retrieval approaches: **Okapi BM25**, **Language Model (LM) Dirichlet**, and **Lucene StandardAnalyzer as the baseline**.

This project was developed for the **Information Retrieval Lab (Praktikum Penelusuran Informasi)** course at **FMIPA, Universitas Syiah Kuala (USK)**.

* **Group:** 10
* **Category:** 9 — Artikel Wisata Nusantara (Travel Blogs & Indonesian Tourism Portals)

---

### 1. Team Members

| No. | Member Name | Student ID (NPM) | Responsibilities |
| :--- | :--- | :--- | :--- |
| 1 | Thahira Riska | 2308107010024 | Frontend and search user interface |
| 2 | Fadhlurrahman Alaudin | 2408107010053 | Backend, preprocessing, indexing, and retrieval models |
| 3 | M.Anis Fathin | 2408107010045 | Crawling, data collection, and deduplication |
| 4 | Teuku Fikram Al-Syahbanna | 2408107010044 | System evaluation, testing, and report |

---

### 2. Project Description

Mesin Pencari Wisata Nusantara is a search application focused on Indonesian tourism articles. Users can enter keywords, and the system displays the most relevant documents based on the selected retrieval model.

Key features:

* Keyword-based search for Indonesian tourism articles.
* Comparison of search results across BM25, LM Dirichlet, and baseline.
* Indonesian text preprocessing using PySastrawi.
* Query expansion using a tourism synonym dictionary.
* Relevance feedback using the Rocchio algorithm.
* Web interface to inspect search results and compare retrieval models.
* Retrieval evaluation using metrics such as Precision@10, Recall, F1, and MAP.

#### Tech Stack

| Component | Technology |
| :--- | :--- |
| Frontend | React 18, Vite, Tailwind CSS |
| Visualization | Recharts, Lucide Icons |
| Backend API | Python 3.11, FastAPI, Uvicorn |
| Text preprocessing | PySastrawi |
| Search engine | Elasticsearch 8.13.x |
| Information Retrieval library | Apache Lucene (used by Elasticsearch) |
| Elasticsearch HTTP client | `elasticsearch-py` |
| Containerization | Docker and Docker Compose |

**Note on PyLucene and Elasticsearch:** this project uses **Elasticsearch**, which runs Apache Lucene internally as its indexing and retrieval engine. Therefore, PyLucene does not need to be installed to run this project configuration. PyLucene is a Python binding for Apache Lucene and represents a different integration approach.

---

### 3. Dependencies and System Requirements

Ensure the machine has:

* Python **3.11 or newer**.
* Docker Desktop and Docker Compose.
* Node.js **18 or newer** and npm.
* Git (if cloning the project from GitHub).

Core Python libraries used:

* `fastapi` — builds the REST API.
* `uvicorn` — runs the backend server.
* `elasticsearch` — connects Python to Elasticsearch.
* `PySastrawi` — Indonesian morphological stemming.
* `pydantic` — API data validation.

The complete backend dependency list is in `requirements.txt`. Frontend dependencies are managed through `frontend/package.json` and `frontend/package-lock.json`.

---

### 4. Installing and Running Elasticsearch

#### 4.1 Running Elasticsearch with Docker

Ensure Docker Desktop is running. From the project root directory, run:

```bash
docker compose up -d elasticsearch
```

Check whether the container is active:

```bash
docker compose ps
```

Check Elasticsearch health status:

```bash
curl http://localhost:9200/_cluster/health
```

On Windows PowerShell, you can also use:

```powershell
Invoke-RestMethod http://localhost:9200/_cluster/health
```

By default, Elasticsearch is accessible at:

```text
http://localhost:9200
```

> Elasticsearch is run via Docker Compose to keep its version and configuration consistent. Manual Elasticsearch installation is not required when using this project's Docker configuration.

---

### 5. Installing and Running the Backend

Run the following commands from the repository root directory.

#### Windows PowerShell

```powershell
# Create a virtual environment
py -3.11 -m venv .venv

# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# Install Python dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# Seed the initial corpus into Elasticsearch and create indexes
python -m backend.app.engine.seed

# Run the backend API
uvicorn backend.app.main:app --reload --port 8000
```

If PowerShell blocks virtual environment activation, run the following in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

#### Linux / macOS

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m backend.app.engine.seed
uvicorn backend.app.main:app --reload --port 8000
```

Once the backend is running, the following endpoints are available:

* API Documentation: http://localhost:8000/docs
* Health check: http://localhost:8000/api/health

---

### 6. Running the Frontend

Open a new terminal, then run from the project root directory:

```bash
cd frontend
npm install
npm run dev
```

Vite will display the local URL in the terminal. Typically, the application can be accessed at:

```text
http://localhost:3000
```

Use the exact address displayed by Vite if the port changes.

---

### 7. Running the Full Application with Docker Compose

If the `docker-compose.yml` configuration provides the frontend, backend, and Elasticsearch services, the entire application can be started from the root directory:

```bash
docker compose up --build
```

To run in the background:

```bash
docker compose up -d --build
```

Check service status:

```bash
docker compose ps
```

To stop services:

```bash
docker compose down
```

To view logs:

```bash
docker compose logs -f
```

---

### 8. How to Use the Search Engine

1. Ensure Elasticsearch is running.
2. Ensure the corpus data has been ingested into Elasticsearch by running the seed process.
3. Start the FastAPI backend on port `8000`.
4. Start the frontend via Vite or run all services using Docker Compose.
5. Open the frontend URL in a web browser.
6. Enter tourism keywords in the search bar.
7. Select a retrieval model or comparison mode.
8. Inspect the document list, relevance scores, and highlighted text snippets.

---

### 9. Sample Queries and Search Results

Below are sample queries and top documents recorded in the project demonstration.

| Query | Category | Top BM25 Result | Top LM Dirichlet Result |
| :--- | :--- | :--- | :--- |
| `curug bogor alami` | Nature tourism | Pesona Keindahan Curug Leuwi Hejo Bogor | Sensasi Sejuk Tujuh Tingkat Air Terjun Curug Cilember Bogor |
| `pantai pasir putih bali` | Marine tourism | Eksotisme Pasir Putih Pantai Kuta Bali | Romantisme Senja dan Mistisisme Pantai Parangtritis Jogja |
| `candi peninggalan mataram kuno` | Cultural tourism | Kemegahan Candi Borobudur Warisan Mataram Kuno di Magelang | Situs Sejarah Candi Gedong Songo di Lereng Gunung Ungaran |
| `snorkeling terumbu karang` | Marine tourism | Surga Bawah Laut dan Snorkeling di Kepulauan Raja Ampat | Berenang Bersama Ubur-ubur Tanpa Sengat di Pulau Kakaban Derawan |
| `kawah belerang danau toska` | Nature tourism | Pesona Api Biru dan Danau Kawah Ijen Banyuwangi | Pesona Kawah Ratu dan Gunung Tangkuban Parahu Bandung |

**Note:** the table above shows demonstration examples documented for the project. Actual results may vary depending on the index contents, corpus, and search configuration when the system is running.

---

### 10. Crawling and Dataset Processing

The article corpus is collected from multiple Indonesian tourism portals. To re-run the data collection pipeline:

```bash
# Harvest article URLs from sitemaps
python -m crawler.sitemap_harvester --per-source 300 250 200

# Crawl articles
python -m crawler.run_crawler --per-source 300 250 200 --workers 3

# Check duplicates and generate the clean corpus
python scripts/check_duplicates.py
```

Primary data directories:

* `data/raw/` — raw crawled data before cleaning.
* `data/processed/` — processed and deduplicated corpus data.
* `data/ground_truth/` — test queries and relevance judgments.

---

### 11. Testing

Run unit tests:

```bash
pytest tests/ -v
```

Or:

```bash
make test
```

Run the pipeline verification gate:

```bash
python scripts/verify_pipeline.py
```

Or:

```bash
make verify
```

---

### 12. Repository Structure

```text
mesin-pencari-wisata-nusantara/
├── backend/
│   └── app/
│       ├── engine/          # Preprocessing, indexing, search, and IR models
│       ├── api/             # FastAPI endpoints and schemas
│       └── main.py          # Backend entry point
├── crawler/                 # Sitemap harvester and article crawlers
├── data/
│   ├── raw/                 # Raw corpus
│   ├── processed/           # Preprocessed and deduplicated corpus
│   └── ground_truth/        # Test queries and relevance judgments
├── docs/
│   ├── evidence/            # Test evidence and deduplication report
│   ├── report/              # Project report
│   └── slides/              # Presentation slides
├── frontend/                # React and Vite application
├── scripts/                 # Verification and utility scripts
├── tests/                   # Unit tests
├── docker-compose.yml       # Docker service configuration
├── requirements.txt         # Python dependencies
├── Makefile                 # Automation commands
└── README.md                # Project documentation
```

---

### 13. License and Academic Notice

This project was created for academic purposes in the **Information Retrieval Lab (Praktikum Penelusuran Informasi) 2025/2026** course, FMIPA, Universitas Syiah Kuala. Article content collected through crawling remains the property and copyright of each respective publication source.
