# Wave Logger Rev.1 製造・部品手配

[README](../README.md)・[基板の設計と寸法](Design.md)・[製造性検証](verification/Rev1/Rev1-DFM.md)

Rev.1は2026-11-30に[試作発注済み](verification/Review.md)。この資料はRev.1の発注内容の記録で、入稿一式は [manufacturing/Rev1](../manufacturing/Rev1/) にそのまま保存する。Rev.2は作業中・未発注で、製造データは出力していない。

## 手はんだ部品の手配

[手はんだ部品表](../manufacturing/Rev1/RS485-CAN-Wave-Logger-Rev1-Hand-BOM.csv)には、基板1枚分の数量、型番、販売コード、販売単位の入数を記載しています。マイコンU1と液晶J2は、手はんだしたソケットに取り付けます。本体の外部電源にはセンタープラスの安定化DC 12 V・1 Aアダプターを用意します。[対応アダプター M120100-A010JP](https://akizukidenshi.com/catalog/g/g117429/)

## 入稿ファイル

Gerber ZIPと検査記録は `scripts/export_fabrication.py` で出力する（KiCad付属のPythonで実行。ERCエラー・DRC違反があれば出力しない）。BOM・CPLは手で管理し、スクリプトが参照番号・座標・裏面ペースト開口を基板と照合する。結果は `docs/verification/Rev<n>/` の `-validation.txt` に残る。出力先は `manufacturing/Rev<n>/` で、版は基板の表題欄から取る。発注済みのRev.1には書き込まない。

**発注時点の確認：** PS2・TP12の配置修正とスイッチ交換を反映済み。現行ZIPのJLCDFMとPCBA配置を確認し、SMTのDanger・Warningは0件です。PCB側の指摘は追加修正と個別評価を実施済みです。H1・J1の機構公差、手はんだ作業性、スイッチ操作性は試作品で確認します。[最新の発注判定](verification/Review.md)

WeAct用ソケットは外周60穴。基板1枚あたりの工場実装は裏面23品種74点。microSD用R66～R69には既存の47 kΩ品 C25819を使い、カードと同じWeAct P3.5のVDD33に接続する。Gerber・BOM・CPLはこの3ファイルを組み合わせる。

手はんだ用の実装図には、Waveの裏面全体、精密抵抗16個の拡大図、表面の挿入部品を掲載した。[手はんだ実装図](../case/drawings/RS485-CAN-Wave-Logger-Rev1-Hand-Solder-Assembly.pdf)

| JLCPCBの指定欄 | ファイル |
|---|---|
| Gerber | [製造用Gerber ZIP](../manufacturing/Rev1/RS485-CAN-Wave-Logger-Rev1-Gerber.zip) |
| BOM | [JLCPCB実装部品表](../manufacturing/Rev1/RS485-CAN-Wave-Logger-Rev1-PCBA-BOM.csv) |
| CPL | [工場実装CPL](../manufacturing/Rev1/RS485-CAN-Wave-Logger-Rev1-PCBA-CPL.csv) |

100 × 100 mm、FR-4、2層、1.6 mm、1 oz、緑／白シルク、有鉛HASL。手はんだの秋月抵抗24点は工場BOM・CPL・裏面ステンシルの対象外。D7・D8は帯側が1番（K）。工場プレビューの照合には底面から見た配置を使う。[裏面配置図](design/PCB_Placement_Back.png)

再出力時は基板の作業コピーで、工場BOMに含まれない部品のパッドから B.Paste を外し、シルクからレジスト開口を除いてプロットする。現行ZIPは工場実装74点・裏面ペースト166開口をBOM、CPL、基板のパッド中心と照合済み。JLCDFMが指摘したR67・R68のビア近接は、現行ZIPで修正した。DRC違反・未配線・回路図との不一致は各0件。2026年11月30日にPS2の専用外形、C32の追加、TP12の移動とSW1・SW2の交換を反映して再出力した。その後、R68ビア・C13電源配線とTPの開口・シルクを修正し、最終ZIPで再解析済み（SMTのDanger・Warning 0、PCB側の残存指摘は個別評価済み）。[発注版のJLCDFM結果](https://jlcdfm.com/viewer?pcbUploadFileId=650297108504391681)。microSDの実カード動作は試作機で確認する。[発注前レビュー](verification/Review.md)

## 実装向きの確認

2026年11月30日に、発注版CPLの工場実装74点をJLCDFMの `Component Placements` で照合した。欠落・余分な部品は各0点。無極性の抵抗41点とセラミックコンデンサ21点は、全点のCPL回転軸が基板のランドと一致した。

端子台を上にした裏面プレビューで、向きがある12点を照合した。D1・D2の単独端子は右。カソードはD3が下、D5が右、D6が左、D7が下、D8が右。Q1・Q2のドレインは上、ゲートは左下。U2の1番は右下、U3の1番は左下、U5の放熱タブは左で、すべて基板と一致した。

### D7・D8の極性確認

JLCPCBの `Component Placements` で裏面を表示し、C19627026（BAT54X）の `−` 端子を基板のK表示とKiCadの1番ランドに照合した。端子台を上にして裏面から見たとき、**D7のカソードは下、D8のカソードは右**で、設計と一致した。入稿CPLの回転はD7が270°、D8が0°。[工場実装CPL](../manufacturing/Rev1/RS485-CAN-Wave-Logger-Rev1-PCBA-CPL.csv)

## 発注条件

Rev.1の表面処理は有鉛HASL（HASL with lead）。

基板5枚のうち2枚に裏面Economic実装。位置決め穴はJLCPCB追加。
