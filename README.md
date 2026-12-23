# RS-485/CAN Wave Logger

RS-422と2線・4線式RS-485の通信と差動波形、絶縁CAN（DeviceNet対応）のフレームをmicroSDに記録するロガー。通常は受信専用で、RS-485とCANの送信は切り離した試験回線で行う設計です。

## 現在の状況

| 版 | 状態 | データ |
| --- | --- | --- |
| Rev.1 | 2026-11-30に[試作発注済み](docs/Review.md)。実物は未組み立て（2026-12-23時点） | [入稿一式](manufacturing/Rev1/)・タグ `rev1-order-20261130` |
| Rev.2 | **作業中・未発注。** 製造データは未出力 | [KiCadデータ](pcb/)・[回路図PDF](docs/design/RS485-CAN-Wave-Logger-Rev2-Schematic.pdf) |

**Rev.2でRev.1から変えたこと**（回路の接続・定数・部品、部品配置、配線・外形・穴は同じ）

- 回路図を描き直し、絶縁CAN側と本体側の境界を図に示した。ERC警告は608件から0件になった。
- 裏面シルクの `SW2-1 ON: CAN 121Ω` の文字化けを直した。版と日付の表示をRev.2・2026-12-23にした。
- PS1・PS2の1番ランドを角にし、部品の向きが分かるようにした。
- 液晶とC26の3Dモデルを更新し、重複していたモデルと使っていない部品データを消した。

