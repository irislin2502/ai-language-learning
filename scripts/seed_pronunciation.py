#!/usr/bin/env python3
"""Seed 20 pronunciation practice sentences (English + Japanese) into the DB.

Run from ~/projects/lang-learn-backend/:
    python scripts/seed_pronunciation.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine, Base
from app.models.sentence import Sentence
import app.models  # noqa: F401 — ensure all models registered

Base.metadata.create_all(bind=engine)

PRONUNCIATION_SENTENCES = [
    # English A1
    {
        "language": "en", "level": "A1",
        "text": "Hello, my name is Alice.",
        "reading": None,
        "translation_zh": "你好，我叫艾麗絲。",
        "tags": "pronunciation,greeting,A1",
    },
    {
        "language": "en", "level": "A1",
        "text": "The weather is nice today.",
        "reading": None,
        "translation_zh": "今天天氣很好。",
        "tags": "pronunciation,weather,A1",
    },
    {
        "language": "en", "level": "A1",
        "text": "I would like a glass of water, please.",
        "reading": None,
        "translation_zh": "請給我一杯水。",
        "tags": "pronunciation,food,A1",
    },
    {
        "language": "en", "level": "A1",
        "text": "Where is the nearest bus stop?",
        "reading": None,
        "translation_zh": "最近的公車站在哪裡？",
        "tags": "pronunciation,transport,A1",
    },
    {
        "language": "en", "level": "A2",
        "text": "Could you please speak more slowly?",
        "reading": None,
        "translation_zh": "請你說慢一點好嗎？",
        "tags": "pronunciation,request,A2",
    },
    {
        "language": "en", "level": "A2",
        "text": "I have been studying English for three years.",
        "reading": None,
        "translation_zh": "我學英文已經三年了。",
        "tags": "pronunciation,study,A2",
    },
    {
        "language": "en", "level": "B1",
        "text": "The conference will be held next Monday afternoon.",
        "reading": None,
        "translation_zh": "會議將於下週一下午舉行。",
        "tags": "pronunciation,business,B1",
    },
    {
        "language": "en", "level": "B1",
        "text": "She thoroughly enjoyed the theatrical performance.",
        "reading": None,
        "translation_zh": "她非常享受這場戲劇表演。",
        "tags": "pronunciation,entertainment,B1",
    },
    {
        "language": "en", "level": "B1",
        "text": "The development of artificial intelligence is accelerating rapidly.",
        "reading": None,
        "translation_zh": "人工智慧的發展正在迅速加速。",
        "tags": "pronunciation,technology,B1",
    },
    {
        "language": "en", "level": "B1",
        "text": "I would appreciate your feedback on my presentation.",
        "reading": None,
        "translation_zh": "我很感謝你對我的報告給予回饋。",
        "tags": "pronunciation,professional,B1",
    },
    # Japanese N5
    {
        "language": "ja", "level": "N5",
        "text": "はじめまして、よろしくお願いします。",
        "reading": "はじめまして、よろしくおねがいします。",
        "translation_zh": "初次見面，請多多指教。",
        "tags": "pronunciation,greeting,N5",
    },
    {
        "language": "ja", "level": "N5",
        "text": "今日は天気がいいですね。",
        "reading": "きょうはてんきがいいですね。",
        "translation_zh": "今天天氣真好呢。",
        "tags": "pronunciation,weather,N5",
    },
    {
        "language": "ja", "level": "N5",
        "text": "水をください。",
        "reading": "みずをください。",
        "translation_zh": "請給我水。",
        "tags": "pronunciation,food,N5",
    },
    {
        "language": "ja", "level": "N5",
        "text": "駅はどこですか？",
        "reading": "えきはどこですか？",
        "translation_zh": "車站在哪裡？",
        "tags": "pronunciation,transport,N5",
    },
    {
        "language": "ja", "level": "N5",
        "text": "ゆっくり話してください。",
        "reading": "ゆっくりはなしてください。",
        "translation_zh": "請說慢一點。",
        "tags": "pronunciation,request,N5",
    },
    {
        "language": "ja", "level": "N4",
        "text": "日本語を三年間勉強しています。",
        "reading": "にほんごをさんねんかんべんきょうしています。",
        "translation_zh": "我學日語已經三年了。",
        "tags": "pronunciation,study,N4",
    },
    {
        "language": "ja", "level": "N4",
        "text": "会議は月曜日の午後に行われます。",
        "reading": "かいぎはげつようびのごごにおこなわれます。",
        "translation_zh": "會議將於週一下午舉行。",
        "tags": "pronunciation,business,N4",
    },
    {
        "language": "ja", "level": "N4",
        "text": "先週末、友達と映画を見に行きました。",
        "reading": "せんしゅうまつ、ともだちとえいがをみにいきました。",
        "translation_zh": "上週末和朋友去看了電影。",
        "tags": "pronunciation,leisure,N4",
    },
    {
        "language": "ja", "level": "N3",
        "text": "環境問題は現代社会の重要な課題です。",
        "reading": "かんきょうもんだいはげんだいしゃかいのじゅうようなかだいです。",
        "translation_zh": "環境問題是現代社會的重要議題。",
        "tags": "pronunciation,society,N3",
    },
    {
        "language": "ja", "level": "N3",
        "text": "ご意見をいただければ幸いです。",
        "reading": "ごいけんをいただければさいわいです。",
        "translation_zh": "如能給予意見，將不勝感激。",
        "tags": "pronunciation,professional,N3",
    },
]


def seed_pronunciation_sentences():
    db = SessionLocal()
    try:
        added = 0
        skipped = 0
        for s_data in PRONUNCIATION_SENTENCES:
            # Check if already exists (by text + language)
            existing = db.query(Sentence).filter(
                Sentence.text == s_data["text"],
                Sentence.language == s_data["language"],
            ).first()
            if existing:
                # Ensure pronunciation tag is present
                tags = existing.tags or ""
                if "pronunciation" not in tags:
                    existing.tags = f"{tags},pronunciation" if tags else "pronunciation"
                    db.add(existing)
                skipped += 1
            else:
                sentence = Sentence(**s_data)
                db.add(sentence)
                added += 1
        db.commit()
        print(f"✅ Seeded {added} new pronunciation sentences, {skipped} already existed.")
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_pronunciation_sentences()
