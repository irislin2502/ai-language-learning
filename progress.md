# P004 — 語言學習網站 進度記錄

> 最後更新：2026-05-08（Inspector — 例行更新日期；Phase 5 記錄至 2026-05-04 最新）

---

## Phase 1 ✅ 完成

- FastAPI 後端（port 8001，JWT 認證）
- 196 個單字（英文 A1-B2 + 日文 N5-N3）
- 10 套課程、30 個課節
- SM-2 間隔重複（SRS）
- Edge TTS 語音生成
- Whisper 發音評分（ASR）
- Vue 3 前端（Auth / Dashboard / Vocab / Review / Lessons / Progress 頁面）
- Pinia stores、blob 修復、發音練習整合

---

## Phase 2 🔄 進行中

### 已完成任務

- [x] Task 2-1：前端啟動環境確認（node_modules 齊全，vite 正常）
- [x] Task 2-2：登入/註冊流程端對端驗證（FormData + JWT 儲存完整）
- [x] Task 2-3：端對端功能測試（9/10 端點通過，Builder 2026-04-20）
- [x] Task 2-4：Dashboard 頁面完善（streak、due_count、lang toggle、continue buttons 全部實作）
- [x] Task 2-5：單字庫頁面完善（語言切換、等級篩選、狀態篩選、TTS 播放按鈕、SRS 熟悉度標籤）— **搜尋框尚未實作**
- [x] Task 2-6：SRS 複習頁面完善（卡片翻轉、Again/Hard/Good/Easy、TTS 播放、錄音評分整合）

### 待完成任務

- [x] Task 2-7：課程/課節頁面完善（進度條、完成按鈕、加入 SRS 佇列）— 後端 `POST /lessons/{id}/complete` + `POST /vocab/srs-add`、前端 Lessons.vue + LessonDetail.vue + lesson store（Builder 2026-04-21）
- [x] Task 2-8：進度頁面完善（月曆視圖）— 後端 `GET /progress/calendar` + 前端 Progress.vue 月曆元件（Builder 2026-04-21）
- [x] Task 2-5（補強）：Vocab.vue 搜尋框（模糊搜尋，400ms debounce）（Builder 2026-04-21）
- [x] Task 2-9（後端補強）：pytest 測試覆蓋率補強（calendar / complete / srs-add 端點測試）— 39 tests, 100% pass（Inspector 2026-04-22）
- [x] Task 2-11：備考專區後端 API（ExamQuestion/MockExam model、備考課程 API、TOEIC/JLPT N5 種子資料）— Builder 2026-04-22
- [x] Task 2-11（補強）：備考專區 pytest 測試（7 tests，exam endpoints 完整覆蓋，共 46 tests 100% pass）— Inspector 2026-04-23
- [x] Task 2-11（前端修復）：備考專區 TypeScript 型別錯誤修復（AxiosResponse unwrap，build 通過）— Inspector 2026-04-23
- [x] Task 2-9（streak 測試補強）：新增 `/progress/streak` endpoint 的 pytest 測試（2 tests，48 tests 100% pass）— Inspector 2026-04-24

---

## 已知問題 / 注意事項

- ROADMAP.md Task 2-3 中提及多個不存在的端點，已由 Inspector（2026-04-20）更正：
  - `GET /api/v1/vocab?lang=` → `GET /api/v1/vocab/words?language=`
  - `GET /api/v1/vocab/{id}/audio` → `POST /api/v1/practice/tts`
  - `POST /api/v1/practice/submit` → `POST /api/v1/vocab/review`
  - `POST /api/v1/practice/pronunciation` → `POST /api/v1/practice/score`
  - `GET /api/v1/progress/summary` → `GET /api/v1/progress/dashboard`
- ~~後端 `app/services/asr.py` 使用 `asyncio.get_event_loop()`（Python 3.10+ 已棄用）~~
  → **已修復**（Dispatcher 2026-04-18 commit 47d8b38，已改用 `asyncio.get_running_loop()`）
- ~~`vocab.py` review 端點有未使用的 `existing_ids` 變數~~
  → **已修復**（Inspector 2026-04-20，dead code 清除）
- ~~文件中 Vite dev server port 記錄為 5174~~
  → **已修復**（Inspector 2026-04-20，更正為 5173，與 vite.config.ts 一致）
