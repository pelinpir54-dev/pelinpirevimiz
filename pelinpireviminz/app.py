
# ==========================================================
# EVİM - HAFTALIK GÖREV DAĞILIMI VE TAKİP UYGULAMASI
# Python | Streamlit | SQLite | Pandas | Matplotlib
# ==========================================================

import streamlit as st
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import random

from pathlib import Path
from datetime import date, timedelta


# ==========================================================
# 1. SAYFA AYARLARI
# ==========================================================

st.set_page_config(
    page_title="EVİM — Pelin Pir",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Telefonda sayfanın en üstünde görünmesi için doğrudan sayfa içi başlık:
st.title("🏡 EVİM — Pelin Pir")
st.caption("Haftalık Görev Dağılımı ve Takip Uygulaması")

DB_PATH = Path(__file__).resolve().parent / "ev_takip.db"


# ==========================================================
# 2. TASARIM
# ==========================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Nunito', sans-serif;
}

.stApp {
    background-color: #fff8fa;
}

[data-testid="stSidebar"] {
    background-color: #f9e5ec;
    border-right: 1px solid #efd0dc;
}

[data-testid="stSidebar"] * {
    color: #843d5c;
}

.main-title {
    color: #a83e69;
    font-size: 34px;
    font-weight: 800;
}

.subtitle {
    color: #987184;
    font-size: 15px;
    margin-bottom: 25px;
}

.section-title {
    color: #a83e69;
    font-size: 22px;
    font-weight: 800;
    margin-bottom: 15px;
}

.metric-card {
    background: white;
    border: 1px solid #f0d4df;
    border-radius: 16px;
    padding: 20px;
    min-height: 115px;
    box-shadow: 0 3px 12px rgba(168, 62, 105, 0.05);
}

.metric-icon {
    font-size: 23px;
}

.metric-label {
    color: #967387;
    font-size: 13px;
    margin-top: 8px;
}

.metric-value {
    color: #a83e69;
    font-size: 28px;
    font-weight: 800;
}

.result-card {
    background: #fceaf1;
    border: 1px solid #edc3d3;
    border-radius: 16px;
    padding: 20px;
    text-align: center;
    color: #923c61;
}

.stButton > button {
    background: #c95280;
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
}

.stButton > button:hover {
    background: #a83e69;
    color: white;
}

div[data-testid="stForm"] {
    background: white;
    border: 1px solid #f0d4df;
    border-radius: 14px;
    padding: 18px;
}

