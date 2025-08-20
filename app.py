from flask import Flask, render_template, request, redirect
import sqlite3, random, os

app = Flask(__name__)
DB_NAME = "data_point.db"

# 🔹 Buat database & tabel kalau belum ada
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        # tabel peserta
        c.execute("""
        CREATE TABLE IF NOT EXISTS peserta (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            poin INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        # tabel pemenang
        c.execute("""
        CREATE TABLE IF NOT EXISTS pemenang (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            peserta_id INTEGER NOT NULL,
            undian_ke INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (peserta_id) REFERENCES peserta(id)
        )
        """)
        conn.commit()

# 🔹 Ambil semua peserta
def get_peserta():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT id, nama, poin FROM peserta")
        return c.fetchall()  # [(id, nama, poin), ...]

# 🔹 Tambah peserta baru
def tambah_peserta(nama, poin):
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("INSERT INTO peserta (nama, poin) VALUES (?, ?)", (nama, poin))
        conn.commit()

# 🔹 Simpan pemenang ke tabel pemenang
def simpan_pemenang(peserta_id, undian_ke):
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("INSERT INTO pemenang (peserta_id, undian_ke) VALUES (?, ?)", (peserta_id, undian_ke))
        conn.commit()

# 🔹 Reset semua data (peserta & pemenang)
def reset_data():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM peserta")
        c.execute("DELETE FROM pemenang")
        conn.commit()

# 🔹 Undi pemenang probabilitas
def undi_pemenang(jumlah_pemenang=5, undian_ke=1):
    peserta = get_peserta()
    if not peserta:
        return []

    ids = [p[0] for p in peserta]        # id peserta
    names = [p[1] for p in peserta]      # nama peserta
    points = [p[2] for p in peserta]     # poin peserta

    winners = []
    temp_ids, temp_names, temp_points = ids[:], names[:], points[:]

    while len(winners) < jumlah_pemenang and temp_ids:
        chosen_index = random.choices(range(len(temp_ids)), weights=temp_points, k=1)[0]
        winner_id = temp_ids.pop(chosen_index)
        winner_name = temp_names.pop(chosen_index)
        temp_points.pop(chosen_index)

        winners.append(winner_name)
        simpan_pemenang(winner_id, undian_ke)

    return winners

# 🔹 Route utama
@app.route('/', methods=['GET', 'POST'])
def index():
    pemenang = []

    if request.method == 'POST':
        if 'tambah' in request.form:  # tambah peserta
            nama = request.form['nama'].strip()
            poin = int(request.form['poin'])
            if nama and poin > 0:
                tambah_peserta(nama, poin)

        elif 'undi' in request.form:  # undi pemenang
            pemenang = undi_pemenang(jumlah_pemenang=5, undian_ke=1)

        elif 'undian_baru' in request.form:  # reset semua data
            reset_data()
            return redirect('/')  # reload halaman kosong

    peserta = get_peserta()
    total_poin = sum([p[2] for p in peserta]) if peserta else 0
    peluang = {p[1]: f"{(p[2] / total_poin) * 100:.2f}%" for p in peserta} if total_poin > 0 else {}

    return render_template("index.html", peserta=peserta, peluang=peluang, pemenang=pemenang)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
