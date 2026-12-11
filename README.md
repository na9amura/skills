# skills

Claude 用のスキルを管理するリポジトリ。ここが正で、claude.ai のアカウントスキルにはここから反映する。

| スキル | 使う場面 |
| --- | --- |
| [tech-doc-writing](skills/tech-doc-writing/SKILL.md) | 手順書、リファレンス、障害報告、リリースノート、設計メモなど、決まったことを書く技術文書 |
| [product-spec-drafting](skills/product-spec-drafting/SKILL.md) | 未決が多い企画・設計文書の初版。論点を出して企画者に決めてもらう |
| [skill-creator](skills/skill-creator/SKILL.md) | このリポジトリにスキルを追加・更新する |

claude.ai 以外のエージェントで使うときは、スキルのフォルダをそのエージェントのスキルディレクトリにコピーする（例: `cp -R skills/tech-doc-writing ~/.claude/skills/`）。置き場所と読み込み方はエージェントごとに違うので、各ドキュメントで確かめる。

## 構成

```
skills/<name>/
├── SKILL.md                  # スキル本体。claude.ai に上げるのはこのフォルダ（evals/ を除く）
└── evals/
    ├── <case>/               # 出力の評価ケース。`claude plugin eval` が読む形式
    │   ├── prompt.md         # 実行設定とユーザーの入力
    │   ├── case.yaml         # 期待する結果の説明
    │   └── graders/NN-*.md   # 判定文。1 ファイル 1 項目
    └── trigger-queries.json  # description で正しく起動するかの評価クエリ
scripts/
├── validate_skills.py        # 静的検査。CI で PR ごとに実行
└── package_skill.sh          # アップロード用 zip を dist/ に作る
```

## スキルを直す手順

1. `skills/<name>/SKILL.md` を編集する。新しく作る場合、`name` はフォルダ名と同じ kebab-case にし、`description` には何をするかといつ使うかを書く。補助ファイルはスキルのフォルダ内に置き、相対パスで参照する。
2. 振る舞いを変えたなら、その振る舞いを確かめるケースを `evals/` に足すか、既存の判定文を直す。
3. 静的検査を通す。

   ```sh
   pip install pyyaml
   python3 scripts/validate_skills.py
   ```

4. PR を出す。CI（`.github/workflows/validate-skills.yml`）が同じ検査を実行する。
5. マージ後、claude.ai に反映する（下記）。

## テスト

テストは 3 層ある。上ほど安く、毎回実行する。

| 層 | 確かめること | 実行 | コスト |
| --- | --- | --- | --- |
| 静的検査 | frontmatter の形式、name とフォルダ名の一致、本文が参照するスキルの存在、評価ケースの形式。`evals/` がないスキルは警告のみ | `python3 scripts/validate_skills.py`（CI で自動） | なし |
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
claude plugin eval . --allow-tools Write,Edit,Bash
```

判定文は「スキルなしでは落ち、スキルありで通る」ものにする。どちらでも通る判定文は、スキルの効果を測れていない。結果を見て、差が出ない判定文は書き直す。

### 起動の評価

`trigger-queries.json` は `{"query": ..., "should_trigger": true/false}` の配列。`false` 側には、キーワードは近いが別のスキルを使うべき依頼を入れる（例: tech-doc-writing に対する企画書の依頼）。

skill-creator の `scripts/run_eval.py` / `run_loop.py` に `--eval-set` で渡して使う。description を変えたときに実行する。

## claude.ai への反映

claude.ai のアカウントスキルはこのリポジトリと自動では同期しない。マージ後に手で上げる。

```sh
scripts/package_skill.sh tech-doc-writing   # dist/tech-doc-writing.zip ができる
```

claude.ai のスキル設定で、同名のスキルにこの zip をアップロードする。

SKILL.md だけの変更なら、Claude に「リポジトリの skills/<name>/SKILL.md の内容でアカウントスキルを更新して」と頼む方法もある。保存前にレビューカードで差分を確認できる。
