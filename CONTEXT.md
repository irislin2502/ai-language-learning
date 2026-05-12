# P004 語言學習後端 — CONTEXT.md

> 此文件記錄重要決策、外部設定狀態、注意事項。所有 agents 執行前必須讀取。
> 最後更新：2026-04-27

## .env 已設定的 key（值已隱藏）
- SECRET_KEY ✅
- ALGORITHM ✅
- ACCESS_TOKEN_EXPIRE_MINUTES ✅
- DATABASE_URL ✅
- AUDIO_DIR ✅


## 對話中的重要決策
- 2026-04-28：Flutter App baseUrl 改為 https://lang-learn.pawforgestudio.com/api/v1（Cloudflare Tunnel，pawforgestudio-apps，port 8200）
- 2026-04-28：後端需開機自動啟動（目前尚未設 systemd）
- 2026-04-28：systemd 已設定（lang-learn-backend.service）並更新 port 為 8200，由 systemd 管理（Inspector auto-fix）

## ASR 真實整合測試狀態
- 2026-05-03（Critic 建議）：`/api/v1/practice/score` 端點的所有測試目前均為 mock ASR（`score_pronunciation` 被 patch），ASR 真實整合路徑尚未端對端覆蓋。
- ✅ 2026-05-03（commit f9fd9d39）：ASR 真實整合測試已完成（tests/test_asr_integration.py，202 行，202 lines added）。測試涵蓋邊際案例（噪音/超長/多語言），以 pytest mark 標記 `@pytest.mark.integration` 供 CI 選擇性執行。
- 原因：CI 環境中 Whisper 不可用，真實語音轉文字需要完整模型載入（>1GB），不適合放入單元測試。
- 決策：ASR 真實整合測試 ✅ 已完成（tests/test_asr_integration.py）；Whisper 模型環境或 staging server 可執行完整測試；上線前需手動驗證 score 端點接收真實音頻後的回傳。
- 風險等級：低（mock 已覆蓋邏輯路徑；ASR 依賴 Whisper 外部服務，若服務異常前端會收到 500 並顯示錯誤）。


## Phase 6 完成狀態（2026-05-10）
- ✅ Task 6-1：`POST /api/v1/pronunciation/score` 端點（Whisper API + SequenceMatcher）+ 10 tests
- ✅ Task 6-2：Flutter 發音練習畫面完成（pronunciation_practice_screen.dart），錄音→評分→視覺化
- ✅ Task 6-3：20 筆發音練習種子資料（英/日 A1-B1/N5-N3），`GET /api/v1/pronunciation/sentences`
- 後端：systemd 管理（lang-learn-backend.service），port 8200，**116 tests passed, 6 skipped**
- **待辦（Phase 6 後）**：OpenAI API Key 到位後執行真實 WAV 整合測試（similarity > 0.8）
