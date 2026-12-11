---
tags: [tech-doc-writing]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

来週から当番に入る人向けに、ステージング環境で DB マイグレーションが途中で失敗したときの復旧手順書を書いて。Slack で集めたメモを貼るので、Markdown で。

- 先月 2 回起きた。1 回目は担当者が 3 時間かけて直した。大変だった
- 原因はたぶんロック待ちのタイムアウト（誰も確かめていない）
- 復旧: `bin/rails db:migrate:status` で down のバージョンを確認 → `schema_migrations` から該当行を手で消す → `bin/rails db:migrate` を再実行
- 本番では絶対にやらないこと。本番で起きたら #sre-oncall に連絡
- 前は手順書が Confluence にあったけど古い（https://example.atlassian.net/wiki/old-runbook）
- 再実行の前に、途中まで作られたテーブルやカラムが残ってないか確認したほうがいいかも
