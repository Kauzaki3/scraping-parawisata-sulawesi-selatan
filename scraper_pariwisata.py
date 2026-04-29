import os
import re
import csv
import time
import random
import argparse
import logging
import hashlib
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    StaleElementReferenceException,
    WebDriverException,
)

# Konfigurasi Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger("Scraper")

# -----------------------------------------------------------------------------
# 1.  KONFIGURASI DESTINASI (VERSI KOMPREHENSIF - 120+ LOKASI)
# -----------------------------------------------------------------------------
# Kategori: Budaya / Alam / Bahari / Sejarah / Religi / Hiburan
DESTINATIONS: List[Dict[str, str]] = [
    # --- MAKASSAR (Urban & Maritim) ---
    {"name": "Pantai Losari", "query": "https://www.google.com/maps?cid=14435850406001007883", "category": "Bahari"},
    {"name": "Benteng Rotterdam", "query": "Fort Rotterdam Makassar", "category": "Sejarah"},
    {"name": "Masjid Kubah 99", "query": "Masjid 99 Kubah Asmaul Husna Makassar", "category": "Religi"},
    {"name": "Pulau Samalona", "query": "Pulau Samalona Makassar", "category": "Bahari"},
    {"name": "Pulau Kodingareng Keke", "query": "Pulau Kodingareng Keke", "category": "Bahari"},
    {"name": "Pulau Lanjukang", "query": "Pulau Lanjukang Makassar", "category": "Bahari"},
    {"name": "Pulau Langkai", "query": "Pulau Langkai Makassar", "category": "Bahari"},
    {"name": "Pantai Akkarena", "query": "Pantai Akkarena Makassar", "category": "Bahari"},
    {"name": "Pantai Layar Putih", "query": "Pantai Layar Putih Makassar", "category": "Bahari"},
    {"name": "Ekowisata Lantebung", "query": "Mangrove Lantebung Makassar", "category": "Alam"},
    {"name": "Benteng Somba Opu", "query": "Benteng Somba Opu Makassar", "category": "Sejarah"},
    {"name": "Museum Kota Makassar", "query": "Museum Kota Makassar", "category": "Sejarah"},
    {"name": "Bugis Waterpark", "query": "Bugis Waterpark Makassar", "category": "Hiburan"},
    {"name": "Makam Pangeran Diponegoro", "query": "Makam Pangeran Diponegoro Makassar", "category": "Sejarah"},
    {"name": "Pantai Tanjung Bayang", "query": "Pantai Tanjung Bayang Makassar", "category": "Bahari"},
    {"name": "Pulau Lae-Lae", "query": "Pulau Lae-Lae Makassar", "category": "Bahari"},
    {"name": "Desa Wisata Lakkang", "query": "Desa Wisata Lakkang Makassar", "category": "Budaya"},

    # --- GOWA & TAKALAR ---
    {"name": "Malino Highlands", "query": "Malino Highlands Gowa", "category": "Alam"},
    {"name": "Hutan Pinus Malino", "query": "Hutan Pinus Malino Gowa", "category": "Alam"},
    {"name": "Air Terjun Takapala", "query": "Air Terjun Takapala Gowa", "category": "Alam"},
    {"name": "Lembah Ramma", "query": "Lembah Ramma Gowa", "category": "Alam"},
    {"name": "Lembanna", "query": "Hutan Pinus Lembanna Gowa", "category": "Alam"},
    {"name": "Bendungan Bili-Bili", "query": "Bendungan Bili-Bili Gowa", "category": "Alam"},
    {"name": "Museum Balla Lompoa", "query": "Museum Balla Lompoa Gowa", "category": "Sejarah"},
    {"name": "Lembah Biru", "query": "Lembah Biru Gowa", "category": "Alam"},
    {"name": "Pantai Galesong", "query": "Wisata Pantai Galesong Takalar", "category": "Bahari"},
    {"name": "Pantai Topejawa", "query": "Pantai Topejawa Takalar", "category": "Bahari"},
    {"name": "Pulau Sanrobengi", "query": "Pulau Sanrobengi Takalar", "category": "Bahari"},
    {"name": "Gunung Bawakaraeng", "query": "Gunung Bawakaraeng Gowa", "category": "Alam"},
    {"name": "Gunung Lompobattang", "query": "Gunung Lompobattang Gowa", "category": "Alam"},
    {"name": "Bulu Baria", "query": "Bulu Baria Gowa", "category": "Alam"},
    {"name": "Bulu Maccini", "query": "Bulu Maccini Gowa", "category": "Alam"},
    {"name": "Bulu Batila", "query": "Bulu Batila Gowa", "category": "Alam"},
    {"name": "Puncak Tinambung", "query": "Puncak Tinambung Gowa", "category": "Alam"},
    {"name": "Bulu Jene", "query": "Bulu Jene Gowa", "category": "Alam"},
    {"name": "Air Terjun Ketemu Jodoh", "query": "Air Terjun Ketemu Jodoh Gowa", "category": "Alam"},
    {"name": "Danau Mawang", "query": "Danau Mawang Gowa", "category": "Alam"},
    {"name": "Bendungan Kampili", "query": "Bendungan Kampili Gowa", "category": "Alam"},
    {"name": "Makam Sultan Hasanuddin", "query": "Makam Sultan Hasanuddin Gowa", "category": "Sejarah"},
    {"name": "Pantai Puntondo", "query": "Pantai Puntondo Takalar", "category": "Bahari"},
    {"name": "Kepulauan Tanakeke", "query": "Kepulauan Tanakeke Takalar", "category": "Bahari"},

    # --- MAROS & PANGKEP (Geopark UNESCO) ---
    {"name": "Rammang-Rammang", "query": "Rammang Rammang Maros", "category": "Alam"},
    {"name": "Bantimurung", "query": "Taman Nasional Bantimurung Maros", "category": "Alam"},
    {"name": "Leang-Leang", "query": "Taman Prasejarah Leang-Leang Maros", "category": "Sejarah"},
    {"name": "Helena Sky Bridge", "query": "Helena Sky Bridge Maros", "category": "Alam"},
    {"name": "Leang Lonrong", "query": "Pemandian Alam Leang Lonrong Pangkep", "category": "Alam"},
    {"name": "Pulau Kapoposang", "query": "Pulau Kapoposang Pangkep", "category": "Bahari"},
    {"name": "Pulau Cangke", "query": "Pulau Cangke Pangkep", "category": "Bahari"},
    {"name": "Pulau Satando", "query": "Pulau Satando Pangkep", "category": "Bahari"},
    {"name": "Pulau Saugi", "query": "Pulau Saugi Pangkep", "category": "Bahari"},
    {"name": "Pulau Camba-Cambang", "query": "Pulau Camba-Cambang Pangkep", "category": "Bahari"},
    {"name": "Gua Kalibbong Alloa", "query": "Gua Kalibbong Alloa Pangkep", "category": "Alam"},
    {"name": "Hutan Pinus Batulappa", "query": "Hutan Pinus Batulappa Pangkep", "category": "Alam"},
    {"name": "Bulu Makkaro", "query": "Bulu Makkaro Maros", "category": "Alam"},
    {"name": "Bulu Biru", "query": "Bulu Biru Maros", "category": "Alam"},
    {"name": "Gua Salukang Kallang", "query": "Gua Salukang Kallang Maros", "category": "Alam"},
    {"name": "Leang Pute", "query": "Leang Pute Maros", "category": "Alam"},
    {"name": "Kampung Karst Salenrang", "query": "Kampung Karst Salenrang Maros", "category": "Alam"},
    {"name": "Gunung Bulusaraung", "query": "Gunung Bulusaraung Pangkep", "category": "Alam"},
    {"name": "Bulu Sorongan", "query": "Bulu Sorongan Pangkep", "category": "Alam"},
    {"name": "Gunung Tondong Karuai", "query": "Gunung Tondong Karuai Pangkep", "category": "Alam"},
    {"name": "Gua Leang Pa'bandengang", "query": "Gua Leang Pa'bandengang Pangkep", "category": "Sejarah"},
    {"name": "Pulau Badi", "query": "Pulau Badi Pangkep", "category": "Bahari"},

    # --- TANA TORAJA & TORAJA UTARA ---
    {"name": "Ke'te Kesu", "query": "Kete Kesu Toraja Utara", "category": "Budaya"},
    {"name": "Londa", "query": "Londa Toraja", "category": "Budaya"},
    {"name": "Lolai Negeri di Atas Awan", "query": "Lolai Toraja Utara", "category": "Alam"},
    {"name": "Buntu Burake", "query": "Patung Yesus Buntu Burake", "category": "Religi"},
    {"name": "Batutumonga", "query": "Batutumonga Toraja Utara", "category": "Alam"},
    {"name": "Ollon", "query": "Padang Savana Ollon Tana Toraja", "category": "Alam"},
    {"name": "Tilanga", "query": "Permandian Alam Tilanga Toraja", "category": "Alam"},
    {"name": "Kambira", "query": "Pohon Bayi Kambira Toraja", "category": "Budaya"},
    {"name": "Bori Kalimbuang", "query": "Bori Kalimbuang Toraja Utara", "category": "Budaya"},
    {"name": "Agrowisata Pango-Pango", "query": "Pango-Pango Makale Tana Toraja", "category": "Alam"},
    {"name": "Makam Suaya", "query": "Makam Raja Suaya Tana Toraja", "category": "Sejarah"},
    {"name": "Sarira Puncak", "query": "Gunung Sarira Tana Toraja", "category": "Alam"},
    {"name": "Gunung Sesean", "query": "Gunung Sesean Toraja Utara", "category": "Alam"},
    {"name": "Buntu Sarira", "query": "Buntu Sarira Toraja Utara", "category": "Alam"},
    {"name": "Buntu Sopai", "query": "Buntu Sopai Toraja Utara", "category": "Alam"},
    {"name": "Puncak Lolai (To' Tombi)", "query": "Puncak Lolai To Tombi Toraja Utara", "category": "Alam"},
    {"name": "Pasar Bolu Rantepao", "query": "Pasar Bolu Rantepao Toraja Utara", "category": "Budaya"},
    {"name": "Gunung Karua", "query": "Gunung Karua Tana Toraja", "category": "Alam"},
    {"name": "Desa Wisata Kole Sawangan", "query": "Desa Wisata Kole Sawangan Tana Toraja", "category": "Sejarah"},

    # --- BULUKUMBA & SELAYAR ---
    {"name": "Pantai Bira", "query": "Pantai Tanjung Bira Bulukumba", "category": "Bahari"},
    {"name": "Titik Nol Bulukumba", "query": "Titik Nol Bulukumba", "category": "Bahari"},
    {"name": "Apparalang", "query": "Tebing Apparalang Bulukumba", "category": "Bahari"},
    {"name": "Pantai Bara", "query": "Pantai Bara Bulukumba", "category": "Bahari"},
    {"name": "Pulau Liukang Loe", "query": "Pulau Liukang Loe Bulukumba", "category": "Bahari"},
    {"name": "Tanah Beru", "query": "Pembuatan Pinisi Tanah Beru Bulukumba", "category": "Budaya"},
    {"name": "Pantai Mandala Ria", "query": "Pantai Mandala Ria Bulukumba", "category": "Bahari"},
    {"name": "Pantai Samboang", "query": "Pantai Samboang Bulukumba", "category": "Bahari"},
    {"name": "TN Taka Bonerate", "query": "Taman Nasional Taka Bonerate", "category": "Bahari"},
    {"name": "Pulau Tinabo", "query": "Pulau Tinabo Taka Bonerate", "category": "Bahari"},
    {"name": "Pantai Liang Kareta", "query": "Pantai Liang Kareta Selayar", "category": "Bahari"},
    {"name": "Pantai Pinang", "query": "Pantai Pinang Selayar", "category": "Bahari"},
    {"name": "Pantai Punagaan", "query": "Pantai Punagaan Selayar", "category": "Bahari"},
    {"name": "Pulau Bahuluang", "query": "Pulau Bahuluang Selayar", "category": "Bahari"},
    {"name": "Pulau Gusung Selayar", "query": "Pulau Gusung Selayar", "category": "Bahari"},
    {"name": "Gua Balira", "query": "Gua Balira Selayar", "category": "Alam"},
    {"name": "Puncak Kahayya", "query": "Puncak Kahayya Bulukumba", "category": "Alam"},
    {"name": "Pantai Lemo Lemo", "query": "Pantai Lemo Lemo Bulukumba", "category": "Bahari"},
    {"name": "Air Terjun Simpassai", "query": "Air Terjun Simpassai Bulukumba", "category": "Alam"},
    {"name": "Air Terjun Cintaa", "query": "Air Terjun Cintaa Bulukumba", "category": "Sejarah"},
    {"name": "Pantai Baloiya", "query": "Pantai Baloiya Selayar", "category": "Bahari"},

    # --- BONE, SOPPENG, WAJO, SINJAI (BOSOWASIPPU) ---
    {"name": "Gua Mampu", "query": "Objek Wisata Gua Mampu Bone", "category": "Alam"},
    {"name": "Tanjung Pallette", "query": "Tanjung Pallette Bone", "category": "Bahari"},
    {"name": "Pantai Tete", "query": "Pantai Tete Bone", "category": "Bahari"},
    {"name": "Air Terjun Temmende", "query": "Air Terjun Temmende Bone", "category": "Alam"},
    {"name": "Permandian Lejja", "query": "Permandian Air Panas Lejja Soppeng", "category": "Alam"},
    {"name": "Permandian Citta", "query": "Permandian Alam Citta Soppeng", "category": "Alam"},
    {"name": "Danau Tempe", "query": "Danau Tempe Wajo", "category": "Alam"},
    {"name": "Rumah Terapung Tempe", "query": "Rumah Terapung Danau Tempe", "category": "Budaya"},
    {"name": "Mangrove Tongke-Tongke", "query": "Mangrove Tongke-Tongke Sinjai", "category": "Alam"},
    {"name": "Pulau Larearea", "query": "Pulau Larearea Sinjai", "category": "Bahari"},
    {"name": "Pulau Sembilan Sinjai", "query": "Kepulauan Sembilan Sinjai", "category": "Bahari"},
    {"name": "Puncak Bulu Tanah", "query": "Puncak Bulu Tanah Bone", "category": "Alam"},
    {"name": "Puncak Pusuloe", "query": "Puncak Pusuloe Bone", "category": "Alam"},
    {"name": "Puncak Gunung Sewo", "query": "Puncak Gunung Sewo Soppeng", "category": "Alam"},
    {"name": "Pusat Kerajinan Sutera Sengkang", "query": "Pusat Kerajinan Sutera Sengkang Wajo", "category": "Budaya"},
    {"name": "Bulu Saukang", "query": "Bulu Saukang Sinjai", "category": "Alam"},
    {"name": "Kawasan Adat Karampuang", "query": "Kawasan Adat Karampuang Sinjai", "category": "Sejarah"},

    # --- SIDRAP, PINRANG, PAREPARE, BARRU ---
    {"name": "Puncak Bila", "query": "Taman Wisata Puncak Bila Sidrap", "category": "Hiburan"},
    {"name": "PLTB Sidrap", "query": "Pemandangan Kincir Angin Sidrap", "category": "Alam"},
    {"name": "Pantai Lowita", "query": "Pantai Lowita Pinrang", "category": "Bahari"},
    {"name": "Pantai Ammani", "query": "Pantai Ammani Pinrang", "category": "Bahari"},
    {"name": "Pemandian Sulili", "query": "Pemandian Air Panas Sulili Pinrang", "category": "Alam"},
    {"name": "Hutan Kota Jompie", "query": "Hutan Kota Jompie Parepare", "category": "Alam"},
    {"name": "Pantai Paputo", "query": "Pantai Paputo Parepare", "category": "Bahari"},
    {"name": "Celebes Canyon", "query": "Celebes Canyon Barru", "category": "Alam"},
    {"name": "Lappa Laona", "query": "Lappa Laona Barru", "category": "Alam"},
    {"name": "Pulau Dutungan", "query": "Pulau Dutungan Barru", "category": "Bahari"},
    {"name": "Pulau Pannikiang", "query": "Pulau Pannikiang Barru", "category": "Bahari"},
    {"name": "Air Terjun Waesae", "query": "Air Terjun Waesae Barru", "category": "Alam"},
    {"name": "Puncak Karomba", "query": "Puncak Karomba Pinrang", "category": "Alam"},
    {"name": "Air Terjun Karawa", "query": "Air Terjun Karawa Pinrang", "category": "Alam"},
    {"name": "Pantai Lumpue", "query": "Pantai Lumpue Parepare", "category": "Bahari"},
    {"name": "Monumen Cinta Sejati Habibie Ainun", "query": "Monumen Cinta Sejati Habibie Ainun Parepare", "category": "Sejarah"},
    {"name": "Gunung Nepo", "query": "Gunung Nepo Barru", "category": "Alam"},
    {"name": "Gunung Galung", "query": "Gunung Galung Barru", "category": "Alam"},

    # --- LUWU RAYA & ENREKANG ---
    {"name": "Buntu Kabobong", "query": "Gunung Nona Enrekang", "category": "Alam"},
    {"name": "Dante Pine", "query": "Dante Pine Enrekang", "category": "Alam"},
    {"name": "Buttu Macca", "query": "Buttu Macca Enrekang", "category": "Alam"},
    {"name": "Pantai Labombo", "query": "Pantai Labombo Palopo", "category": "Bahari"},
    {"name": "Air Terjun Latuppa", "query": "Air Terjun Latuppa Palopo", "category": "Alam"},
    {"name": "Pulau Libukang", "query": "Pulau Libukang Palopo", "category": "Bahari"},
    {"name": "Permandian Batupapan", "query": "Permandian Alam Batupapan Luwu", "category": "Alam"},
    {"name": "Danau Matano", "query": "Danau Matano Sorowako", "category": "Alam"},
    {"name": "Danau Towuti", "query": "Danau Towuti Luwu Timur", "category": "Alam"},
    {"name": "Air Terjun Mata Buntu", "query": "Air Terjun Mata Buntu Luwu Timur", "category": "Alam"},
    {"name": "Pantai Ide", "query": "Pantai Ide Sorowako", "category": "Bahari"},
    {"name": "Pulau Bulupoloe", "query": "Pulau Bulupoloe Luwu Timur", "category": "Bahari"},
    {"name": "Permandian Tamboke", "query": "Permandian Tamboke Luwu Utara", "category": "Alam"},
    {"name": "Sungai Meli", "query": "Wisata Sungai Meli Luwu Utara", "category": "Alam"},
    {"name": "Gunung Latimojong", "query": "Gunung Latimojong Enrekang", "category": "Alam"},
    {"name": "Buntu Datu", "query": "Buntu Datu Enrekang", "category": "Alam"},
    {"name": "Buntu Pando", "query": "Buntu Pando Enrekang", "category": "Alam"},
    {"name": "Air Terjun Kalimbong Alo", "query": "Air Terjun Kalimbong Alo Enrekang", "category": "Alam"},
    {"name": "Lo'ko Bubau", "query": "Lo'ko Bubau Enrekang", "category": "Alam"},
    {"name": "Gunung Sinaji", "query": "Gunung Sinaji Luwu", "category": "Alam"},
    {"name": "Gunung Balease", "query": "Gunung Balease Luwu Utara", "category": "Alam"},
    {"name": "Gunung Kambuno", "query": "Gunung Kambuno Luwu Utara", "category": "Alam"},
    {"name": "Pegunungan Verbeek", "query": "Pegunungan Verbeek Luwu Timur", "category": "Alam"},
    {"name": "Masjid Tua Palopo", "query": "Masjid Tua Palopo", "category": "Sejarah"},
    {"name": "Desa Wisata Kambo", "query": "Desa Wisata Kambo Palopo", "category": "Budaya"},

    # --- JENEPONTO & BANTAENG ---
    {"name": "Air Terjun Tama'lulua", "query": "Air Terjun Tama'lulua Jeneponto", "category": "Alam"},
    {"name": "Batu Siping", "query": "Batu Siping Jeneponto", "category": "Alam"},
    {"name": "Lembah Rumbia", "query": "Lembah Hijau Rumbia Jeneponto", "category": "Alam"},
    {"name": "Hutan Pinus Rombeng", "query": "Hutan Pinus Rombeng Bantaeng", "category": "Alam"},
    {"name": "Pantai Marina", "query": "Pantai Marina Bantaeng", "category": "Bahari"},
    {"name": "Air Terjun Bissappu", "query": "Air Terjun Bissappu Bantaeng", "category": "Alam"},
    {"name": "Butta Toa", "query": "Wisata Butta Toa Bantaeng", "category": "Budaya"},
    {"name": "Pantai Kassi", "query": "Pantai Kassi Jeneponto", "category": "Bahari"},
    {"name": "Air Terjun Bossolo", "query": "Air Terjun Bossolo Jeneponto", "category": "Alam"},
    {"name": "Gunung Loka", "query": "Gunung Loka Bantaeng", "category": "Alam"},
    {"name": "Permandian Alam Eremerasa", "query": "Permandian Alam Eremerasa Bantaeng", "category": "Alam"},
    {"name": "Desa Wisata Campaga", "query": "Desa Wisata Campaga Bantaeng", "category": "Budaya"}
]

