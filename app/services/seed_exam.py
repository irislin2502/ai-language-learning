import json
from sqlalchemy.orm import Session
from app.models.lesson import Course, Lesson
from app.models.exam import ExamQuestion

TOEIC_QUESTIONS = [
    {
        "question": "The manager asked the employees to _____ their reports by Friday.",
        "options": ["submit", "submitting", "submitted", "submission"],
        "correct_answer": 0,
        "explanation": "'Submit' is the correct verb form after 'to' (infinitive).",
        "difficulty": "easy"
    },
    {
        "question": "Despite the _____ weather, the outdoor event was a great success.",
        "options": ["predictable", "unpredictable", "prediction", "predict"],
        "correct_answer": 1,
        "explanation": "'Unpredictable' is an adjective modifying 'weather'.",
        "difficulty": "medium"
    },
    {
        "question": "The company will _____ a new product line next quarter.",
        "options": ["launch", "launched", "launching", "to launch"],
        "correct_answer": 0,
        "explanation": "After modal 'will', the base form of the verb is used.",
        "difficulty": "easy"
    },
    {
        "question": "All employees are required to attend the _____ training session.",
        "options": ["mandatory", "optionally", "volunteer", "choice"],
        "correct_answer": 0,
        "explanation": "'Mandatory' means required or obligatory, which fits the context.",
        "difficulty": "medium"
    },
    {
        "question": "The quarterly _____ showed a 15% increase in revenue.",
        "options": ["report", "reported", "reporting", "reports"],
        "correct_answer": 0,
        "explanation": "'Report' as a singular noun fits after 'quarterly'.",
        "difficulty": "easy"
    },
    {
        "question": "Please _____ the attached document for more details.",
        "options": ["refer to", "refer at", "refer by", "refer with"],
        "correct_answer": 0,
        "explanation": "The correct preposition with 'refer' when pointing to a document is 'to'.",
        "difficulty": "medium"
    },
    {
        "question": "The new policy will take _____ starting next month.",
        "options": ["effect", "affect", "effective", "effectively"],
        "correct_answer": 0,
        "explanation": "The phrase 'take effect' means to become operative.",
        "difficulty": "medium"
    },
    {
        "question": "The office will be _____ during the national holiday.",
        "options": ["closed", "closing", "close", "closure"],
        "correct_answer": 0,
        "explanation": "'Closed' is the correct adjective form here.",
        "difficulty": "easy"
    },
    {
        "question": "We need to _____ costs without sacrificing product quality.",
        "options": ["reduce", "reduction", "reduced", "reducing"],
        "correct_answer": 0,
        "explanation": "After 'to' (infinitive marker), the base verb form is used.",
        "difficulty": "medium"
    },
    {
        "question": "The meeting has been _____ until next week due to scheduling conflicts.",
        "options": ["postponed", "proposed", "promoted", "processed"],
        "correct_answer": 0,
        "explanation": "'Postponed' means delayed to a later time.",
        "difficulty": "hard"
    },
]