変更の詳細と検査結果は[設計資料](docs/Design.md#2026-12-23-回路図の整形rev2)にあります。Rev.1の[既知の制約と残課題](docs/Review.md#既知の制約)は、Rev.2でも未対応です。

Rev.1は裏面74点を工場実装し、挿入部品と抵抗24点などを手はんだする構成です。波形記録の性能、ケースへの実装、手はんだ作業性などは試作機で確認します。スイッチ設定とJ6の接続は無通電で行います。

## 接続例

[RS-422](docs/wiring/Wiring-RS422.md) ・ [RS-485（2線式・4線式）](docs/wiring/Wiring-RS485.md) ・ [Classical CAN](docs/wiring/Wiring-CAN.md) ・ [DeviceNet](docs/wiring/Wiring-DeviceNet.md)

各ガイドには受信、差動波形の測定、専用回線での試験送信の結線例があります。背面の端子台は、電線差込口を正面にして電源ジャックが左に見える向きで確認します。[端子番号と信号名の対応図](docs/wiring/Rear-Terminals.png)

J1・J6はDEGSONのプラグ式端子台です。信号名は基板表面に印刷してあり、プラグを挿したままふたの窓から読めます。[組立手順](enclosure/drawings/Assembly.md)

## 設計・製造資料

| 目的 | 資料 |
| --- | --- |
| 回路を確認する | [回路図PDF（Rev.2、回路はRev.1と同じ）](docs/design/RS485-CAN-Wave-Logger-Rev2-Schematic.pdf)・[発注時の回路図PDF（Rev.1）](docs/design/RS485-CAN-Wave-Logger-Rev1-Schematic.pdf)・[KiCadデータ](pcb/) |
| 設計と寸法を確認する | [基板配置・取付寸法](docs/Design.md)・[両面の配線図PDF（Rev.1）](docs/design/Rev1-copper.pdf)・[ケース組立](enclosure/drawings/Assembly.md) |
| 残課題と使用条件を確認する | [発注前レビューと既知の制約](docs/Review.md) |
| **Rev.1を組み立てる前に読む** | **[組み立てで問題になる箇所](docs/Assembly-Notes.md)** |
| Rev.1の手はんだ部品を用意する | [手はんだ部品表](manufacturing/Rev1/RS485-CAN-Wave-Logger-Rev1-Hand-BOM.csv)（ソケットに装着するマイコンと液晶も記載）・[手はんだ実装図](enclosure/drawings/RS485-CAN-Wave-Logger-Rev1-Hand-Solder-Assembly.pdf) |
| Rev.1の入稿内容を確認する | [入稿ファイルと発注条件](docs/Manufacturing.md#入稿ファイル)・[JLCPCB実装部品表](manufacturing/Rev1/RS485-CAN-Wave-Logger-Rev1-PCBA-BOM.csv) |
| 検証結果を確認する | [検証記録の一覧](docs/verification/README.md)・[Rev.1の製造性検証](docs/verification/Rev1/Rev1-DFM.md) |

## 基板の外観

図はRev.2のKiCadデータから出力したものです。部品と配線の位置はRev.1と同じで、シルクの版・日付などが違います。手はんだ実装図は配置の参考、組立STEPは外形と組み付け位置の参考です。

| 表面（操作側）の実装3D図 | 裏面（工場実装側）の実装3D図 |
| --- | --- |
| [![Wave Logger Rev.2の表面3D図](enclosure/drawings/PCBA_Front.png)](enclosure/drawings/PCBA_Front.png) | [![Wave Logger Rev.2の裏面3D図](enclosure/drawings/PCBA_Back.png)](enclosure/drawings/PCBA_Back.png) |

| 表面の配線（F.Cu） | 裏面の配線（B.Cu） |
| --- | --- |
| [![Wave Loggerの表面配線図](docs/design/PCB_Routing_Front.png)](docs/design/PCB_Routing_Front.png) | [![Wave Loggerの裏面配線図](docs/design/PCB_Routing_Back.png)](docs/design/PCB_Routing_Back.png) |

## 主な仕様

| 項目 | 内容 |
| --- | --- |
| RS-422／485 | 2ペアを受信し、差動波形と同相電圧を監視。差動波形は各2 MS/sが設計目標。通常測定時は裏面のSW1を全極OFF |
| CAN | 絶縁Classical CAN、DeviceNet対応。CAN側電源はJ6のV+／V−から供給（7～25 V、DeviceNetの24 Vに対応）。通常測定時はSW2の終端をOFF |
| 記録と操作 | microSD、12ピン液晶、ロータリーエンコーダー |
| 基板 | 100 × 100 mm、2層、板厚1.6 mm |
| 拡張端子 | Grove 2口（J7 I²C、J8 GPIO／ADC、各3.3 V） |
| ケース | 3Dプリント用。幅121.1 × 奥行110 × 高さ30.4 mm（樹脂ケース単体） |

**測定中はUSBでPCに接続しない。** 電源はDC出力が接地されていない安定化12 V・1 AのACアダプター（外径5.5 mm、内径2.1 mm、センタープラス）を使用します。ログは測定後にmicroSDを取り出して読み込みます。USBで設定・書き込みする前に、測定対象とACアダプターを外します。[対応アダプターの例](https://akizukidenshi.com/catalog/g/g117429/)

## 主な部品と選定理由

- **WeAct STM32H562RGT6**。差動波形2チャンネルの取り込み、通信の受信、基板上のmicroSDへの記録を1枚で受け持ちます。
- **SP3485とMCP6022**。SP3485で各ペアのデジタル信号を受信し、MCP6022と精密抵抗で差動波形をADCの入力範囲に収めます。
- **ADM3054**。CANの送受信を本体の回路から絶縁します。

## 3Dプリント用ケース

[![Wave Logger Rev.1のケース外観](enclosure/drawings/Case_Exterior.png)](enclosure/drawings/Case_Exterior.png)

ふたはM3の熱圧入インサートとM3×6 mmねじ各4個で固定します。組立手順で、液晶の支持部品、背面端子の結線順、底面のDIPスイッチの向きを確認できます。

**ふたを印刷する前に、液晶基板のつまみの位置を現物で測ってください。** 更新した液晶モデルのつまみは、ふたの穴の中心から約1.8 mmずれています。[詳細](docs/Review.md#rev2の作業で見つけたこと)

[ケースSTEP](enclosure/3d-models/Wave-Logger-Case.step)・[編集用SolidCraftモデル](enclosure/3d-models/Wave-Logger-Case.sc)・[底STL](enclosure/print/Wave-Logger-Tray.stl)・[ふたSTL](enclosure/print/Wave-Logger-Lid.stl)・[組立手順とスイッチ・LEDの位置](enclosure/drawings/Assembly.md)・[基板を含む組立STEP](enclosure/3d-models/RS485-CAN-Wave-Logger-Case-Assembly.step)

## ライセンス

本プロジェクトのオリジナルのハードウェア設計を **CERN Open Hardware Licence Version 2 – Weakly Reciprocal（`CERN-OHL-W-2.0`）** で公開します。[ライセンス全文](LICENSE)

対象は、KiCadの回路図・基板・プロジェクトとプロジェクト独自のライブラリ、編集用ケースモデル、独自の部品モデル、およびこれらに対応する製造・組立データのうち本プロジェクトが権利を持つ部分です。編集用ソースと製造・組立に必要な情報は、このリポジトリの [KiCadデータ](pcb/)・[ケースデータ](enclosure/)・[製造資料](docs/Manufacturing.md) にあります。[Source Location](https://github.com/fa-yoshinobu/RS485-CAN-Wave-Logger-HW)

第三者のデータには各権利者の利用条件が適用されます。KiCad標準ライブラリにはKiCadのライセンスが適用されます。[KiCadライブラリのライセンス](https://www.kicad.org/libraries/license/)