- CORS 設定已使用 `allow_origins=["*"]`，已符合 Task 2-9 要求
- 發音評分 API（`/api/v1/practice/score`）已回傳 `score`（相似度百分比）+ `feedback` + `transcribed`，符合 Task 2-9 要求
- **韓文資料補種問題**：seed.py 原有全局 early-return bug，導致 KO 詞彙/課程在 EN+JA 已存在時不被載入。
  → **已修復**（Inspector 2026-04-24，改為逐語言檢查；手動補種 53 詞 + 5 課程）
- ~~**後端 uvicorn stale**：PID 15951 啟動於 2026-04-23 03:43~~
  → **已解決**（systemd 已重啟 lang-learn-backend.service，PID 273 自 2026-04-25 00:10 起執行，含所有最新端點；53 tests 100% pass）

---

## Phase 3 ✅ 完成

### 已完成任務

- [x] Task 3-1（PWA 支援）：vite-plugin-pwa + manifest.json + icons（192/512）+ NetworkFirst API cache（Builder 2026-04-24）
- [x] Task 3-2（韓文支援）：前後端韓文語言切換（Builder 2026-04-25）；後端新增 ko-KR TTS（SunHi/InJoon）；補種 53 詞 + 5 課程（Inspector 2026-04-24 修復 seed bug）

### 已完成（補記）

- [x] Task 3-3：Flutter App Phase 1（flutter analyze 0, APK build 成功）— Builder 2026-04-26
- [x] Task 3-4：遊戲化 XP + 連擊後端（94 tests 100% pass）— Builder 2026-04-26
- [x] Task 3-5：遊戲化前端頁面（Gamification.vue + 路由 + 導覽）— Builder 2026-04-26
- [x] Task 3-6：Flutter 遊戲化整合（成就頁面 + 每日打卡 + 底部導覽）— Builder 2026-04-26
- [x] Task 3-7：Flutter 句子 SRS 複習畫面（sentence_review_screen + provider + 路由）— Builder 2026-04-26

### 待完成任務

- [x] Task 3-8（AI 對話練習）：後端 conversation.py 完成，無 API key 時優雅降級（不返回 503）— Director 2026-04-27
  - 待完成：前端 Conversation.vue 串接（已存在，需確認功能完整）、GPT-4 API key 取得後啟用完整 AI 回應


- [ ] Task 3-9（待規劃）：AI 對話功能完整啟用（需 OpenAI API key）

---

## Phase 4 ✅ 完成（2026-04-27）

### 已完成任務

- [x] Sentence SRS 前端（Sentence.vue + 路由整合）— Builder 2026-04-26
- [x] AI 對話前端（Conversation.vue 完整串接後端）— Builder 2026-04-26
- [x] 遊戲化前端（Gamification.vue 頁面完整）— Builder 2026-04-26
- [x] Flutter 遊戲化整合（成就 + 每日打卡）— Builder 2026-04-26
- [x] Flutter 句子 SRS 畫面（sentence_review_screen）— Builder 2026-04-26
- [x] Flutter 韓文支援 + 搜尋功能 — Builder 2026-04-27
- [x] Flutter Settings 頁面 — Builder 2026-04-27
- [x] Flutter 每日學習目標設定 — Builder 2026-04-27
- [x] Flutter AI 對話練習畫面（conversation_screen）— Builder 2026-04-27
- [x] 訂閱付費系統（in_app_purchase）— Builder 2026-04-27
- [x] Flutter Play Store 上架準備（Release Keystore + 簽名 + ProGuard，Release APK 54.6MB）— Builder 2026-04-27

## 現況（2026-04-28）

⛔ **外部阻塞**：Phase 4 全部完成，待 Iris 提供 Google Play 帳號完成上架
- 後端：systemd 管理（lang-learn-backend.service），port 8200，101 tests 100% pass
- 前端：localhost:5173，功能完整
- Cloudflare Tunnel：lang-learn.pawforgestudio.com → localhost:8200

---

## Phase 5 🔄 後續修補（2026-04-28 後）

### 已完成任務

