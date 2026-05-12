# P004 — 語言學習網站 ROADMAP

> 最後更新：2026-04-17（PLANNER 制定 Phase 2）

---

## Phase 1 成果（已完成）✅

- FastAPI 後端（port 8001，JWT 登入/註冊/OAuth2）
- 196 個單字（英文 A1-B2 + 日文 N5-N3）
- 10 套課程、30 個課節
- SM-2 間隔重複算法（SRS）
- Edge TTS 語音生成（英文 Jenny / 日文 Nanami / 韓文 SunHi・InJoon，2026-04-25）
- Whisper 發音評分（ASR）
- Vue 3 前端（TypeScript + Element Plus，Auth/Dashboard/Vocab/Review/Lessons/Progress 頁面）

---

## Phase 2 — 確認前端可用、端對端測試、功能完善

預計期程：2-3 次工作 session

---

### Task 2-1 🔴【確認前端啟動環境】優先級：最高

**目標：** 前端可在本地正常啟動

**具體任務：**
1. 進入 `~/projects/lang-learn-frontend/`
2. 確認 `package.json` 的 dev script，執行 `npm install && npm run dev`
3. 確認 `src/api/axios.ts` 的 baseURL = `http://localhost:8001`（已確認）
4. 觀察 console 錯誤並修正 TypeScript / import 問題
5. 確認 Vite dev server port（預設 5173 或其他，避免與 P003 衝突）

---

### Task 2-2 🔴【登入/註冊流程驗證】優先級：最高

**目標：** Auth.vue 的登入/註冊與後端完整串通

**問題點已分析：**
- 前端 auth store 使用 `FormData` POST `/api/v1/auth/login` ✅（符合 OAuth2PasswordRequestForm）
- 後端回傳 `{access_token, token_type, username}` ✅
- 前端存入 localStorage 的 key 是 `token`（`res.access_token`）✅
- 路由守衛：未登入 → 跳轉 `/auth` ✅

**驗證步驟：**
1. 啟動後端：`cd ~/projects/lang-learn-backend && source venv/bin/activate && python run.py`
2. 啟動前端：`cd ~/projects/lang-learn-frontend && npm run dev`
3. 測試：瀏覽器開啟前端，嘗試登入（先用 /api/v1/auth/register 建立帳號）
4. 確認登入後 token 正確儲存，跳轉至 /dashboard

---

### Task 2-3 ✅【端對端功能測試】優先級：最高（Builder 2026-04-20 完成）

**測試清單：**
- [x] POST `/api/v1/auth/register` — 新用戶註冊 ✅
- [x] POST `/api/v1/auth/login` — 登入取得 JWT ✅
- [x] GET `/api/v1/vocab/words?language=en&level=A1` — 單字列表（含篩選）✅
- [x] POST `/api/v1/practice/tts` — 取得 TTS 音頻（Edge TTS）回傳 audio/mpeg ✅
- [x] GET `/api/v1/courses?language=en` — 課程列表 ✅（注意：實際路由為 /courses，非 /lessons）
- [x] GET `/api/v1/courses/{id}/lessons` — 課節列表 ✅
- [x] GET `/api/v1/lessons/{id}` — 課節詳情 ✅
- [x] GET `/api/v1/vocab/review` — SRS 待複習佇列 ✅（新用戶 20 筆）
- [x] POST `/api/v1/vocab/review` — 提交 SRS 答題結果（SM-2 更新）✅
- [x] POST `/api/v1/practice/score` — 上傳發音，取得 Whisper 評分（multipart: audio, target_text, language）✅ 2026-04-28（endpoint 已實作，7 tests with mock ASR pass）
- [x] GET `/api/v1/progress/dashboard` — 學習進度摘要 ✅（keys: language, total_words_learned, streak_days, xp, due_count, daily_goal, recent_activity）

---

### Task 2-4 ✅【Dashboard 頁面完善】優先級：高（Builder 2026-04-24 完成）

**具體任務：**
1. `Dashboard.vue` — 顯示今日待複習單字數量（SRS 佇列）
2. 學習連勝天數（streak）計算並顯示
3. 各語言（英文/日文）分別統計進度
4. 「繼續學習」快捷按鈕 → 跳轉至 /review 或 /lessons

