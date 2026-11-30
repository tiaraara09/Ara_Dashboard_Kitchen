# NARA Kitchen — Dashboard Manajemen Restoran

Proyek akhir Visualisasi Data. Aplikasi dibuat dengan Python, Pandas, NumPy, Matplotlib, Seaborn, Plotly, dan Streamlit.

## Fitur
- 6 modul: Overview, Orders, Kitchen, Inventory, Sales & Reports, Food Cost & Profit.
- Dataset sintetis: 650 transaksi, 30 hari, 3 cabang, dan 7 tabel relasional.
- Filter tanggal, cabang, dan kategori.
- 6 KPI: revenue, total orders, average order, average preparation time, delayed orders, profit margin.
- Insight otomatis berbasis aturan bisnis.
- Visualisasi kualitatif, kuantitatif, dan geografis.

## Cara tercepat (Windows)
Klik dua kali **`jalankan.bat`**. File ini memasang semua library lalu membuka dashboard di `http://localhost:8501`. Biarkan jendela hitamnya tetap terbuka selama memakai dashboard.

## Persiapan
Disarankan Python 3.10 atau lebih baru.

### Windows (PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Membuat dataset
```bash
python src/data_generator.py
```
CSV akan tersimpan di `data/raw/`. Jika file belum ada, aplikasi juga membuat dataset otomatis saat pertama dijalankan.

## Menjalankan dashboard
```bash
python -m streamlit run app.py
```
Gunakan `python -m streamlit` (bukan hanya `streamlit`) agar tetap jalan walaupun folder Scripts Python tidak ada di PATH. Saat pertama kali, Streamlit mungkin meminta email — cukup tekan **Enter**.
Buka alamat lokal yang ditampilkan Streamlit, biasanya `http://localhost:8501`.

## Struktur folder
```text
nara_kitchen_dashboard/
├── app.py
├── jalankan.bat
├── requirements.txt
├── .streamlit/
│   └── config.toml
├── README.md
├── src/
│   └── data_generator.py
├── data/
│   ├── raw/
│   └── clean/
└── assets/
```

## Catatan akademik
Dataset adalah data sintetis. Jangan menyebut hasil simulasi sebagai data operasional restoran nyata. Sesuaikan nama, identitas brand, interpretasi, screenshot, hasil pengujian, dan laporan dengan hasil yang benar-benar kamu peroleh.
