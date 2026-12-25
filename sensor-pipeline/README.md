# sensor-data-pipeline

## 1. 概要

センサーデータの収集から可視化までを行う、自宅の小規模環境。  
室内の温度・湿度・気圧・照度を10秒ごとに取得し、PostgreSQLに蓄積、Grafanaで可視化。  
サーバーはRocky Linuxで、各ツールはDocker上で動かしている。

## 2. 構成図

```mermaid
flowchart LR
    subgraph RM["部屋"]
        S1["ENV III<br>温度・湿度・気圧"] -->|I2C| A["ATOM Lite"]
        S2["DLight<br>照度"] -->|I2C| A
    end

    subgraph DK["サーバー（Docker）"]
        M["Mosquitto"] --> T["Telegraf"] --> P[("PostgreSQL")] --> G["Grafana"]
    end

    A -->|MQTT| M

    classDef device fill:#FFF3E0,stroke:#FFB74D,color:#333
    classDef relay fill:#E3F2FD,stroke:#64B5F6,color:#333
    classDef db fill:#E8F5E9,stroke:#81C784,color:#333
    classDef view fill:#F3E5F5,stroke:#BA68C8,color:#333
    class S1,S2,A device
    class M,T relay
    class P db
    class G view
```

## 3. 結果

- 欠損：あり（原因と対策は「4. トラブルと対応」に記載）

![Grafanaで表示した1日分の温度・湿度・気圧・照度](grafana.png)

## 4. トラブルと対応

- **約2日分のデータが欠損**：サーバーに接続できなくなった。稼働時間から再起動ではないと分かり、ログを調べると、Wi-Fi部品のファームウェアが異常停止していた。画面は「接続済み」のままだった。有線接続に切り替え予定。
- **Telegrafの接続が繰り返し切れる**：Telegraf側ではなく、接続先のMosquittoがsystemdのwatchdogに3分ごとに強制終了されていた。watchdogを無効にして解消。

## 5. AIの使い方

- **AIに任せたこと**：設定ファイル（`compose.yaml`・`telegraf.conf`）とマイコンのコードの作成。エラーの原因の調べ方の提案
- **自分でやったこと**：機器の選定と配線、センサーの接続確認、動作の確認、トラブルのたびに選択肢を比べて決めたこと、Grafanaのダッシュボード作成

## 6. まだやっていないこと

- 止まったときに通知する仕組み（今は1日1回、目で確認している）
- バックアップと復元