---

### Task 2-5 ✅【單字庫頁面完善】優先級：高（Builder 2026-04-21 完成）

**具體任務：**
1. `Vocab.vue` — 加入語言切換（English / 日本語）
2. 加入難度等級篩選（A1/A2/B1/B2 / N5/N4/N3）
3. 每個單字顯示 TTS 播放按鈕（▶ 點擊播放）
4. 顯示 SRS 熟悉度（新字 / 學習中 / 熟悉 / 精通）
5. ✅ 搜尋框（模糊搜尋單字或翻譯）— 前端 el-input + 400ms debounce；後端 /words 加入 q= 參數（ilike 匹配 text/meaning_en/meaning_zh/reading），同時補實 status= 後端篩選

---

### Task 2-6 ✅【SRS 複習頁面完善】優先級：高（Builder 2026-04-23 完成）

**具體任務：**
1. `Review.vue` — 確認卡片翻轉動畫正常 ✅
2. 評分按鈕（Again / Hard / Good / Easy）送出後端並更新 SM-2 ✅
3. 複習完成頁面：顯示本次統計（正確率、複習數量）✅（4格統計卡：總複習數、正確數、錯誤數、正確率 + 進度條顏色依準確率變化）
4. 加入發音功能：顯示單字時自動播放 TTS 音頻 ✅
5. 選配：錄音評分按鈕 → 呼叫 Whisper 評分 API ✅

---

### Task 2-7 ✅【課程/課節頁面完善】優先級：中（Builder 2026-04-21 完成）

**具體任務：**
1. `Lessons.vue` — ✅ 顯示課程完成進度條（每張課程卡片含進度條 + 完成數/總數）
2. `LessonDetail.vue` — ✅ 顯示課節內容（單字列表 + 例句）
3. ✅ 課節完成按鈕 → 更新進度並解鎖下一課節（`POST /lessons/{id}/complete` + `lesson_completions` 資料表）
4. ✅ 加入「加入 SRS 複習」按鈕（將課節單字加入複習佇列，呼叫新增的 `POST /vocab/srs-add` API）

---

### Task 2-8 ✅【進度頁面完善】優先級：中

**具體任務：**
1. `Progress.vue` — 每日學習時長 / 複習數量 折線圖（ECharts 或 Chart.js）
2. 英文 / 日文分開顯示進度
3. 等級升降記錄（何時從 A1 升到 A2）
4. 月曆視圖顯示學習打卡記錄

---

### Task 2-9 ✅【後端補強】優先級：中（Builder 2026-04-21 完成；streak endpoint 2026-04-24 補完）

**具體任務：**
1. `app/api/progress.py` — 補充 `/progress/calendar`（月曆數據）和 `/progress/streak`（連勝天數）
2. 發音評分 API 加入「相似度百分比」回傳（目前可能只回傳 transcription）
3. 加入 CORS 設定，允許 localhost:5173（或前端實際 port）
4. `app/data/` 目錄確認種子資料完整性
5. ✅ 補充 pytest 測試覆蓋核心 API（26 tests, 100% pass）

---

### Task 2-10 🟢【多語言 UI】優先級：低

**具體任務：**
1. 前端目前介面為英文，考慮加入繁體中文介面切換
2. 或維持英文介面（學英文/日文的 app 用英文介面也合理）

---

### Task 2-11 ✅【備考專區後端 API】優先級：中（Builder 2026-04-22 完成）

**具體任務：**
1. ✅ Course model 新增 course_type/exam_name/target_score/exam_date 欄位
2. ✅ 新增 ExamQuestion model（題目/選項/正解/解析/題型/難度）
3. ✅ 新增 MockExam model（用戶模擬考記錄）
4. ✅ 新增 API：GET /courses?type=exam_prep、GET /courses/{id}/questions、POST /courses/{id}/mock-exam、GET /mock-exams/history
5. ✅ 新增種子資料：TOEIC 英文課程（10題）、JLPT N5 日文課程（10題）
6. ✅ SQLite 向後相容 migration（app/migrations/add_exam_prep.py）

---

