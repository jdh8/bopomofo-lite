# Bopomofo Lite · 簡式方音符號（暫名）

A keyboard-friendly, minimal extension of standard Bopomofo for Taiwanese Hokkien.

簡式方音符號是一套面向鍵盤輸入的台語標音草案。它沿用國語注音的 `ㄞㄠㄢㄤ`，其餘方音韻母用國語注音常用符號拆寫，並用一種半濁點表示濁聲母或需要標出的韻母鼻化。輸入時可以直接用半形星號 `*` 代替半濁點。

| 例字 | 臺羅 | 簡式方音輸入 |
| --- | --- | --- |
| 我 | guá | `ㄍ*ㄨㄚˋ` |
| 衫 | sann | `ㄙㄚ*` |
| 名 | miâ | `ㄇㄧㄚˊ` |
| 飯 | pn̄g | `ㄅㄥ˙` |
| 東 | tong | `ㄉㄛㄥ` |
| 督 | tok | `ㄉㄛㄍ˙` |
| 毒 | to̍k | `ㄉㄛㄍ` |

- 聲母後的 `*` 表示濁化。元音序列後的 `*` 表示鼻化，能從聲母等條件推知的鼻化省略。
- `ㄅㄉㄍㄏ` 可以作入聲尾。入聲無調號是第 8 調，尾端 `˙` 是第 4 調。
- 相鄰音節一律用半形空格分隔，詞內也一樣。空格可以區分 `ㄚㄍ ㄚ`（`a̍k a`）和 `ㄚ ㄍㄚ`（`a ka`）。
- 半濁點的標準輸出是半形 `ﾟ`（U+FF9F），輕聲暫按前置方向設計。

[規格](SPEC.md)收錄聲韻調對照、Unicode 規則與驗證範圍。[例字](examples.md)並列臺羅、教育部方音符號及簡式方音。

以 Python 3.9 以上執行 `python3 check_roundtrip.py` 可重跑內建例字。用教育部音節表和辭典重跑的方式列在[規格的驗證章節](SPEC.md#驗證)。

## 授權

- [規格](SPEC.md)、README 和[例字對照](examples.md)的原創內容採用 [CC BY 4.0](LICENSES/CC-BY-4.0.txt)。署名為 Chen-Pang He（Bopomofo Lite）。
- [驗證程式](check_roundtrip.py)採用 [MIT 授權](LICENSES/MIT.txt)。

教育部音節表、辭典及其他第三方引用素材適用各自來源的條款。