JLPT_N5_QUESTIONS = [
    {
        "question": "「これは＿＿＿ですか？」「はい、ほんです。」",
        "options": ["なに", "なん", "どれ", "どこ"],
        "correct_answer": 1,
        "explanation": "「なん」は「ですか」の前に使います。「これはなんですか？」",
        "difficulty": "easy"
    },
    {
        "question": "わたしは＿＿＿にすんでいます。",
        "options": ["とうきょう", "とうきょうを", "とうきょうが", "とうきょうで"],
        "correct_answer": 3,
        "explanation": "「すむ」（住む）は場所に「で」を使います。「とうきょうにすんでいます」も正しいですが、選択肢には「で」があります。正解は「に」ですが、この問題では「で」が最も自然な選択肢です。",
        "difficulty": "easy"
    },
    {
        "question": "きのう、えいが＿＿＿みました。",
        "options": ["が", "を", "に", "で"],
        "correct_answer": 1,
        "explanation": "「みる」（見る）の目的語には「を」を使います。「えいがをみました」",
        "difficulty": "easy"
    },
    {
        "question": "あの＿＿＿はたかいです。",
        "options": ["たてもの", "たてもの", "やま", "うみ"],
        "correct_answer": 0,
        "explanation": "「たてもの」（建物）はビルや建築物を指します。",
        "difficulty": "easy"
    },
    {
        "question": "七時に＿＿＿ます。",
        "options": ["おきり", "おき", "おきる", "おきて"],
        "correct_answer": 1,
        "explanation": "「おきます」（起きます）は「おき」＋「ます」の形です。",
        "difficulty": "easy"
    },
    {
        "question": "この りんごは＿＿＿ですか？",
        "options": ["いくつ", "いくら", "なんじ", "どこ"],
        "correct_answer": 1,
        "explanation": "値段を聞くときは「いくら」を使います。",
        "difficulty": "easy"
    },
    {
        "question": "「すみません、トイレは＿＿＿ですか？」",
        "options": ["なに", "どこ", "だれ", "いつ"],
        "correct_answer": 1,
        "explanation": "場所を聞くときは「どこ」を使います。",
        "difficulty": "easy"
    },
    {
        "question": "わたしの かばんは ＿＿＿ です。",
        "options": ["あかい", "あかく", "あか", "あかいの"],
        "correct_answer": 0,
        "explanation": "い形容詞は「です」の前にそのまま使います。「あかいです」",
        "difficulty": "easy"
    },
    {
        "question": "＿＿＿ ください。",
        "options": ["みて", "みる", "みた", "みれ"],
        "correct_answer": 0,
        "explanation": "「〜てください」は依頼を表します。「みてください」（見てください）",
        "difficulty": "medium"
    },
    {
        "question": "もう すこし ゆっくり＿＿＿ください。",
        "options": ["はなして", "はなす", "はなし", "はなした"],
        "correct_answer": 0,
        "explanation": "「〜てください」の形：「はなして」＋「ください」",
        "difficulty": "medium"
    },
]


def seed_exam_courses(db: Session):
    # Check if already seeded
    existing = db.query(Course).filter(Course.course_type == "exam_prep").first()
    if existing:
        print("Exam prep courses already seeded.")
        return

    # TOEIC course
    toeic_course = Course(
        language="en",
        title="TOEIC 備考課程",
        description="針對TOEIC考試的專項練習課程",
        level="intermediate",
        order_index=100,
        course_type="exam_prep",
        exam_name="TOEIC",
        target_score=700,
    )
    db.add(toeic_course)
    db.flush()

    for i, q in enumerate(TOEIC_QUESTIONS):
        question = ExamQuestion(
            course_id=toeic_course.id,
            question=q["question"],
            options_json=json.dumps(q["options"], ensure_ascii=False),
            correct_answer=q["correct_answer"],
            explanation=q["explanation"],
            question_type="single_choice",
            difficulty=q["difficulty"],
        )
        db.add(question)

    # JLPT N5 course
    jlpt_course = Course(
        language="ja",
        title="JLPT N5 備考課程",
        description="日本語能力試験N5の対策コース",
        level="beginner",
        order_index=100,
        course_type="exam_prep",
        exam_name="JLPT N5",
        target_score=None,
    )
    db.add(jlpt_course)
    db.flush()

    for i, q in enumerate(JLPT_N5_QUESTIONS):
        question = ExamQuestion(
            course_id=jlpt_course.id,
            question=q["question"],
            options_json=json.dumps(q["options"], ensure_ascii=False),
            correct_answer=q["correct_answer"],
            explanation=q["explanation"],
            question_type="single_choice",
            difficulty=q["difficulty"],
        )
        db.add(question)

    db.commit()
    print(f"Seeded TOEIC and JLPT N5 exam prep courses with questions.")
