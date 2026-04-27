import pandas as pd
import re
import os

def clean_text(text):
    """Membersihkan teks dari emoji, karakter aneh, dan merapikan spasi."""
    if pd.isna(text):
        return ""
    text = str(text).lower()
    text = text.replace('\n', ' ').replace('\t', ' ')
    # Regex untuk menyisakan huruf, angka, dan tanda baca dasar
    text = re.sub(r'[^a-z0-9\s.,!?\-]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def process_tourism_data(input_file):
    if not os.path.exists(input_file):
        print(f"Error: File '{input_file}' tidak ditemukan.")
        return

    print(f"--- Memulai Preprocessing: {input_file} ---")
    try:
        df = pd.read_csv(input_file)
    except Exception as e:
        print(f"Gagal membaca file: {e}")
        return
    
    # 1. Hapus ulasan kosong
    initial_count = len(df)
    df = df.dropna(subset=['review_text']).copy()
    print(f"Mengahapus {initial_count - len(df)} ulasan kosong.")

    # 2. Bersihkan Teks
    print("Membersihkan teks dari emoji dan karakter aneh...")
    df['clean_text'] = df['review_text'].apply(clean_text)

    # 3. Mapping Kabupaten/Kota — format mengikuti BPS
    # (07_wisnus_kabupaten_tujuan.csv) untuk konsistensi join data dashboard.
    # Sumber: section komentar di scraper_pariwisata.py + query Google Maps.
    mapping = {
        # Kota Makassar
        'Pantai Losari': 'Makassar',
        'Benteng Rotterdam': 'Makassar',
        'Masjid Kubah 99': 'Makassar',
        'Masjid 99 Kubah': 'Makassar',
        'Pulau Samalona': 'Makassar',
        'Pulau Kodingareng Keke': 'Makassar',
        'Pulau Lanjukang': 'Makassar',
        'Pulau Langkai': 'Makassar',
        'Pantai Akkarena': 'Makassar',
        'Pantai Layar Putih': 'Makassar',
        'Ekowisata Lantebung': 'Makassar',
        'Museum Kota Makassar': 'Makassar',
        'Bugis Waterpark': 'Makassar',

        # Gowa (Benteng Somba Opu administratif di Gowa walau scraper grup di Makassar)
        'Benteng Somba Opu': 'Gowa',
        'Malino Highlands': 'Gowa',
        'Hutan Pinus Malino': 'Gowa',
        'Air Terjun Takapala': 'Gowa',
        'Lembah Ramma': 'Gowa',
        'Lembanna': 'Gowa',
        'Bendungan Bili-Bili': 'Gowa',
        'Museum Balla Lompoa': 'Gowa',
        'Lembah Biru': 'Gowa',
        'Malino': 'Gowa',  # alias lama

        # Takalar
        'Pantai Galesong': 'Takalar',
        'Pantai Topejawa': 'Takalar',
        'Pulau Sanrobengi': 'Takalar',

        # Maros
        'Rammang-Rammang': 'Maros',
        'Bantimurung': 'Maros',
        'Leang-Leang': 'Maros',
        'Helena Sky Bridge': 'Maros',

        # Pangkep
        'Leang Lonrong': 'Pangkep',
        'Pulau Kapoposang': 'Pangkep',
        'Pulau Cangke': 'Pangkep',
        'Pulau Satando': 'Pangkep',
        'Pulau Saugi': 'Pangkep',
        'Pulau Camba-Cambang': 'Pangkep',
        'Gua Kalibbong Alloa': 'Pangkep',
        'Hutan Pinus Batulappa': 'Pangkep',

        # Toraja Utara
        "Ke'te Kesu": 'Toraja Utara',
        'Kete Kesu': 'Toraja Utara',
        'Londa': 'Toraja Utara',
        'Lolai Negeri di Atas Awan': 'Toraja Utara',
        'Batutumonga': 'Toraja Utara',
        'Bori Kalimbuang': 'Toraja Utara',

        # Tana Toraja
        'Buntu Burake': 'Tana Toraja',
        'Patung Yesus Buntu Burake': 'Tana Toraja',
        'Ollon': 'Tana Toraja',
        'Tilanga': 'Tana Toraja',
        'Kambira': 'Tana Toraja',
        'Agrowisata Pango-Pango': 'Tana Toraja',
        'Makam Suaya': 'Tana Toraja',
        'Sarira Puncak': 'Tana Toraja',
        'Lemo': 'Tana Toraja',

        # Bulukumba
        'Pantai Bira': 'Bulukumba',
        'Tanjung Bira': 'Bulukumba',
        'Titik Nol Bulukumba': 'Bulukumba',
        'Titik Nol Sulawesi': 'Bulukumba',
        'Apparalang': 'Bulukumba',
        'Pantai Apparalang': 'Bulukumba',
        'Pantai Bara': 'Bulukumba',
        'Pulau Liukang Loe': 'Bulukumba',
        'Tanah Beru': 'Bulukumba',
        'Pantai Mandala Ria': 'Bulukumba',
        'Pantai Samboang': 'Bulukumba',
        'Kawasan Ammatoa Kajang': 'Bulukumba',

        # Kep. Selayar (TN Taka Bonerate masuk Selayar)
        'TN Taka Bonerate': 'Kep. Selayar',
        'Pulau Tinabo': 'Kep. Selayar',
        'Pantai Liang Kareta': 'Kep. Selayar',
        'Pantai Pinang': 'Kep. Selayar',
        'Pantai Punagaan': 'Kep. Selayar',
        'Pulau Bahuluang': 'Kep. Selayar',
        'Pulau Gusung Selayar': 'Kep. Selayar',
        'Gua Balira': 'Kep. Selayar',

        # Bone
        'Gua Mampu': 'Bone',
        'Tanjung Pallette': 'Bone',
        'Pantai Tete': 'Bone',
        'Air Terjun Temmende': 'Bone',

        # Soppeng
        'Permandian Lejja': 'Soppeng',
        'Permandian Citta': 'Soppeng',

        # Wajo
        'Danau Tempe': 'Wajo',
        'Rumah Terapung Tempe': 'Wajo',

        # Sinjai
        'Mangrove Tongke-Tongke': 'Sinjai',
        'Pulau Larearea': 'Sinjai',
        'Pulau Sembilan Sinjai': 'Sinjai',

        # Sidrap
        'Puncak Bila': 'Sidrap',
        'PLTB Sidrap': 'Sidrap',

        # Pinrang
        'Pantai Lowita': 'Pinrang',
        'Pantai Ammani': 'Pinrang',
        'Pemandian Sulili': 'Pinrang',

        # Parepare
        'Hutan Kota Jompie': 'Parepare',
        'Pantai Paputo': 'Parepare',

        # Barru
        'Celebes Canyon': 'Barru',
        'Lappa Laona': 'Barru',
        'Pulau Dutungan': 'Barru',
        'Pulau Pannikiang': 'Barru',
        'Air Terjun Waesae': 'Barru',

        # Enrekang
        'Buntu Kabobong': 'Enrekang',
        'Dante Pine': 'Enrekang',
        'Buttu Macca': 'Enrekang',

        # Palopo
        'Pantai Labombo': 'Palopo',
        'Air Terjun Latuppa': 'Palopo',
        'Pulau Libukang': 'Palopo',

        # Luwu
        'Permandian Batupapan': 'Luwu',

        # Luwu Timur (termasuk Sorowako)
        'Danau Matano': 'Luwu Timur',
        'Danau Towuti': 'Luwu Timur',
        'Air Terjun Mata Buntu': 'Luwu Timur',
        'Pantai Ide': 'Luwu Timur',
        'Pulau Bulupoloe': 'Luwu Timur',

        # Luwu Utara
        'Permandian Tamboke': 'Luwu Utara',
        'Sungai Meli': 'Luwu Utara',

        # Jeneponto
        "Air Terjun Tama'lulua": 'Jeneponto',
        'Batu Siping': 'Jeneponto',
        'Lembah Rumbia': 'Jeneponto',

        # Bantaeng
        'Hutan Pinus Rombeng': 'Bantaeng',
        'Pantai Marina': 'Bantaeng',
        'Air Terjun Bissappu': 'Bantaeng',
        'Butta Toa': 'Bantaeng',
    }

    print("Memetakan lokasi ke Kabupaten/Kota...")
    df['kabupaten_kota'] = df['location_name'].map(mapping).fillna('Lainnya/Belum Dipetakan')

    # 4. Re-order kolom
    cols = ['user_id', 'location_name', 'kabupaten_kota', 'location_category', 
            'rating', 'review_date', 'review_text', 'clean_text']
    # Filter kolom yang benar-benar ada saja untuk menghindari error
    existing_cols = [c for c in cols if c in df.columns]
    df = df[existing_cols]

    # 5. Simpan Hasil
    output_name = 'dataset_sulsel_cleaned.csv'
    df.to_csv(output_name, index=False)
    print(f"Selesai! File bersih disimpan sebagai: {output_name}")

if __name__ == "__main__":
    process_tourism_data('dataset_sulsel_final.csv')