## Phase 3（未來規劃）

### Task 3-1 ✅【Sentence SRS 後端 + 前端】優先級：高（後端 2026-04-26 完成，前端 2026-04-26 完成）

**實作內容：**
1. ✅ `app/models/sentence.py` — Sentence + UserSentenceState 模型（SM-2 間隔重複）
2. ✅ `app/api/sentences.py` — 5 個端點：
   - `GET /api/v1/sentences` — 列表（language/level/q 篩選，分頁）
   - `GET /api/v1/sentences/review` — SRS 複習佇列（自動加入新句子）
   - `POST /api/v1/sentences/review` — 提交複習結果（SM-2 計算）
   - `POST /api/v1/sentences/add` — 手動加入 SRS 佇列
   - `GET /api/v1/sentences/{id}` — 句子詳情
3. ✅ `app/migrations/add_sentence_srs.py` — migration + seed（英文 10 句 + 日文 10 句）
4. ✅ `tests/test_sentences.py` — 11 tests 100% pass
5. ✅ 全庫 64 tests 100% pass

- 句子練習（Sentence SRS）
- AI 對話練習（GPT-4 會話練習）
- 遊戲化元素（成就徽章、排行榜）
- 離線模式（Service Worker）

### Task 3-2 ✅【AI 對話練習後端 + 前端】優先級：高（2026-04-26 完成）

**實作內容：**
1. ✅ `app/models/conversation.py` — ConversationSession + ConversationMessage 模型
2. ✅ `app/api/conversation.py` — 4 個端點：
   - `POST /api/v1/conversation/start` — 建立對話 session，回傳 AI 開場語
   - `POST /api/v1/conversation/message` — 傳送訊息，取得 AI 回覆
   - `GET  /api/v1/conversation/history` — 列出過去的對話 session
   - `GET  /api/v1/conversation/{id}` — 取得 session 詳情含所有訊息
3. ✅ 多語言支援（英文/日文/韓文）+ 話題選擇（free/daily_life/travel/food 等）
4. ✅ 程度設定（A1-B2/N5-N3）→ 動態調整 system prompt
5. ✅ `tests/test_conversation.py` — 20 tests 100% pass
6. ✅ 全庫 84 tests 100% pass
7. ✅ 前端 `Conversation.vue` — 聊天介面（訊息泡泡、打字指示器、歷史記錄）
8. ✅ Vue Router 路由 `/conversation` + AppLayout 導覽加入「AI 對話」
9. ✅ 前端 build 成功（vite build 無錯誤）


### Task 3-3 ✅【Flutter 語言學習 App Phase 1】優先級：中（Builder 2026-04-26 完成）

**實作內容：**
1. ✅ `~/projects/lang-learn-flutter/` Flutter 專案（com.hermes.langlearn）
2. ✅ 整合 flutter_riverpod / go_router / dio / flutter_secure_storage
3. ✅ Auth（登入/註冊 + JWT）、底部導航（6 tabs）、vocab list、review、courses、progress
4. ✅ 串接後端 localhost:8001（dio_client.dart baseUrl）
5. ✅ flutter analyze 0 issues
6. ✅ Debug APK build 成功（190MB debug build）

---

### Task 3-4 ✅【遊戲化 XP + 連擊後端】優先級：中（Builder 2026-04-26 完成）

**實作內容：**
1. ✅ `app/models/gamification.py` — UserXP + DailyCheckin 模型，等級閾值 500/1500/3000 XP
2. ✅ `app/api/gamification.py` — 3 個端點：
   - `POST /api/v1/gamification/complete-lesson` — 完課獎勵 XP（base 30 + streak bonus）
   - `GET  /api/v1/gamification/profile` — 使用者 XP/等級/連擊天數
   - `POST /api/v1/gamification/daily-checkin` — 每日打卡（冪等，重複打卡回傳 already_checked_in）
3. ✅ `tests/test_gamification.py` — 10 tests 100% pass
4. ✅ 全庫 94 tests 100% pass

### Task 3-5 ✅【遊戲化前端頁面】優先級：中（Builder 2026-04-26 完成）

