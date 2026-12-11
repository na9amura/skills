---
tags: [tech-doc-writing]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

この README の「セットアップ」節を直して。

```
## セットアップ
1. Node 16 を入れる
2. `npm install`
3. `npm run dev` で起動

**追記（2026/10）**: Node 16 はサポート切れなので Node 20 を使ってください。
**追記（2026/11）**: npm ではなく pnpm に移行しました。`pnpm install` / `pnpm dev` を使ってください。npm を使うと lockfile が壊れます。以前の手順は wiki 参照。
```
