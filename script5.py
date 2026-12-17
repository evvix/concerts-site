from flask import Flask, render_template, request, redirect, url_for
import psycopg2
from psycopg2.extras import RealDictCursor
import io
import base64
import qrcode
import os
from werkzeug.utils import secure_filename


app = Flask(__name__)

# Если сайт в облаке — берём DATABASE_URL, если на ПК — локальные настройки
DATABASE_URL = os.environ.get("DATABASE_URL")

# НАСТРОЙКИ ПОДКЛЮЧЕНИЯ К БАЗЕ ДАННЫХ
DB_CONFIG = {
    "dbname": "concerts_db",
    "user": "postgres",
    "password": "ASDFGhj001&",
    "host": "localhost",
    "port": "5432"
}
ADMIN_PASSWORD = "admin123"

def get_db_connection():
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    return psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)

def make_qr_base64(text):
    qr = qrcode.make(text)
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")

# Создание таблиц и начальное заполнение базы концертов
def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS concerts (
            id SERIAL PRIMARY KEY,
            artist VARCHAR(100) NOT NULL,
            tour VARCHAR(150) NOT NULL,
            genre VARCHAR(100) NOT NULL,
            date VARCHAR(100) NOT NULL,
            place VARCHAR(200) NOT NULL,
            age VARCHAR(10) NOT NULL,
            description TEXT NOT NULL,
            image VARCHAR(255) NOT NULL,
            total_tickets INTEGER NOT NULL
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ticket_categories (
            id SERIAL PRIMARY KEY,
            concert_id INTEGER REFERENCES concerts(id) ON DELETE CASCADE,
            name VARCHAR(100) NOT NULL,
            description TEXT NOT NULL,
            price INTEGER NOT NULL,
            tickets_left INTEGER NOT NULL
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id SERIAL PRIMARY KEY,
            buyer_name VARCHAR(100) NOT NULL,
            artist VARCHAR(100) NOT NULL,
            place VARCHAR(200) NOT NULL,
            ticket_type VARCHAR(100) NOT NULL,
            tickets_count INTEGER NOT NULL,
            total_price INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    cur.execute("SELECT COUNT(*) AS cnt FROM concerts;")
    if cur.fetchone()["cnt"] == 0:
        initial_data = [
            {
                "artist": "3g0th2002",
                "tour": "DARK NIGHT TOUR",
                "genre": "РЭП И ХИП-ХОП",
                "date": "18 мая 2027, 19:00",
                "place": "Москва, клуб «1930 Moscow», Партийный пер., 1к6",
                "age": "16+",
                "description": "Большое сольное шоу с главным материалом, мрачной атмосферой, мощным звуком и специальными гостями.",
                "image": "/static/тригот.jpg.png",
                "total_tickets": 800,
                "tickets": [
                    ("Танцпол", "Вход на танцпол, свободное размещение", 2200, 412),
                    ("Фан-зона", "Ближе к сцене + ранний вход на площадку", 3400, 85),
                    ("VIP-ложа", "Отдельный вход, панорамный вид и посадочные места", 5500, 18)
                ]
            },
            {
                "artist": "Scally Milano",
                "tour": "ПЛОХОЙ ПАРЕНЬ ТУР",
                "genre": "РЭП И ХИП-ХОП",
                "date": "24 мая 2027, 20:00",
                "place": "Москва, «VK Stadium», Ленинградский пр-т, 80к17",
                "age": "16+",
                "description": "Главные хиты, новый альбом и масштабный свет на одной из крупнейших площадок столицы.",
                "image": "/static/скалли.jpg.png",
                "total_tickets": 1500,
                "tickets": [
                    ("Танцпол", "Стандартный входной билет на танцпол", 3500, 640),
                    ("Фан-зона", "Доступ в зону прямо перед сценой", 5000, 120),
                    ("VIP-балконы", "Комфортные места на втором ярусе и отдельный бар", 8000, 24)
                ]
            },
            {
                "artist": "GoshaRarri",
                "tour": "SPEED & SOUND SHOW",
                "genre": "ХИП-ХОП / ЭЛЕКТРОНИКА",
                "date": "02 июня 2027, 19:30",
                "place": "Санкт-Петербург, клуб «А2», пр. Медиков, 3",
                "age": "16+",
                "description": "Атмосферный лайв, любимые треки и диджей-сеты на легендарной питерской площадке.",
                "image": "/static/гошарари.jpg.png",
                "total_tickets": 1000,
                "tickets": [
                    ("Танцпол", "Входной билет на основной танцпол", 2000, 530),
                    ("Фан-зона", "Первые ряды у сцены и фирменный браслет", 3100, 94),
                    ("VIP-места", "Столики с отличным обзором и быстрый проход", 4800, 15)
                ]
            },
            {
                "artist": "Scally Milano",
                "tour": "ПИТЕРСКИЙ ЛАЙВ",
                "genre": "РЭП И ХИП-ХОП",
                "date": "10 июня 2027, 20:00",
                "place": "Санкт-Петербург, «Гигант Холл», Кондратьевский пр., 44",
                "age": "16+",
                "description": "Большой концерт в Санкт-Петербурге: громкий звук, любимые бенгеры и секретные гости.",
                "image": "/static/скалли.jpg.png",
                "total_tickets": 1200,
                "tickets": [
                    ("Танцпол", "Доступ на танцпол", 3200, 489),
                    ("Фан-зона", "Фан-зона у самой сцены", 4600, 76),
                    ("VIP", "VIP-балкон с лучшим видом на сцену", 7200, 12)
                ]
            }
        ]

        for item in initial_data:
            cur.execute("""
                INSERT INTO concerts (artist, tour, genre, date, place, age, description, image, total_tickets)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
            """, (
                item["artist"], item["tour"], item["genre"], item["date"],
                item["place"], item["age"], item["description"], item["image"], item["total_tickets"]
            ))
            concert_id = cur.fetchone()["id"]

            for name, desc, price, left in item["tickets"]:
                cur.execute("""
                    INSERT INTO ticket_categories (concert_id, name, description, price, tickets_left)
                    VALUES (%s, %s, %s, %s, %s);
                """, (concert_id, name, desc, price, left))

    conn.commit()
    cur.close()
    conn.close()

def load_concerts_from_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM concerts ORDER BY id;")
    concerts_list = cur.fetchall()

    for c in concerts_list:
        cur.execute("""
            SELECT id, name, description AS desc, price, tickets_left AS left
            FROM ticket_categories
            WHERE concert_id = %s
            ORDER BY price ASC;
        """, (c["id"],))
        c["tickets"] = cur.fetchall()

    cur.close()
    conn.close()
    return concerts_list

@app.route("/")
def index():
    concerts = load_concerts_from_db()
    featured = concerts[0] if concerts else None
    return render_template("index.html", featured=featured, concerts=concerts)

@app.route("/concert/<int:concert_id>", methods=["GET", "POST"])
def concert_detail(concert_id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM concerts WHERE id = %s;", (concert_id,))
    concert = cur.fetchone()
    if not concert:
        cur.close()
        conn.close()
        return redirect(url_for("index"))

    message = None
    if request.method == "POST":
        user_name = request.form.get("name")
        ticket_name = request.form.get("ticket_type")
        count = int(request.form.get("count"))

        cur.execute("""
            SELECT * FROM ticket_categories
            WHERE concert_id = %s AND name = %s;
        """, (concert_id, ticket_name))
        category = cur.fetchone()

        if category and category["tickets_left"] >= count:
            total_price = category["price"] * count

            cur.execute("""
                UPDATE ticket_categories
                SET tickets_left = tickets_left - %s
                WHERE id = %s;
            """, (count, category["id"]))

            cur.execute("""
                INSERT INTO orders (buyer_name, artist, place, ticket_type, tickets_count, total_price)
                VALUES (%s, %s, %s, %s, %s, %s);
            """, (user_name, concert["artist"], concert["place"], ticket_name, count, total_price))

            conn.commit()
            message = f"Успешно! {user_name}, вы купили {count} билет(ов) «{ticket_name}» ({total_price} ₽). Остаток в базе обновлён!"
        else:
            left = category["tickets_left"] if category else 0
            message = f"Ошибка: доступно всего {left} билетов категории «{ticket_name}»."

    cur.execute("""
        SELECT id, name, description AS desc, price, tickets_left AS left
        FROM ticket_categories
        WHERE concert_id = %s
        ORDER BY price ASC;
    """, (concert_id,))
    concert["tickets"] = cur.fetchall()

    cur.close()
    conn.close()

    min_price = min(t["price"] for t in concert["tickets"])
    tickets_left = sum(t["left"] for t in concert["tickets"])

    return render_template(
        "concert.html",
        concert=concert,
        min_price=min_price,
        tickets_left=tickets_left,
        message=message
    )

@app.route("/my-tickets", methods=["GET", "POST"])
def my_tickets():
    orders = []
    searched_name = ""
    message = request.args.get("message")

    if request.method == "POST":
        searched_name = request.form.get("buyer_name", "").strip()
    elif request.args.get("buyer_name"):
        searched_name = request.args.get("buyer_name", "").strip()

    if searched_name:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, buyer_name, artist, place, ticket_type, tickets_count, total_price,
                   TO_CHAR(created_at, 'DD.MM.YYYY в HH24:MI') AS order_date
            FROM orders
            WHERE LOWER(buyer_name) = LOWER(%s)
            ORDER BY created_at DESC;
        """, (searched_name,))
        orders = cur.fetchall()
        for order in orders:
            qr_text = f"TICKET-{order['id']} | {order['artist']} | {order['buyer_name']}"
            order["qr_code"] = make_qr_base64(qr_text)
        cur.close()
        conn.close()

    return render_template("my_tickets.html", orders=orders, searched_name=searched_name, message=message)

@app.route("/cancel-order/<int:order_id>", methods=["POST"])
def cancel_order(order_id):
    buyer_name = request.form.get("buyer_name", "")
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM orders WHERE id = %s;", (order_id,))
    order = cur.fetchone()

    if order:
        cur.execute("""
            UPDATE ticket_categories tc
            SET tickets_left = tc.tickets_left + %s
            FROM concerts c
            WHERE tc.concert_id = c.id
              AND c.artist = %s
              AND c.place = %s
              AND tc.name = %s;
        """, (order["tickets_count"], order["artist"], order["place"], order["ticket_type"]))

        cur.execute("DELETE FROM orders WHERE id = %s;", (order_id,))
        conn.commit()
        msg = f"Заказ №{order_id} отменён. {order['tickets_count']} билет(ов) возвращены в продажу!"
    else:
        msg = "Заказ не найден."

    cur.close()
    conn.close()
    return redirect(url_for("my_tickets", buyer_name=buyer_name, message=msg))
@app.route("/admin", methods=["GET", "POST"])
def admin_panel():
    message = request.args.get("message")
    error = None

    if request.method == "POST":
        password = request.form.get("admin_password")
        if password != ADMIN_PASSWORD:
            error = "Неверный пароль администратора!"
        else:
            artist = request.form.get("artist").strip()
            tour = request.form.get("tour").strip()
            genre = request.form.get("genre").strip()
            date = request.form.get("date").strip()
            place = request.form.get("place").strip()
            age = request.form.get("age").strip()
            description = request.form.get("description").strip()

            # Обработка загруженной картинки-афиши
            image_file = request.files.get("image_file")
            if image_file and image_file.filename:
                filename = secure_filename(image_file.filename)
                # Если имя файла на русском и очистилось, задаём стандартное
                if not filename or "." not in filename:
                    ext = os.path.splitext(image_file.filename)[1] or ".png"
                    filename = f"poster_{os.urandom(4).hex()}{ext}"
                save_path = os.path.join(app.root_path, "static", filename)
                image_file.save(save_path)
                image_url = f"/static/{filename}"
            else:
                image_url = "/static/тригот.jpg.png"

            # Читаем цены и количество билетов по 3 категориям
            dance_price = int(request.form.get("dance_price"))
            dance_left = int(request.form.get("dance_left"))

            fan_price = int(request.form.get("fan_price"))
            fan_left = int(request.form.get("fan_left"))

            vip_price = int(request.form.get("vip_price"))
            vip_left = int(request.form.get("vip_left"))

            total_tickets = dance_left + fan_left + vip_left

            conn = get_db_connection()
            cur = conn.cursor()

            # Добавляем концерт в БД
            cur.execute("""
                INSERT INTO concerts (artist, tour, genre, date, place, age, description, image, total_tickets)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
            """, (artist, tour, genre, date, place, age, description, image_url, total_tickets))
            concert_id = cur.fetchone()["id"]

            # Добавляем 3 категории билетов для этого концерта
            categories = [
                ("Танцпол", "Стандартный входной билет на танцпол", dance_price, dance_left),
                ("Фан-зона", "Ближе к сцене + ранний вход на площадку", fan_price, fan_left),
                ("VIP-ложа", "Комфортные места и отдельный вход", vip_price, vip_left)
            ]
            for name, desc, price, left in categories:
                cur.execute("""
                    INSERT INTO ticket_categories (concert_id, name, description, price, tickets_left)
                    VALUES (%s, %s, %s, %s, %s);
                """, (concert_id, name, desc, price, left))

            conn.commit()
            cur.close()
            conn.close()

            return redirect(url_for("admin_panel", message=f"Концерт «{artist}» успешно добавлен на сайт!"))

    concerts = load_concerts_from_db()
    return render_template("admin.html", concerts=concerts, message=message, error=error)

@app.route("/admin/delete/<int:concert_id>", methods=["POST"])
def delete_concert(concert_id):
    password = request.form.get("admin_password")
    if password != ADMIN_PASSWORD:
        return redirect(url_for("admin_panel", message="Ошибка: неверный пароль для удаления!"))

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM concerts WHERE id = %s;", (concert_id,))
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("admin_panel", message="Концерт удалён из базы данных."))


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)
