# 公開の手順（v1.0）

発表者が行う手順である。上から順に行う。

## 1. 取り込みと確認

1. `python3 scripts/import_from_research.py` を実行する。最後の行が「判断が要る」でないことを確かめる。
2. `python3 scripts/import_from_research.py --check` を実行する。最後の行が「一致：…」で、終了コードが0であることを確かめる（`echo $?` で 0 が出る）。
3. `python3 scripts/集計.py --stdout` と `python3 scripts/60_数え直し.py` を実行する。60_ の最後に「不一致：0」と「ない：0」が出ることを確かめる。
4. `MANIFEST.md` と `import_log.md` を読む。`import_log.md` と `scripts/sources.json` は公開しない（`.gitignore` に入っている）。

## 2. 公開前の検査の一覧を見る

1. `import_log.md` の節4-4（検査で除いたファイル）を読む。0個でなければ、除くか戻すかを決める。
2. 節5（当たったが除外しなかった文字列）を読む。md5・関数名・時刻・変数名だけであることを確かめる。
3. 節6（製品の内部名を含む行）を読む。除くかどうかを決める。
4. 節7（code/ の中で論文2〜4 の実験に関わる語を含む行）を読む。入れてよいかを決める。

## 3. コミットと push

1. `git status` と変更の一覧を見て、コミットする。`git status` に `import_log.md` と `scripts/sources.json` が出ないことを確かめる。
2. GitHub に空のリポジトリ `japanese-l2-pragmatic-failure-risk` を private で作る。
3. push する。

## 4. 12/7：公開

1. README の連絡先（Issues）が使えるように、GitHub の Settings → General → Features で Issues を有効にする。
2. GitHub の Settings で、リポジトリを public に切り替える。
3. `CITATION.cff` の `date-released` と `CHANGELOG.md` の日付が、公開した日と同じかを確かめる。違えば直してコミットする。
4. タグ `v1.0` を打ち、push する（`git tag v1.0` → `git push origin v1.0`）。

## 5. Zenodo で DOI を発行する

1. Zenodo に GitHub のアカウントでログインし、GitHub の連携の画面でこのリポジトリを ON にする。
2. GitHub で、タグ `v1.0` からリリース `v1.0` を作る。Zenodo が DOI を発行する。
3. DOI を README の「引用」と `CITATION.cff`（最後の行の `# doi:` の `# ` を消して書く）に入れて、コミットする。
4. タグ `v1.0.1` を打ち、push する。

## 6. QR コード（研究フォルダ側の作業）

1. URL `https://github.com/NatsukiNateYamashita/japanese-l2-pragmatic-failure-risk` の QR コードを作る。
2. スライド25と配布資料に入れる。
