# ts-leak-guard

時系列の特徴量パイプラインに潜む **自己汚染（Prefix 違反）** と **着弾遅延の無視** を 1 コマンドで落とす最小チェッカーと再現デモ。

エッジがゼロの完全ランダムデータでも、`center=True` や全期間正規化のようなバグが 1 つ入ると、日付分割バックテスト上では綺麗な右肩上がりが出る。このリポジトリはその現象の再現と、機械的に検出するアサート関数だけを含んでいる。

![Before / After 比較チャート](./before_after.png)

## 10秒で再現する

依存は `numpy` と `pandas` のみ。

```bash
python run_demo.py
```

JSON でパイプしたい場合：

```bash
python run_demo.py --json
```

実行すると標準出力に Before / After の数値と検査ログが出力され、同じディレクトリに `before_after.svg` が生成される。

## 自分の特徴量コードに組み込む

特徴量生成関数 `build_features(df)` をそのまま渡すだけで、末尾に未来行を足したときに過去行が 1bit でも書き換わらないか（Prefix 不変性）を検査できる。

```python
from leak_checker import check_prefix_invariance, check_available_time

report = check_prefix_invariance(build_features, df)
assert report.passed, report.summary

lag_report = check_available_time(df, available_col="available_time", decision_col="decision_time")
assert lag_report.passed, lag_report.summary
```

## ファイル構成

| ファイル | 役割 |
|---|---|
| `synthetic_data.py` | 真の期待値ゼロのランダムウォーク合成データ（`event_time` / `available_time` / `decision_time` 列つき） |
| `pipelines.py` | リーク込みの `build_leaky_features` と、因果修正後の `build_fixed_features` |
| `leak_checker.py` | `check_prefix_invariance` と `check_available_time` |
| `render_chart.py` | 依存ゼロの SVG 比較チャート生成 |
| `run_demo.py` | Before -> Check -> After の一括実行 |

## License

MIT