# -----------------------------------------------------------------------------
# 2. CORE SCRAPER LOGIC
# -----------------------------------------------------------------------------

def jitter(a=1, b=3):
    time.sleep(random.uniform(a, b))

class GoogleMapsReviewScraper:
    def __init__(self, driver, target_reviews=20):
        self.driver = driver
        self.target_reviews = target_reviews
        self.wait = WebDriverWait(driver, 15)

    def search_location(self, query: str) -> bool:
        try:
            if query.startswith(("http://", "https://")):
                url = query
            else:
                url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}"
            self.driver.get(url)
            jitter(3, 5)
            return True
        except Exception as e:
            log.error(f"Gagal mencari lokasi: {e}")
            return False

    def open_reviews_tab(self) -> bool:
        log.info("    → Mencoba membuka tab ulasan...")
        jitter(4, 6) # Tunggu loading halaman stabil
        
        # Cari semua tombol yang ada di halaman
        try:
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                text = btn.text.lower()
                label = (btn.get_attribute("aria-label") or "").lower()
                
                # Cek apakah ini tombol ulasan (Bahasa Indonesia atau Inggris)
                if "ulasan" in text or "reviews" in text or "ulasan" in label or "reviews" in label:
                    # Scroll ke elemen agar bisa diklik
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                    jitter(1, 2)
                    # Klik menggunakan JS untuk bypass overlay
                    self.driver.execute_script("arguments[0].click();", btn)
                    log.info("    ✓ Tab ulasan terbuka (Target ditemukan)")
                    jitter(4, 6)
                    return True
        except Exception as e:
            log.warning(f"    ! Error saat mencari tombol: {e}")

        # Jika cara di atas gagal, coba klik koordinat angka ulasan (Biasanya "12.450 ulasan")
        try:
            review_count_element = self.driver.find_element(By.XPATH, "//span[contains(@aria-label, 'ulasan') or contains(@aria-label, 'reviews')]")
            self.driver.execute_script("arguments[0].click();", review_count_element)
            log.info("    ✓ Tab ulasan terbuka via angka ulasan")
            return True
        except:
            pass

        return False

    def scroll_to_load_reviews(self):
        """Scroll pada panel ulasan."""
        try:
            scrollable_div = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.dS8AEf"))
            )
        except:
            return

        last_count = 0
        retries = 0
        
        while True:
            self.driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scrollable_div)
            jitter(1.5, 2.5)
            
            # Hitung jumlah ulasan saat ini
            current_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.jftiEf")
            count = len(current_cards)
            
            if count >= self.target_reviews:
                log.info(f"    ...terkumpul {count} ulasan (Target tercapai)")
                break
            
            if count == last_count:
                retries += 1
                if retries > 5: break # Mentok tidak ada ulasan lagi
            else:
                retries = 0
                log.info(f"    ...terkumpul {count} ulasan")
                
            last_count = count

    def extract_reviews(self) -> List[Dict]:
        rows = []
        cards = self.driver.find_elements(By.CSS_SELECTOR, "div.jftiEf")
        
        for card in cards[:self.target_reviews]:
            try:
                # Klik 'Lainnya' jika ada
                try:
                    more_btn = card.find_element(By.CSS_SELECTOR, "button.w8nwRe")
                    self.driver.execute_script("arguments[0].click();", more_btn)
                except:
                    pass

                # Teks Ulasan
                try:
                    text = card.find_element(By.CSS_SELECTOR, "span.wiI7pd").text
                except:
                    text = "" # Ulasan tanpa teks tetap diambil (hanya rating)

                # Rating
                try:
                    rating_val = card.find_element(By.CSS_SELECTOR, "span[role='img'][aria-label*='bintang']").get_attribute("aria-label")
                    rating = re.search(r"(\d)", rating_val).group(1)
                except:
                    rating = "5"

                # Tanggal
                try:
                    date_str = card.find_element(By.CSS_SELECTOR, "span.rsqaWe").text
                except:
                    date_str = "Baru-baru ini"

                # User Anonymization
                user_raw = card.find_element(By.CSS_SELECTOR, "div.d4r55").text
                user_id = "u_" + hashlib.md5(user_raw.encode()).hexdigest()[:10]

                rows.append({
                    "user_id": user_id,
                    "review_text": text.replace("\n", " "),
                    "rating": rating,
                    "review_date": date_str
                })
            except:
                continue
        return rows

