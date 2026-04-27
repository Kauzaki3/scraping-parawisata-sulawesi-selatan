import pandas as pd
import glob
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import SVC
import os

print("=== TAHAP 1: MEMBANGUN OTAK AI SECARA MANDIRI ===")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 1. Membuat Data Latih Bawaan (Pengganti file JSON yang hilang)
# Ini adalah "buku pelajaran" mini agar SVM tahu arti kata positif dan negatif
data_latih = {
    'text': [
        # POSITIF
        'tempatnya sangat bagus indah sekali', 'bersih nyaman dan fasilitas lengkap', 
        'pemandangan luar biasa menakjubkan', 'sangat direkomendasikan untuk liburan',
        'stafnya ramah harga tiket murah', 'sunset yang cantik sempurna',
        'udara sejuk asri bikin betah', 'pengalaman luar biasa menyenangkan',
        # NEGATIF
        'tempat kotor banyak sampah berserakan', 'pelayanan sangat buruk mengecewakan',
        'jalan menuju kesana rusak parah', 'tiket terlalu mahal tidak sepadan',
        'bau busuk jorok tidak terawat', 'macet panjang bikin emosi',
        'fasilitas rusak toilet mampet', 'sangat menyesal datang kesini',
        # NETRAL
        'biasa saja tidak ada yang istimewa', 'standar seperti tempat wisata pada umumnya',
        'lumayan untuk jalan sore santai', 'cukup oke tidak terlalu buruk',
        'kunjungan yang biasa saja', 'ya lumayan lah buat foto foto'
    ],
    'label': [
        'positive', 'positive', 'positive', 'positive', 'positive', 'positive', 'positive', 'positive',
        'negative', 'negative', 'negative', 'negative', 'negative', 'negative', 'negative', 'negative',
        'neutral', 'neutral', 'neutral', 'neutral', 'neutral', 'neutral'
    ]
}

df_train = pd.DataFrame(data_latih)
print("Data latih bawaan berhasil dimuat!")

# 2. Ekstraksi & Pelatihan Model SVM
print("Sedang melatih model SVM...")
vectorizer = TfidfVectorizer()
X_train = vectorizer.fit_transform(df_train['text'])
y_train = df_train['label']

svm_model = SVC(kernel='linear')
svm_model.fit(X_train, y_train)
print("✅ Otak AI siap digunakan!\n")

print("=== TAHAP 2: MENEBAK SENTIMEN DATA SCRAPING ===")

# 3. Mencari File CSV Ulasan Bersih
csv_clean_files = glob.glob(os.path.join(BASE_DIR, '**', 'dataset_sulsel_cleaned.csv'), recursive=True)
if not csv_clean_files:
     print("❌ ERROR: File 'dataset_sulsel_cleaned.csv' tidak ditemukan.")
     exit()

clean_file = csv_clean_files[0]
df_clean = pd.read_csv(clean_file)
df_clean['clean_text'] = df_clean['clean_text'].fillna('')

print(f"Mesin sedang menebak sentimen untuk {len(df_clean)} ulasan...")
X_pred = vectorizer.transform(df_clean['clean_text'])
df_clean['prediksi_sentimen'] = svm_model.predict(X_pred)

def hitung_positif(x):
    return (x.str.lower() == 'positive').mean() * 100

df_agregat = df_clean.groupby('kabupaten_kota').agg(
    total_ulasan_online=('prediksi_sentimen', 'count'),
    skor_sentimen_positif=('prediksi_sentimen', hitung_positif)
).reset_index()

print("=== TAHAP 3: PENGGABUNGAN DATA BPS ===")

# 4. Mencari Data Popularitas BPS (File 07)
bps_files = glob.glob(os.path.join(BASE_DIR, '**', '07_wisnus_kabupaten_tujuan.csv'), recursive=True)
if not bps_files:
     print("❌ ERROR: File BPS '07_wisnus_kabupaten_tujuan.csv' tidak ditemukan.")
     exit()

bps_file = bps_files[0]
df_bps = pd.read_csv(bps_file)

df_bps['kabupaten_kota'] = df_bps['kabupaten_kota'].str.title().str.strip()
df_agregat['kabupaten_kota'] = df_agregat['kabupaten_kota'].str.title().str.strip()

print("Menggabungkan data BPS dengan sentimen...")
df_master = pd.merge(df_bps, df_agregat, on='kabupaten_kota', how='left')

df_master['total_ulasan_online'] = df_master['total_ulasan_online'].fillna(0)
df_master['skor_sentimen_positif'] = df_master['skor_sentimen_positif'].fillna(50.00)

# 5. Menyimpan Hasil Akhir
output_file = os.path.join(BASE_DIR, 'master_dashboard_data.csv')
df_master.to_csv(output_file, index=False)
print(f"\n🚀 SUKSES BESAR! File 'master_dashboard_data.csv' telah berhasil dibuat.")