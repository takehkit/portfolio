# failure-prediction

## 1. 概要

工具摩耗やトルクなどの稼働データから、機械が故障しているかどうかを判定するモデル。  
データは公開されている1万件の合成データを使用。

## 2. 故障の傾向

<img src="images/01_scatter.png" alt="工具摩耗とトルクの散布図。故障の種類で色分け" width="640">

- 工具を使った時間とトルクの組み合わせによって、起きる故障が違う。特に過負荷は、工具を長く使いトルクも高い時に集中
- 故障ありの記録のうち、9件は種類が「故障なし」となっていた。除外せず図では×で表示

## 3. しきい値

モデル（LightGBM）は、故障の確率を出す。何%以上を故障と判定するかで、見逃しと誤報の件数が変わる。

<img src="images/02_threshold.png" alt="しきい値と、見逃し・誤報の件数" width="640">

- しきい値を下げると見逃しは減るが、誤報が増える
- どこに線を引くかは、見逃しと誤報の費用が分からないと決められない。このデータには費用の情報がないため、1つに決めていない

費用の比を仮に置いた場合の例：

| 見逃し1件の損 | 損が最小になるしきい値 |
|---|---:|
| 誤報5件分 | 0.45前後 |
| 誤報10件分 | 0.18前後 |
| 誤報20件分 | 0.02前後 |

検証用データの故障は54件と少なく、データの分け方によって値は変わる。

## 4. 判定の理由

<img src="images/03_shap_beeswarm.png" alt="各項目が故障の判定に与えた影響" width="640">

- 工具摩耗は、使用時間が長いほど故障側に働いた
- トルクは、高い時だけでなく低い時も故障側に働いた

故障と判定した1件を取り出すと、工具摩耗とトルクの2つでほぼ決まっていた。

<img src="images/04_shap_waterfall.png" alt="故障と判定した1件の内訳" width="640">

## 5. 見逃し

- 摩耗による故障は、テスト用データの8件中7件を見逃した（しきい値0.5の場合）。0.05まで下げても4件は見逃した
- 工具の使用時間が同程度でも、故障しない記録のほうが多く、今の項目だけでは見分けにくい。モデルで当てるより、時間を決めて交換するほうが適していると考えられる

## 6. コードとデータ

- コード：[failure_prediction.py](failure_prediction.py)
- データ：[Machine Predictive Maintenance Classification](https://www.kaggle.com/datasets/shivamb/machine-predictive-maintenance-classification)（Kaggle、CC0）。元は [AI4I 2020 Predictive Maintenance Dataset](https://doi.org/10.24432/C5HS5C)（S. Matzka、UCI、CC BY 4.0）
- 動かす場合は、`predictive_maintenance.csv` を `data/` に置いて実行
- コードと文章の作成にAIを使用
