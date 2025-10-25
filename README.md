# 🏃‍♂️ RunSafe

**Implementasi Metode ACWR dan Algoritma Cosine Similarity pada Aplikasi Mobile untuk Rekomendasi Latihan Lari Berbasis Arketipe**

---

## 📖 Deskripsi Proyek

RunSafe adalah sistem rekomendasi latihan lari berbasis **ACWR (Acute:Chronic Workload Ratio)** dan **Cosine Similarity**  
yang membantu pelari memantau beban latihan, mencegah cedera, dan menyesuaikan intensitas latihan secara personal.

Sistem ini terdiri dari:

- 🐍 **Backend** menggunakan **FastAPI** dan **PostgreSQL**
- 📱 **Frontend** menggunakan **Flutter (Android)**
- 🐳 **Docker** untuk menjalankan layanan backend dan database

---

## ⚙️ Arsitektur Sistem

```plaintext
+--------------------+           +-------------------+           +----------------------+
|   Flutter Mobile   | <-------> |   FastAPI Backend | <-------> | PostgreSQL Database |
| (Android, Flutter) |   HTTP    |  (Dockerized API) |   ORM     | (Docker Container)  |
+--------------------+           +-------------------+           +----------------------+
```
