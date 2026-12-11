# skills

Claude 用のスキルを管理するリポジトリ。ここが正で、claude.ai にはプラグインマーケットプレイスとして取り込む。

| スキル | 使う場面 |
| --- | --- |
| [tech-doc-writing](skills/tech-doc-writing/SKILL.md) | 手順書、リファレンス、障害報告、リリースノート、設計メモなど、決まったことを書く技術文書 |
| [product-spec-drafting](skills/product-spec-drafting/SKILL.md) | 未決が多い企画・設計文書の初版。論点を出して企画者に決めてもらう |
| [skill-creator](skills/skill-creator/SKILL.md) | このリポジトリにスキルを追加・更新する |

claude.ai 以外のエージェントで使うときは、スキルのフォルダをそのエージェントのスキルディレクトリにコピーする（例: `cp -R skills/tech-doc-writing ~/.claude/skills/`）。置き場所と読み込み方はエージェントごとに違うので、各ドキュメントで確かめる。

## 構成

```
skills/<name>/
├── SKILL.md                  # スキル本体
└── evals/
    ├── <case>/               # 出力の評価ケース。`claude plugin eval` が読む形式
    │   ├── prompt.md         # 実行設定とユーザーの入力
    │   ├── case.yaml         # 期待する結果の説明
    │   └── graders/NN-*.md   # 判定文。1 ファイル 1 項目
    └── trigger-queries.json  # description で正しく起動するかの評価クエリ
scripts/
└── validate_skills.py        # 静的検査
.claude-plugin/
└── marketplace.json          # claude.ai・Claude Code に配布するプラグインの定義
```

## スキルを直す手順

1. `skills/<name>/SKILL.md` を編集する。新しく作る場合、`name` はフォルダ名と同じ kebab-case にし、`description` には何をするかといつ使うかを書く。補助ファイルはスキルのフォルダ内に置き、相対パスで参照する。
2. 振る舞いを変えたなら、その振る舞いを確かめるケースを `evals/` に足すか、既存の判定文を直す。
3. 静的検査を通す。

   ```sh
   pip install pyyaml
   python3 scripts/validate_skills.py
   ```

4. PR を出す。
5. マージ後、claude.ai に反映する（下記）。

## テスト

テストは 3 層ある。上ほど安く、毎回実行する。

| 層 | 確かめること | 実行 | コスト |
| --- | --- | --- | --- |
| 静的検査 | frontmatter の形式、name とフォルダ名の一致、本文が参照するスキルの存在、評価ケースの形式。`evals/` がないスキルは警告のみ | `python3 scripts/validate_skills.py` | なし |
| 出力の評価 | スキルを使ったときに、判定文どおりの文書・質問が出るか | `claude plugin eval` | モデル実行の課金あり |
| 起動の評価 | description を見て、使うべき依頼で起動し、近いが別の依頼で起動しないか | skill-creator の `run_eval.py` | モデル実行の課金あり |

静的検査が拾う例:

- `name` をフォルダ名と違う値にした
- tech-doc-writing の「product-spec-drafting を使う」が、改名で存在しないスキルを指すようになった
- `case.yaml` の `schema_version` を引用符なしで書いた（数値として読まれ、ケースが読み込めなくなる）

### 出力の評価

Claude Code v2.1.269 以降が要る。スキルのフォルダで実行すると、各ケースをスキルあり・なしの両方で実行し、`evals/results/` にレポートを書く。

```sh
cd skills/tech-doc-writing
claude plugin eval . --runs 1 --allow-tools Write,Edit
```

判定文は「スキルなしでは落ち、スキルありで通る」ものにする。どちらでも通る判定文は、スキルの効果を測れていない。結果を見て、差が出ない判定文は書き直す。

### 起動の評価

`trigger-queries.json` は `{"query": ..., "should_trigger": true/false}` の配列。`false` 側には、キーワードは近いが別のスキルを使うべき依頼を入れる（例: tech-doc-writing に対する企画書の依頼）。

skill-creator の `scripts/run_eval.py` / `run_loop.py` に `--eval-set` で渡して使う。description を変えたときに実行する。

## claude.ai への反映

このリポジトリはプラグインマーケットプレイス `na9amura-skills` になっている（`.claude-plugin/marketplace.json`）。tech-doc-writing と product-spec-drafting は、プラグイン `doc-writing` としてまとめて配布する。skill-creator は含めない。

| 対象 | 状態 |
| --- | --- |
| tech-doc-writing | プラグイン `doc-writing` に含める |
| product-spec-drafting | プラグイン `doc-writing` に含める |
| skill-creator | 対象外。claude.ai では Anthropic 提供の skill-creator を使う |

スキルを追加して配布するときは、`marketplace.json` の `skills` に `./skills/<name>` を足す。足さないスキルは配布されない。

### 初回の登録

1. claude.ai の Customize → Plugins で、Add → Add marketplace → Add from a repository を選ぶ。
2. `na9amura/skills` を入力する。
3. 表示されたプラグイン `doc-writing` を Install する。

Claude Code では次のとおり。

```sh
/plugin marketplace add na9amura/skills
/plugin install doc-writing@na9amura-skills
```

### 変更の反映

main にマージしたあと、claude.ai の Customize → Plugins で、マーケットプレイス `na9amura-skills` の Update を押す。`version` を指定していないので、最新のコミットが取り込まれる。
