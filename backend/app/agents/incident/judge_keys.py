"""班機延誤與日期判斷共用的欄位 key 與值（葉子模組，不匯入本專案其他檔案）。

從 `judge.py` 搬出來，讓日期、時數解析等新模組可以用這些常數，而不必反過來匯入 `judge.py`（會循環）。
`judge.py` 仍然轉出這些名字，原本的匯入路徑不變。
"""

THRESHOLD_HOURS = 4
DELAY_HOURS_KEY = "delay_hours"
# 旅客不記得起飛時間，只回答「延誤有沒有滿門檻」（#C）；值由門檻組出，不寫死「4」
DELAY_BAND_KEY = "delay_band"
DELAY_BAND_OVER = f"{THRESHOLD_HOURS} 小時以上"
DELAY_BAND_UNDER = f"未滿 {THRESHOLD_HOURS} 小時"
FIRST_ALT_KEY = "first_alt"
PLANNED_DATE_KEY = "date"  # 共同欄位的事故日期，當作原定起飛日期（Boris 11/07 確認）
ACTUAL_DATE_KEY = "dep_act_date"
# 事故日期是從實際起飛日期推定的（旅客沒說原定起飛日）：記推定出的日期，日期被改掉就不再成立（#451）。
# 跨午夜的延誤可能推錯一天，目前不處理
DATE_INFERRED_KEY = "date_inferred"
DATE_INFERRED_LABEL = "依實際起飛日期推定的事故日"
INFERRED_NOTE = "依實際起飛日期推定事故日"