- [x] conversation endpoint 加入 slowapi rate limit（20 req/min per user）— Builder 2026-04-29
- [x] 自訂 429 handler 加入 retry_after 欄位 + /health 回傳 ai_available 狀態 — Builder 2026-04-29
- [x] ASR 真實整合測試標記待補（Critic 建議，記錄於 CONTEXT.md）— Builder 2026-05-03
- [x] 新增 ASR 真實整合測試計劃及觸發條件至 ROADMAP.md — Builder 2026-05-03
- [x] 後端 README 更正 port 8001 → 8200 — Inspector 2026-05-03
- [x] 後端 README 補記 conversation rate limit 說明 — Inspector 2026-05-03
- [x] review API 支援 level/mode 篩選參數 — Builder 2026-05-04
- [x] 修復 random mode 全表排序問題，改用 Python 側隨機抽樣 — Builder 2026-05-04
- [x] 新增 ASR 邊際案例測試（噪音/超長/多語言，3 tests）— Builder 2026-05-04（共 104 passed, 6 skipped）
- [x] 前端：Conversation.vue 無 OpenAI Key 時顯示「AI 即將上線」banner — Builder 2026-05-03
- [x] 前端：429 rate limit error message with retry countdown — Builder 2026-05-03
- [x] 前端：新增複習 Session 設定畫面（語言/難度/模式/卡片數）— Builder 2026-05-04

## 現況（2026-05-04）

⛔ **外部阻塞**：待 Iris 提供 Google Play 帳號完成上架
- 後端：systemd 管理（lang-learn-backend.service），port 8200，**104 tests passed, 6 skipped**
- 前端：localhost:5173，功能完整（含複習設定畫面、Rate limit UX、AI banner）
- Cloudflare Tunnel：lang-learn.pawforgestudio.com → localhost:8200
- ASR 真實整合測試：待 staging server 或 Whisper 模型可用後執行（見 ROADMAP.md）

---

## Phase 6 ✅ 發音評估 MVP（2026-05-09 至 2026-05-10）

### 已完成任務

- [x] Task 6-1：後端 `POST /api/v1/pronunciation/score` 端點強化（Whisper API + SequenceMatcher，transcription/similarity_score/error_tokens/feedback）— Builder 2026-05-09
- [x] Task 6-1：`tests/test_pronunciation.py` — 10 tests (mock Whisper API) ✅
- [x] Task 6-2：Flutter 發音練習畫面（pronunciation_practice_screen.dart，錄音→評分→score 圖表→error heatmap）— Builder 2026-05-10
- [x] Task 6-2：`app_router.dart` 新增 `/pronunciation` 路由 + `main_scaffold.dart` 底部導航加入「發音」Tab ✅
- [x] Task 6-3：種子資料 20 筆英文/日文目標句子（scripts/seed_pronunciation.py，18 新增 + 2 已存在）— Builder 2026-05-10
- [x] Task 6-3：`GET /api/v1/pronunciation/sentences` — 依難度返回練習句子清單 ✅
- [x] ROADMAP.md 更新 Phase 6 任務狀態 — Builder 2026-05-10

## 現況（2026-05-10）

⛔ **外部阻塞**：待 Iris 提供 Google Play 帳號完成上架
- 後端：systemd 管理（lang-learn-backend.service），port 8200，**114 tests passed, 6 skipped**
- 前端：localhost:5173，功能完整（含發音練習、複習設定畫面、Rate limit UX、AI banner）
- Flutter App：發音評估 MVP 完成（錄音→評分→視覺化回饋），flutter analyze 0 issues
- Cloudflare Tunnel：lang-learn.pawforgestudio.com → localhost:8200
- ASR 真實整合測試：待 staging server 或 OpenAI API Key 到位後執行（見 ROADMAP.md）

---

## Phase 6 後續補強（2026-05-11）

### 已完成任務

- [x] 每日學習目標 + 連擊徽章系統：後端 `GET /api/v1/progress/today`（今日單詞數 + XP）+ 2 tests — Builder 2026-05-11
- [x] README.md 補記 `/progress/today` 端點 — Inspector 2026-05-12

## 現況（2026-05-12）

⛔ **外部阻塞**：待 Iris 提供 Google Play 帳號完成上架
- 後端：systemd 管理（lang-learn-backend.service），port 8200，**116 tests passed, 6 skipped**
- 前端：localhost:5173，功能完整（含發音練習、複習設定畫面、Rate limit UX、AI banner）
- Flutter App：發音評估 MVP + 每日目標/連擊徽章 完成
- Cloudflare Tunnel：lang-learn.pawforgestudio.com → localhost:8200
- ASR 真實整合測試：待 staging server 或 OpenAI API Key 到位後執行（見 ROADMAP.md）
