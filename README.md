# ポートフォリオ

機械部品の品質管理で、受入検査のデータをSQLで集計し、不良率をもとに検査基準を見直す仕事をしてきました。
ここには、データ活用の理解を深めるために、業務外で取り組んだ自主学習をまとめています。

| テーマ | 内容 | 使ったもの |
|---|---|---|
| [failure-prediction](failure-prediction/) | 公開データから故障の確率を出し、しきい値による見逃しと誤報の変化を見る | Python、LightGBM、SHAP |
| [sensor-pipeline](sensor-pipeline/) | 温度・湿度・気圧・照度を10秒ごとに自動で集め、データベースに貯めてグラフで見る | ESP32、MQTT、Linux、Docker、PostgreSQL、Grafana |