def append_to_csv(path, data, category, location_name):
    file_exists = os.path.isfile(path)
    with open(path, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["user_id", "location_name", "review_text", "rating", "review_date", "location_category"])
        if not file_exists:
            writer.writeheader()
        for row in data:
            row["location_name"] = location_name
            row["location_category"] = category
            writer.writerow(row)

def count_existing_reviews(path: str) -> Dict[str, int]:
    """Baca CSV (jika ada) dan kembalikan {location_name: jumlah_ulasan}."""
    counts: Dict[str, int] = {}
    if not os.path.isfile(path):
        return counts
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = row.get("location_name", "")
            if name:
                counts[name] = counts.get(name, 0) + 1
    return counts

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("-n", "--target", type=int, default=20)
    parser.add_argument("-o", "--output", default="dataset_maritim_sulsel.csv")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--only", nargs="+", default=None,
                        help="Scrape hanya nama lokasi ini (exact, case-insensitive). Boleh multi.")
    parser.add_argument("--skip-existing", action="store_true",
                        help="Skip lokasi yang sudah punya >= target ulasan di file output.")
    args = parser.parse_args()

    # Filter destinasi berdasarkan flag --only dan --skip-existing
    dests = DESTINATIONS
    if args.only:
        wanted = {n.strip().lower() for n in args.only}
        matched = [d for d in dests if d["name"].lower() in wanted]
        missing = wanted - {d["name"].lower() for d in matched}
        if missing:
            log.warning(f"--only: nama tidak ditemukan di DESTINATIONS: {sorted(missing)}")
        if not matched:
            log.error("Tidak ada destinasi yang match --only. Keluar.")
            return
        dests = matched

    if args.skip_existing:
        existing = count_existing_reviews(args.output)
        before = len(dests)
        dests = [d for d in dests if existing.get(d["name"], 0) < args.target]
        skipped = before - len(dests)
        if skipped:
            log.info(f"--skip-existing: {skipped} lokasi sudah >= {args.target} ulasan, dilewati.")

    if not dests:
        log.info("Tidak ada lokasi untuk di-scrape (semua sudah lengkap?). Keluar.")
        return

    log.info(f"Target: {len(dests)} lokasi x {args.target} ulasan -> {args.output}")

    options = Options()
    if args.headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    
    driver = webdriver.Chrome(options=options)
    scraper = GoogleMapsReviewScraper(driver, target_reviews=args.target)
    
    total_all = 0
    try:
        for i, dest in enumerate(dests, 1):
            log.info(f"[{i}/{len(dests)}] === {dest['name']} ({dest['category']}) ===")
            if scraper.search_location(dest['query']):
                if scraper.open_reviews_tab():
                    scraper.scroll_to_load_reviews()
                    data = scraper.extract_reviews()
                    append_to_csv(args.output, data, dest['category'], dest['name'])
                    total_all += len(data)
                    log.info(f"    ✓ Tersimpan {len(data)} ulasan. Total: {total_all}")
                else:
                    log.warning("    ! Tab ulasan tidak ditemukan (Mencoba lokasi berikutnya)")
            jitter(2, 4)
    finally:
        driver.quit()
        log.info(f"SELESAI! File tersimpan di: {args.output}")

if __name__ == "__main__":
    run()