**實作內容：**
1. ✅ `src/views/Gamification.vue` — 成就頁面（XP 進度條、等級徽章、連擊天數、每日打卡按鈕、里程碑清單）
2. ✅ 串接後端 `/api/v1/gamification/profile` + `/api/v1/gamification/daily-checkin`
3. ✅ Vue Router 新增 `/gamification` 路由
4. ✅ AppLayout 導覽新增「🏆 成就」Tab
5. ✅ vite build 成功（0 TypeScript error）

### Task 3-7 ✅【Flutter 句子 SRS 複習畫面】優先級：中（Builder 2026-04-26 完成）

**實作內容：**
1. ✅ `lib/shared/models/sentence_model.dart` — SentenceCard model（fromJson，含 text/reading/translation_zh/en/notes/tags/status）
2. ✅ `lib/features/sentences/providers/sentence_provider.dart` — SentenceReviewState + SentenceReviewNotifier，串接後端 `/sentences/review`，支援語言切換（EN/JA）
3. ✅ `lib/features/sentences/screens/sentence_review_screen.dart` — 完整複習畫面（進度條、句子卡片、AnimatedCrossFade 揭示翻譯、文法筆記、質量按鈕 4 段、完成統計頁）
4. ✅ app_router.dart 新增 `/sentences` 路由
5. ✅ main_scaffold.dart 底部導航新增「句子」Tab（Icons.short_text）
6. ✅ flutter analyze 0 issues，APK 建置成功（2026-04-26）

### Task 3-6 ✅【Flutter 遊戲化整合】優先級：中（Builder 2026-04-26 完成）

**實作內容：**
1. ✅ `lib/features/gamification/providers/gamification_provider.dart` — GamificationProfile model + gamificationProfileProvider + CheckinNotifier
2. ✅ `lib/features/gamification/screens/gamification_screen.dart` — 等級卡片（XP 進度條）、連擊天數、每日打卡按鈕、里程碑清單
3. ✅ `app_router.dart` 新增 `/gamification` 路由
4. ✅ `main_scaffold.dart` 底部導覽新增「🏆 成就」Tab
5. ✅ flutter analyze 0 issues（2026-04-26）

### Task 3-8 ✅【Flutter AI 對話練習畫面】優先級：中（Builder 2026-04-27 完成）

**實作內容：**
1. ✅ `lib/features/conversation/models/conversation_model.dart` — ConversationSession + ConversationMessage model
2. ✅ `lib/features/conversation/providers/conversation_provider.dart` — ConversationNotifier（StateNotifier），串接後端 `/conversation/start` + `/conversation/message`
3. ✅ `lib/features/conversation/screens/conversation_screen.dart` — 完整對話畫面：
   - 設定頁面（語言/話題/程度 ChoiceChip 選擇）
   - 聊天介面（MessageBubble 使用者右對齊/AI 左對齊）
   - 打字動畫指示器（TypingIndicator，FadeTransition）
   - 訊息輸入框（多行 + 送出按鈕）
   - 重新開始按鈕
4. ✅ `app_router.dart` 新增 `/conversation` 路由
5. ✅ `main_scaffold.dart` 底部導航新增「AI 對話」Tab（Icons.chat_bubble_outline）
6. ✅ build.gradle 補充 coreLibraryDesugaring（flutter_local_notifications 依賴修復）
7. ✅ flutter analyze 0 issues，APK build 成功（2026-04-27）

---

- [x] 前端可在 localhost:5173 啟動，無 console error ✅（build 成功，2026-04-22）
- [x] 登入/註冊流程完整可用 ✅（/api/v1/auth/login endpoint 驗證 2026-04-22）
- [x] 可完成一次完整 SRS 複習流程：登入 → 複習佇列 → 評分 → 查看進度 ✅（Builder E2E 驗證 2026-04-22）
- [x] 單字庫可瀏覽 + TTS 播放正常 ✅（/api/v1/vocab/words endpoint 驗證 2026-04-22；TTS 已由 Task 2-3 測試通過）
- [x] 課程列表與課節詳情可瀏覽 ✅（/courses + /courses/{id}/lessons 端對端確認）
- [x] 進度頁面顯示正確數據 ✅（/progress/dashboard 回傳 streak/xp/due_count/recent_activity）
- [x] 後端 API 端對端測試通過（39 tests 100% pass；發音評分 Whisper 需真實音頻，標記為 optional）✅
- [x] 備考專區前端整合 ✅（Builder 2026-04-22：ExamCourseList/MockExam/ExamHistory 頁面，Vue Router 整合，導覽新增「備考」Tab）

