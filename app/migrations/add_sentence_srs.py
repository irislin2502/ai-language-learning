"""Migration: add sentences and user_sentence_states tables + seed data."""
from sqlalchemy import text
from app.database import engine


SEED_SENTENCES_EN = [
    # A1
    ("en", "A1", "The cat sits on the mat.", None, "貓坐在墊子上。", None, "Basic SVO sentence", "basic"),
    ("en", "A1", "She drinks a cup of coffee every morning.", None, "她每天早上喝一杯咖啡。", None, "Frequency adverb usage", "routine"),
    ("en", "A1", "Where is the nearest bus stop?", None, "最近的公車站在哪裡？", None, "Asking for directions", "travel"),
    ("en", "A2", "I have been studying English for two years.", None, "我已經學英語兩年了。", None, "Present perfect with 'for'", "learning"),
    ("en", "A2", "Could you please speak more slowly?", None, "能請你說得慢一點嗎？", None, "Polite request with modal", "polite"),
    ("en", "B1", "If I had more time, I would travel around the world.", None, "如果我有更多時間，我會環遊世界。", None, "Second conditional", "grammar"),
    ("en", "B1", "Despite the heavy rain, they decided to go hiking.", None, "儘管大雨，他們還是決定去健行。", None, "Contrast connective", "nature"),
    ("en", "B2", "The phenomenon has been widely studied by researchers.", None, "這個現象已被研究人員廣泛研究。", None, "Passive voice + adverb", "academic"),
    ("en", "B2", "She not only speaks English fluently but also writes beautifully.", None, "她不只英語說得流利，還寫得很漂亮。", None, "Correlative conjunction", "skills"),
    ("en", "B1", "He apologized for being late to the meeting.", None, "他為開會遲到道了歉。", None, "Gerund after preposition", "business"),
]

SEED_SENTENCES_JA = [
    # N5
    ("ja", "N5", "毎朝６時に起きます。", "まいあさろくじにおきます。", "我每天早上六點起床。", "I wake up at 6 AM every morning.", "N5 時刻表現", "routine"),
    ("ja", "N5", "これはわたしのかばんです。", None, "這是我的包包。", "This is my bag.", "こそあど指示詞", "basic"),
    ("ja", "N5", "どこへ行きますか。", "どこへいきますか。", "你要去哪裡？", "Where are you going?", "N5 疑問文", "travel"),
    ("ja", "N4", "この映画は見たことがあります。", "このえいがはみたことがあります。", "我看過這部電影。", "I have seen this movie before.", "〜たことがある 経験表現", "experience"),
    ("ja", "N4", "雨が降りそうです。", "あめがふりそうです。", "好像要下雨了。", "It looks like it's going to rain.", "〜そうだ 様態", "weather"),
    ("ja", "N3", "彼女が来るかどうかわかりません。", "かのじょがくるかどうかわかりません。", "我不知道她是否會來。", "I don't know whether she will come.", "〜かどうか 間接疑問", "grammar"),
    ("ja", "N3", "もっと早く起きていれば、電車に乗れたのに。", "もっとはやくおきていれば、でんしゃにのれたのに。", "如果更早起的話，就能趕上電車了。", "If I had woken up earlier, I could have caught the train.", "〜ていれば〜のに 反事実", "regret"),
    ("ja", "N4", "先生に宿題を出すのを忘れてしまいました。", "せんせいにしゅくだいをだすのをわすれてしまいました。", "我忘記交作業給老師了。", "I forgot to submit my homework to the teacher.", "〜てしまう 遺憾", "school"),
    ("ja", "N3", "彼は走るのが得意です。", "かれははしるのがとくいです。", "他擅長跑步。", "He is good at running.", "〜のが得意 能力表現", "skills"),
    ("ja", "N5", "お名前は何ですか。", "おなまえはなんですか。", "您貴姓大名？", "What is your name?", "N5 自己紹介", "greeting"),
]


def run_migration():
    """Create sentence tables and seed data if not present."""
    with engine.connect() as conn:
        # Check if table exists
        result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='sentences'"))
        if result.fetchone():
            print("Migration add_sentence_srs: tables already exist, skipping.")
            return

        # Create sentences table
        conn.execute(text("""
            CREATE TABLE sentences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                language VARCHAR NOT NULL,
                level VARCHAR,
                text VARCHAR NOT NULL,
                reading VARCHAR,
                translation_zh VARCHAR,
                translation_en VARCHAR,
                notes VARCHAR,
                tags VARCHAR
            )
        """))

        # Create user_sentence_states table
        conn.execute(text("""
            CREATE TABLE user_sentence_states (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                sentence_id INTEGER NOT NULL REFERENCES sentences(id),
                ease_factor REAL DEFAULT 2.5,
                interval INTEGER DEFAULT 1,
                repetitions INTEGER DEFAULT 0,
                next_review DATETIME,
                last_reviewed DATETIME,
                status VARCHAR DEFAULT 'new'
            )
        """))

        # Seed English sentences
        for row in SEED_SENTENCES_EN:
            conn.execute(text("""
                INSERT INTO sentences (language, level, text, reading, translation_zh, translation_en, notes, tags)
                VALUES (:language, :level, :text, :reading, :translation_zh, :translation_en, :notes, :tags)
            """), {
                "language": row[0], "level": row[1], "text": row[2], "reading": row[3],
                "translation_zh": row[4], "translation_en": row[5], "notes": row[6], "tags": row[7]
            })

        # Seed Japanese sentences
        for row in SEED_SENTENCES_JA:
            conn.execute(text("""
                INSERT INTO sentences (language, level, text, reading, translation_zh, translation_en, notes, tags)
                VALUES (:language, :level, :text, :reading, :translation_zh, :translation_en, :notes, :tags)
            """), {
                "language": row[0], "level": row[1], "text": row[2], "reading": row[3],
                "translation_zh": row[4], "translation_en": row[5], "notes": row[6], "tags": row[7]
            })

        conn.commit()
    print("Migration add_sentence_srs done: tables created, 20 seed sentences added.")


if __name__ == "__main__":
    run_migration()


def seed_sentences(db):
    """Seed sentences into an existing db session (used in tests)."""
    from app.models.sentence import Sentence
    if db.query(Sentence).count() > 0:
        return
    all_rows = SEED_SENTENCES_EN + SEED_SENTENCES_JA
    for row in all_rows:
        s = Sentence(
            language=row[0], level=row[1], text=row[2], reading=row[3],
            translation_zh=row[4], translation_en=row[5], notes=row[6], tags=row[7]
        )
        db.add(s)
    db.commit()