hr {
    border-color: #f0d4df;
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# 3. VERİTABANI
# ==========================================================

def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_db():

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS people (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            difficulty TEXT NOT NULL,
            points INTEGER NOT NULL,
            assigned_to INTEGER DEFAULT NULL,
            completed INTEGER DEFAULT 0,
            week_start TEXT NOT NULL,
            FOREIGN KEY (assigned_to)
            REFERENCES people(id)
            ON DELETE SET NULL
        )
    """)

    conn.commit()
    conn.close()


initialize_db()


# ==========================================================
# 4. HAFTA BİLGİSİ
# ==========================================================

def get_week_start():

    today = date.today()

    monday = today - timedelta(
        days=today.weekday()
    )

    return monday.isoformat()


WEEK_START = get_week_start()


# ==========================================================
# 5. VERİ OKUMA
# ==========================================================

def read_table(table):

    allowed = ["people", "tasks"]

    if table not in allowed:
        raise ValueError("Geçersiz tablo.")

    conn = connect_db()

    df = pd.read_sql_query(
        f"SELECT * FROM {table}",
        conn
    )

    conn.close()

    return df


def get_people():
    return read_table("people")


def get_tasks():

    df = read_table("tasks")

    if df.empty:
        return df

    return df[
        df["week_start"] == WEEK_START
    ].copy()


# ==========================================================
# 6. KİŞİ İŞLEMLERİ
# ==========================================================

def add_person(name):

    name = name.strip()

    if not name:
        return False

    conn = connect_db()

    try:

        conn.execute(
            "INSERT INTO people (name) VALUES (?)",
            (name,)
        )

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def delete_person(person_id):

    conn = connect_db()

    conn.execute(
        "DELETE FROM people WHERE id = ?",
        (int(person_id),)
    )

    conn.commit()
    conn.close()


# ==========================================================
# 7. GÖREV İŞLEMLERİ
# ==========================================================

def add_task(title, description, difficulty, points):

    conn = connect_db()

    conn.execute("""
        INSERT INTO tasks
        (title, description, difficulty, points, week_start)
        VALUES (?, ?, ?, ?, ?)
    """, (
        title.strip(),
        description.strip(),
        difficulty,
        int(points),
        WEEK_START
    ))

    conn.commit()
    conn.close()


def assign_task(task_id, person_id):

    conn = connect_db()

    if person_id is None:

        cursor = conn.execute("""
            UPDATE tasks
            SET assigned_to = NULL
            WHERE id = ?
            AND week_start = ?
            AND completed = 0
        """, (int(task_id), WEEK_START))

    else:

        cursor = conn.execute("""
            UPDATE tasks
            SET assigned_to = ?
            WHERE id = ?
            AND week_start = ?
            AND completed = 0
        """, (
            int(person_id),
            int(task_id),
            WEEK_START
        ))

    conn.commit()

    updated = cursor.rowcount

    conn.close()

    return updated == 1


def change_task_status(task_id, completed):

    conn = connect_db()

    cursor = conn.execute("""
        UPDATE tasks
        SET completed = ?
        WHERE id = ?
        AND week_start = ?
        AND (completed = 1 OR assigned_to IS NOT NULL)
    """, (
        int(completed),
        int(task_id),
        WEEK_START
    ))

    conn.commit()

    updated = cursor.rowcount

    conn.close()

    return updated == 1


def delete_task(task_id):

    conn = connect_db()

    conn.execute(
        "DELETE FROM tasks WHERE id = ? AND week_start = ?",
        (int(task_id), WEEK_START)
    )

    conn.commit()
    conn.close()


# ==========================================================
# 8. PUAN VE İSTATİSTİK HESAPLARI
# ==========================================================

def calculate_scores():

    people = get_people()
    tasks = get_tasks()

    columns = [
        "Kişi",
        "Görev Sayısı",
        "Tamamlanan Görev",
        "Kazanılan Puan"
    ]

    if people.empty:
        return pd.DataFrame(columns=columns)

    results = []

    for _, person in people.iterrows():

        if tasks.empty:
            person_tasks = pd.DataFrame()
        else:
            person_tasks = tasks[
                tasks["assigned_to"] == person["id"]
            ]

        if person_tasks.empty:

            completed_tasks = pd.DataFrame()

        else:

            completed_tasks = person_tasks[
                person_tasks["completed"] == 1
            ]

        points = (
            int(completed_tasks["points"].sum())
            if not completed_tasks.empty
            else 0
        )

        results.append({
            "Kişi": person["name"],
            "Görev Sayısı": len(person_tasks),
            "Tamamlanan Görev": len(completed_tasks),
            "Kazanılan Puan": points
        })

    result = pd.DataFrame(results)

    return result.sort_values(
        "Kazanılan Puan",
        ascending=False
    ).reset_index(drop=True)


def get_statistics():

    tasks = get_tasks()

    total = len(tasks)

    completed = (
        int(tasks["completed"].sum())
        if total > 0 else 0
    )

    waiting = total - completed

    points = (
        int(tasks.loc[
            tasks["completed"] == 1,
            "points"
        ].sum())
        if total > 0 else 0
    )

    rate = (
        completed / total * 100
        if total > 0 else 0
    )

    return {
        "total": total,
        "completed": completed,
        "waiting": waiting,
        "points": points,
        "rate": rate
    }


# ==========================================================
# 9. ARAYÜZ YARDIMCILARI
# ==========================================================

def show_metric(title, value, icon):

    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-icon">{icon}</div>
        <div class="metric-label">{title}</div>
        <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


def show_title(title, subtitle=None):

    st.markdown(
        f'<div class="main-title">{title}</div>',
        unsafe_allow_html=True
    )

    if subtitle:

        st.markdown(
            f'<div class="subtitle">{subtitle}</div>',
            unsafe_allow_html=True
        )


# ==========================================================
# 10. SOL MENÜ
# ==========================================================

with st.sidebar:

    st.markdown("# 🏡 EVİM")

    st.markdown("### Haftalık Görev Takibi")

    st.divider()

    page = st.radio(
        "Sayfalar",
        [
            "Genel Bakış",
            "Görevler",
            "Karar Çarkı",
            "Kişiler",
            "İstatistikler"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    monday = date.fromisoformat(WEEK_START)
    sunday = monday + timedelta(days=6)

    st.caption("BU HAFTANIN TARİHİ")

    st.write(
        f"{monday.strftime('%d.%m.%Y')} - "
        f"{sunday.strftime('%d.%m.%Y')}"
    )

    st.divider()

    st.caption("EVİM | Görev Dağılım Sistemi")


# ==========================================================
# 11. GENEL BAKIŞ
# ==========================================================

if page == "Genel Bakış":

    show_title(
        "Merhaba! 🏡",
        "Evinizin haftalık görev durumuna hoş geldiniz."
    )

    stats = get_statistics()
    people = get_people()
    scores = calculate_scores()
    tasks = get_tasks()

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        show_metric("Ev Halkı", len(people), "👥")

    with c2:
        show_metric("Toplam Görev", stats["total"], "📋")

    with c3:
        show_metric("Tamamlanan", stats["completed"], "✅")

    with c4:
        show_metric("Kazanılan Puan", stats["points"], "⭐")

    st.write("")

    left, right = st.columns([1.2, 1])

    with left:

        st.markdown(
            '<div class="section-title">📊 Haftalık İlerleme</div>',
            unsafe_allow_html=True
        )

        st.progress(stats["rate"] / 100)

        st.write(
            f"Tamamlanma oranı: **%{stats['rate']:.1f}**"
        )

        st.write(f"⏳ Bekleyen: {stats['waiting']}")

        st.write(f"✅ Tamamlanan: {stats['completed']}")

    with right:

        st.markdown(
            '<div class="section-title">🏆 Skor Tablosu</div>',
            unsafe_allow_html=True
        )

        if scores.empty:

            st.info("Henüz kişi eklenmedi.")

        else:

            for rank, row in scores.iterrows():

                st.markdown(
                    f"""
                    <div class="result-card"
                         style="margin-bottom:8px;text-align:left;">
                        <b>{rank + 1}. {row['Kişi']}</b>
                        <span style="float:right;">
                            ⭐ {row['Kazanılan Puan']}
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    st.divider()

    st.markdown(
        '<div class="section-title">📌 Haftalık Görevler</div>',
        unsafe_allow_html=True
    )

    if tasks.empty:

        st.info(
            "Henüz görev yok. Görevler sayfasından görev ekleyebilirsiniz."
        )

    else:

        people_dict = dict(
            zip(people["id"], people["name"])
        ) if not people.empty else {}

        for _, task in tasks.iterrows():

            assigned_name = people_dict.get(
                task["assigned_to"],
                "Atanmadı"
            )

            status = (
                "✅ Tamamlandı"
                if task["completed"]
                else "⏳ Bekliyor"
            )

            with st.expander(
                f"{task['title']} — {status}"
            ):

                st.write(f"**Sorumlu:** {assigned_name}")
                st.write(f"**Zorluk:** {task['difficulty']}")
                st.write(f"**Puan:** {task['points']}")

                if task["description"]:
                    st.write(task["description"])


# ==========================================================
# 12. GÖREVLER
# ==========================================================

elif page == "Görevler":

    show_title(
        "📋 Görev Yönetimi",
        "Yeni görev oluşturun ve görevleri ev halkına dağıtın."
    )

    with st.expander("➕ Yeni Görev Ekle", expanded=True):

        with st.form("add_task_form"):

            title = st.text_input(
                "Görev adı",
                placeholder="Örn: Mutfak temizliği"
            )

            description = st.text_area(
                "Açıklama (isteğe bağlı)"
            )

            col1, col2 = st.columns(2)

            with col1:

                difficulty = st.selectbox(
                    "Zorluk",
                    ["Kolay", "Orta", "Zor", "Çok Zor"]
                )

            default_points = {
                "Kolay": 5,
                "Orta": 10,
                "Zor": 15,
                "Çok Zor": 20
            }

            with col2:

                points = st.number_input(
                    "Puan",
                    min_value=1,
                    max_value=1000,
                    value=default_points[difficulty]
                )

            submitted = st.form_submit_button(
                "Görevi Kaydet"
            )

            if submitted:

                if title.strip():

                    add_task(
                        title,
                        description,
                        difficulty,
                        points
                    )

                    st.success("Görev eklendi.")
                    st.rerun()

                else:

                    st.error("Görev adı boş bırakılamaz.")

    st.divider()

    st.markdown(
        '<div class="section-title">Görev Listesi</div>',
        unsafe_allow_html=True
    )

    tasks = get_tasks()
    people = get_people()

    if tasks.empty:

        st.info("Henüz görev eklenmedi.")

    else:

        for _, task in tasks.iterrows():

            with st.container(border=True):

                st.markdown(f"### {task['title']}")

                st.caption(
                    f"{task['difficulty']} • "
                    f"{task['points']} puan"
                )

                if task["description"]:
                    st.write(task["description"])

                current_person = "Atanmadı"

                if pd.notna(task["assigned_to"]) and not people.empty:

                    match = people[
                        people["id"] == task["assigned_to"]
                    ]

                    if not match.empty:
                        current_person = match.iloc[0]["name"]

                st.write(f"👤 Sorumlu: **{current_person}**")

                if not task["completed"]:

                    if people.empty:

                        st.warning(
                            "Görev atamak için önce kişi eklemelisiniz."
                        )

                    else:

                        person_ids = [
                            int(x) for x in people["id"].tolist()
                        ]

                        person_names = dict(
                            zip(
                                person_ids,
                                people["name"].tolist()
                            )
                        )

                        options = [0] + person_ids

                        current_id = (
                            int(task["assigned_to"])
                            if pd.notna(task["assigned_to"])
                            else 0
                        )

                        if current_id not in options:
                            current_id = 0

                        with st.form(
                            f"assign_form_{task['id']}"
                        ):

                            selected_id = st.selectbox(
                                "Görev kime verilsin?",
                                options=options,
                                index=options.index(current_id),
                                format_func=lambda x:
                                    "Atanmadı" if x == 0
                                    else person_names[x]
                            )

                            save_assignment = st.form_submit_button(
                                "Atamayı Kaydet"
                            )

                            if save_assignment:

                                result = assign_task(
                                    task["id"],
                                    None if selected_id == 0
                                    else selected_id
                                )

                                if result:
                                    st.success("Atama güncellendi.")
                                else:
                                    st.warning("Atama yapılamadı.")

                                st.rerun()

                else:

                    st.success("Görev tamamlandı.")

                c1, c2 = st.columns(2)

                with c1:

                    if task["completed"]:

                        if st.button(
                            "↩ Tamamlanmadı Olarak İşaretle",
                            key=f"undo_{task['id']}"
                        ):

                            change_task_status(
                                task["id"], 0
                            )

                            st.rerun()

                    else:

                        if st.button(
                            "✓ Görevi Tamamla",
                            key=f"complete_{task['id']}"
                        ):

                            if pd.isna(task["assigned_to"]):

                                st.warning(
                                    "Önce görevi bir kişiye atayın."
                                )

                            else:

                                change_task_status(
                                    task["id"], 1
                                )

                                st.rerun()

                with c2:

                    if st.button(
                        "🗑 Görevi Sil",
                        key=f"delete_{task['id']}"
                    ):

                        delete_task(task["id"])
                        st.rerun()


# ==========================================================
# 13. KARAR ÇARKI
# ==========================================================

elif page == "Karar Çarkı":

    show_title(
        "🎡 Karar Çarkı",
        "Şansı deneyin! Kişi ve görev çarkını birlikte döndürün."
    )

    people = get_people()
    tasks = get_tasks()

    if people.empty:

        st.warning(
            "Önce Kişiler sayfasından ev halkını eklemelisiniz."
        )

    elif tasks.empty:

        st.warning(
            "Önce Görevler sayfasından görev eklemelisiniz."
        )

    else:

        available_tasks = tasks[
            (tasks["assigned_to"].isna())
            & (tasks["completed"] == 0)
        ]

        st.markdown(
            '<div class="section-title">İki Ayrı Çark</div>',
            unsafe_allow_html=True
        )

        wheel1, wheel2 = st.columns(2)

        with wheel1:

            st.markdown("""
            <div class="result-card">
                <div style="font-size:55px;">👥</div>
                <h3>KİŞİ ÇARKI</h3>
                <p>Kim seçilecek?</p>
            </div>
            """, unsafe_allow_html=True)

        with wheel2:

            st.markdown("""
            <div class="result-card">
                <div style="font-size:55px;">🎯</div>
                <h3>GÖREV ÇARKI</h3>
                <p>Hangi görev seçilecek?</p>
            </div>
            """, unsafe_allow_html=True)

        st.write("")

        if available_tasks.empty:

            st.info(
                "Atanmayı bekleyen görev yok. "
                "Yeni görev ekleyerek tekrar deneyebilirsiniz."
            )

        else:

            st.write(
                "Düğmeye bastığınızda iki çarkın sonucu belirlenir "
                "ve görev otomatik olarak seçilen kişiye atanır."
            )

            if st.button(
                "🎡 ÇARKLARI DÖNDÜR!",
                width="stretch"
            ):

                selected_person = people.sample(
                    n=1
                ).iloc[0]

                selected_task = available_tasks.sample(
                    n=1
                ).iloc[0]

                success = assign_task(
                    selected_task["id"],
                    selected_person["id"]
                )

                if success:

                    st.session_state["wheel_result"] = {
                        "person": selected_person["name"],
                        "task": selected_task["title"],
                        "points": int(selected_task["points"])
                    }

                    st.balloons()
                    st.rerun()

                else:

                    st.error(
                        "Atama gerçekleştirilemedi. Tekrar deneyin."
                    )

        result = st.session_state.get("wheel_result")

        if result:

            st.divider()

            st.markdown(
                '<div class="section-title">🎉 Çark Sonucu</div>',
                unsafe_allow_html=True
            )

            c1, c2 = st.columns(2)

            with c1:

                st.markdown(
                    f"""
                    <div class="result-card">
                        <div style="font-size:40px;">👑</div>
                        <h2>{result['person']}</h2>
                        <p>Seçilen kişi</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with c2:

                st.markdown(
                    f"""
                    <div class="result-card">
                        <div style="font-size:40px;">🎯</div>
                        <h2>{result['task']}</h2>
                        <p>{result['points']} puan</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            st.success(
                "Görev seçilen kişiye başarıyla atandı!"
            )

            if st.button("Yeni Çekiliş"):

                st.session_state.pop(
                    "wheel_result",
                    None
                )

                st.rerun()


# ==========================================================
# 14. KİŞİLER
# ==========================================================

elif page == "Kişiler":

    show_title(
        "👥 Kişi Yönetimi",
        "Ev halkını ekleyin ve kişilerin görev performanslarını takip edin."
    )

    with st.form("add_person_form"):

        name = st.text_input(
            "Kişinin adı",
            placeholder="Örn: Ayşe"
        )

        submitted = st.form_submit_button(
            "➕ Kişi Ekle"
        )

        if submitted:

            if add_person(name):

                st.success("Kişi başarıyla eklendi.")
                st.rerun()

            else:

                st.error(
                    "İsim boş bırakılamaz veya zaten kayıtlı."
                )

    st.divider()

    st.markdown(
        '<div class="section-title">Ev Halkı</div>',
        unsafe_allow_html=True
    )

    people = get_people()
    scores = calculate_scores()

    if people.empty:

        st.info("Henüz kişi eklenmedi.")

    else:

        for _, person in people.iterrows():

            person_score = scores[
                scores["Kişi"] == person["name"]
            ].iloc[0]

            with st.container(border=True):

                c1, c2 = st.columns([4, 1])

                with c1:

                    st.markdown(
                        f"### 👤 {person['name']}"
                    )

                    st.write(
                        f"Tamamlanan görev: "
                        f"{person_score['Tamamlanan Görev']}"
                    )

                    st.write(
                        f"⭐ Puan: {person_score['Kazanılan Puan']}"
                    )

                with c2:

                    if st.button(
                        "Sil",
                        key=f"remove_person_{person['id']}"
                    ):

                        delete_person(person["id"])

                        st.rerun()


# ==========================================================
# 15. İSTATİSTİKLER
# ==========================================================

elif page == "İstatistikler":

    show_title(
        "📊 İstatistikler",
        "Haftalık görev dağılımını ve kişi performanslarını inceleyin."
    )

    scores = calculate_scores()
    tasks = get_tasks()

    if scores.empty:

        st.info(
            "İstatistikleri görmek için önce kişi eklemelisiniz."
        )

    else:

        # KİŞİ PUAN GRAFİĞİ

        st.markdown(
            '<div class="section-title">🏆 Kişi Bazlı Puanlar</div>',
            unsafe_allow_html=True
        )

        fig, ax = plt.subplots(figsize=(9, 4))

        ax.bar(
            scores["Kişi"],
            scores["Kazanılan Puan"],
            color="#d66a95",
            width=0.55
        )

        ax.set_ylabel("Puan")
        ax.set_title("Haftalık Kazanılan Puanlar")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="y", alpha=0.2)

        fig.tight_layout()

        st.pyplot(fig)
        plt.close(fig)

        st.divider()

        # GÖREV TAMAMLANMA PASTA GRAFİĞİ

        st.markdown(
            '<div class="section-title">📋 Görev Durumu</div>',
            unsafe_allow_html=True
        )

        if not tasks.empty:

            completed = int(tasks["completed"].sum())
            waiting = len(tasks) - completed

            fig, ax = plt.subplots(figsize=(7, 4))

            ax.pie(
                [completed, waiting],
                labels=["Tamamlanan", "Bekleyen"],
                colors=["#c95280", "#f2c6d7"],
                autopct="%1.1f%%",
                startangle=90,
                wedgeprops={
                    "edgecolor": "white",
                    "linewidth": 2
                }
            )

            ax.set_title("Haftalık Görev Tamamlanma Oranı")

            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)

        else:

            st.info("Henüz görev bulunmuyor.")

        st.divider()

        # GÖREV DAĞILIM GRAFİĞİ

        st.markdown(
            '<div class="section-title">👥 Kişi Bazlı Görev Dağılımı</div>',
            unsafe_allow_html=True
        )

        fig, ax = plt.subplots(figsize=(9, 4))

        x = range(len(scores))

        ax.bar(
            x,
            scores["Görev Sayısı"],
            label="Atanan",
            color="#edb2c8"
        )

        ax.bar(
            x,
            scores["Tamamlanan Görev"],
            label="Tamamlanan",
            color="#a83e69"
        )

        ax.set_xticks(list(x))
        ax.set_xticklabels(scores["Kişi"])

        ax.set_ylabel("Görev Sayısı")
        ax.set_title("Kişilere Göre Görev Durumu")
        ax.legend()

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="y", alpha=0.2)

        fig.tight_layout()

        st.pyplot(fig)
        plt.close(fig)

        st.divider()

        # PERFORMANS TABLOSU

        st.markdown(
            '<div class="section-title">📑 Performans Tablosu</div>',
            unsafe_allow_html=True
        )

        st.dataframe(
            scores,
            hide_index=True,
            width="stretch"
        )

        st.divider()

        # ZORLUK GRAFİĞİ

        st.markdown(
            '<div class="section-title">🎯 Görev Zorlukları</div>',
            unsafe_allow_html=True
        )

        if not tasks.empty:

            difficulty = (
                tasks["difficulty"]
                .value_counts()
                .reindex(
                    ["Kolay", "Orta", "Zor", "Çok Zor"],
                    fill_value=0
                )
            )

            fig, ax = plt.subplots(figsize=(9, 4))

            ax.bar(
                difficulty.index,
                difficulty.values,
                color="#d66a95"
            )

            ax.set_ylabel("Görev Sayısı")
            ax.set_title("Zorluk Derecesine Göre Görevler")

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)

            fig.tight_layout()

            st.pyplot(fig)
            plt.close(fig)


# ==========================================================
# 16. ALT BİLGİ
# ==========================================================

st.markdown("---")

st.markdown("""
<div style="
    text-align:center;
    color:#a77a8d;
    font-size:12px;
    padding:12px;
">
    🏡 EVİM | Haftalık Görev Dağılım ve Takip Sistemi
</div>
""", unsafe_allow_html=True)