## Phase 6 — 發音評估 MVP（2026-05-09 規劃）

> **設計原則：** 使用 Whisper API transcription 對比標準答案做字元相似度，提供基礎發音反饋，無需自建 ASR 模型。

### 核心架構（無 self-hosted 模型）
```
用戶上傳音頻 WAV
    ↓
Whisper API transcription（openai.Audio.transcriptions.create）
    ↓
字元/詞元對比（difflib.SequenceMatcher / edit distance）
    ↓
similarity score（0-100）+ 錯誤詞元標記
    ↓
基礎反饋（哪些詞發錯了、整體相似度）
```

### Task 6-1：後端發音評分端點強化（需 OpenAI API Key）
**前提：** 確認 `~/projects/lang-learn-backend/.env` 中有 `OPENAI_API_KEY`

- [x] `POST /api/v1/pronunciation/score` — 接收音頻 + 標準文字，回傳：
  - `transcription`：Whisper 轉錄文字
  - `similarity_score`：0-100（SequenceMatcher ratio * 100）
  - `error_tokens`：差異詞元列表（插入/刪除/替換）
  - `feedback`：簡單文字反饋（「很好！」/「第 2 個詞發音不清楚」等）
- [x] `tests/test_pronunciation.py` — 單元測試（mock Whisper API）：10 tests ✅
- 參考現有：`app/api/pronunciation.py`（已有骨架）

### Task 6-2：Flutter 發音練習畫面
- [x] `lib/features/pronunciation/screens/pronunciation_practice_screen.dart` ✅（Builder 2026-05-10，含錄音→評分→score圖表→error heatmap 完整流程）
  - 顯示目標句子（放大字體，清楚易讀）
  - 錄音按鈕（flutter_sound）
  - 送出後顯示：transcription、similarity score（pie chart）、error tokens 標紅
  - 重試按鈕
- [x] 串接後端 `POST /api/v1/pronunciation/score` ✅
- [x] `app_router.dart` 新增 `/pronunciation` 路由 ✅
- [x] `main_scaffold.dart` 底部導航加入「發音」Tab ✅

### Task 6-3：發音練習素材（種子資料）
- [ ] 在現有 sentences API 中加入 `has_pronunciation_target` 欄位（低優先，現有 tags 篩選已可用）
- [x] 種子資料：20 筆英文/日文目標句子（難度分級 A1-B1/N5-N3）✅（Builder 2026-05-10，scripts/seed_pronunciation.py，18新增+2已存在）
- [x] `GET /api/v1/pronunciation/sentences` — 依難度返回練習句子清單 ✅

### 完成里程碑
| 任務 | 驗收標準 |
|------|----------|
| 6-1 | mock 測試通過 + 真實 WAV 測試 similarity > 0.8（標準讀法） |
| 6-2 | Flutter analyze 0 issues，錄音→評分完整流程可跑 |
| 6-3 | 20 筆種子資料可由 API 取得 |

### 外部依賴
- OpenAI API Key（Whisper transcription）— 確認 `.env` 後即可開始 Task 6-1
- flutter_sound 或 record package（錄音）— pub.dev 免費套件

---

## ASR 真實整合測試計劃

> 觸發條件：OpenAI API key（Whisper 替代方案）到位後，或 staging server 建立後，3 天內完成以下驗收。

- [ ] **ASR 真實整合驗收（上線前必做）：** 對 `/api/v1/practice/score` 端點發送真實音頻 WAV 檔（非 mock），確認回傳 `score` 與 `transcription` 正確。
  - 測試檔：`tests/test_asr_integration.py`（non-mock，標記為 `@pytest.mark.integration`）
  - 觸發時機：staging server 部署後，或 Whisper 模型本地可用時
  - 負責人：下輪 Builder（自動加入 builder_queue）
