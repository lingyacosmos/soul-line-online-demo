# Public Release Checklist

- [ ] `DISCORD_TOKEN`、伺服器／頻道／管理員 ID 不在版控內。
- [ ] `data/demo.db` 與任何正式服 `.db` 未加入 Git。
- [ ] 沒有支付帳號、QR code、私人 webhook URL 或真實玩家資料。
- [ ] `PYTHONPATH=. python -m unittest discover -s tests -v` 全數通過。
- [ ] `python -m compileall soul_line_demo run.py` 通過。
- [ ] `demo_data.json` 與 `demo_data.xlsx` 內容一致。
- [ ] README 已明示 DEMO 權重／掉落率不是正式服設定。
- [ ] Discord Application 使用獨立 DEMO token，不與正式 Bot 共用。
- [ ] 公開前決定授權條款；未決定前維持 all rights reserved。

