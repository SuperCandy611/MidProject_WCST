# Wisconsin Card Sorting Test (WCST)

以 PsychoPy 實作的威斯康辛卡片分類測驗，含刺激圖生成腳本與結果分析腳本。

---

## 實驗簡介

WCST 是評估**認知彈性**（cognitive flexibility）與**執行功能**（executive function）的經典神經心理測驗，
尤其對額葉功能敏感。受試者必須從錯誤回饋中自行推斷目前的分類規則，並在規則無預警改變後迅速調整策略。

### 實驗設計

| 維度 | 值 |
|---|---|
| 顏色（Color） | Red、Green、Yellow、Blue |
| 形狀（Shape） | Triangle、Diamond、Cross、Circle |
| 數量（Count） | 1、2、3、4 |

- **目標牌堆**（螢幕上方固定 4 張）：Pile 1 = 紅色三角形 ×1、Pile 2 = 綠色菱形 ×2、Pile 3 = 黃色十字 ×3、Pile 4 = 藍色圓形 ×4
- **待分類卡牌**（螢幕下方每試次隨機出現一張）：64 張，涵蓋所有 4×4×4 組合
- **分類規則**：Color → Shape → Count，循環切換；規則不告知受試者，需從回饋自行推斷
- **規則切換條件**：連續答對 5 次後自動切換到下一規則
- **試次總數**：64 試次（固定），最多可完成 8–9 個 category

---

## 檔案結構

```
MidProject_WCST/
├── Card Sorting Test.psyexp      # PsychoPy 實驗主檔
├── Card Sorting Test_lastrun.py  # PsychoPy 最後一次執行產生的 Python 版本
├── WCST_condition_list.xlsx      # 64 試次條件表（含 Choice_img 對應路徑）
│
├── generate_wcst_images.py       # 刺激圖生成腳本（本說明第一步）
├── wcst_analysis.py              # 結果分析腳本（本說明第二步）
│
├── R1.png  G2.png  Y3.png  B4.png   # 目標牌堆圖（生成後放根目錄）
├── imgs/                         # 64 張待分類刺激卡（生成後放此處）
│   └── {color}_{shape}_{count}.png
│
├── data/                         # PsychoPy 原始資料（CSV）
│   └── {PID}_Card Sorting Test_{datetime}.csv
│
└── results/                      # 分析輸出（執行 wcst_analysis.py 後產生）
    ├── wcst_profile_{PID}.png    # 個別受試者 4 面板剖析圖
    ├── wcst_group_comparison.png # 組間指標比較圖
    └── wcst_summary.csv          # 所有受試者指標摘要表
```

---

## 環境需求

```
Python >= 3.8
Pillow       # 刺激圖生成
pandas
numpy
matplotlib
openpyxl     # 讀取 xlsx（選用，僅確認條件表時需要）
```

安裝：

```bash
pip install pillow pandas numpy matplotlib openpyxl
```

---

## 使用流程

### 步驟一：生成刺激圖

實驗開始前，先執行此腳本產生所有卡牌圖片。

```bash
python generate_wcst_images.py
```

**產生內容：**
- `imgs/` 資料夾內的 **64 張刺激卡**，命名規則為 `{color}_{shape}_{count}.png`（例：`r_t_1.png` = 紅色三角形 ×1）
- 根目錄的 **4 張目標牌堆卡**：`R1.png`、`G2.png`、`Y3.png`、`B4.png`

圖片為 300×300 px 白底灰框，形狀以對應顏色填滿。

> **注意**：`WCST_condition_list.xlsx` 中 Green Circle ×3 的路徑誤植為 `imgs/y_c_3.png`（應為 `imgs/g_c_3.png`）。
> 腳本已生成正確的 `g_c_3.png`，但實驗執行時該試次會顯示黃色圓形。
> 若需修正，請更新 xlsx 中對應列的 `Choice_img` 欄位。

### 步驟二：執行實驗

以 PsychoPy 開啟 `Card Sorting Test.psyexp` 並執行。資料會自動儲存至 `data/` 資料夾，
檔名格式為 `{PID}_Card Sorting Test_{datetime}.csv`。

### 步驟三：分析結果

```bash
python wcst_analysis.py
```

腳本會自動掃描 `data/` 資料夾，**只讀取完整執行的 64 試次資料**（中途中止或測試跑的殘缺資料會被跳過）。
若同一受試者有多份完整資料，自動保留最新一份。

輸出存放於 `results/` 資料夾。

---

## 輸出說明

### `wcst_profile_{PID}.png`：個別受試者剖析圖

每位受試者一張，共 4 個面板：

| 面板 | 內容 |
|---|---|
| **Panel 1：試次序列** | 每試次一個標記；圓形＝正確，×＝錯誤；顏色代表當下的分類規則（紅=Color / 綠=Shape / 藍=Count）；黑色圓圈＋★＝堅持性錯誤（PE）；深紅方框＝FMS；虛線＝規則切換點 |
| **Panel 2：反應時間** | 藍色長條＝正確試次，紅色長條＝錯誤試次；黑線＝7試次滾動平均（呈現學習趨勢）；★ 標記 PE 試次 |
| **Panel 3：Category 進度** | 各 category 完成所需試次數；紅字標示該 category 內的錯誤數；虛線斜線＝最後未完成的 category |
| **Panel 4：指標摘要** | 所有量化指標一覽 |

### `wcst_group_comparison.png`：組間比較

8 張子圖各自比較一項指標，適合快速瀏覽組內差異。

### `wcst_summary.csv`：指標摘要表

每位受試者一列，欄位對應下方所有指標，可直接匯入統計軟體。

---

## 分析指標說明與結果解讀

以下以本專案三位範例受試者（P003、P004、P008）說明各指標的意義與解讀方式。

### A. 基礎表現

| 指標 | P003 | P004 | P008 |
|---|---|---|---|
| Accuracy | **82.8%** | 73.4% | 76.6% |
| Total Errors (TE) | **11** | 17 | 15 |
| Mean RT | **1.58 s** | 2.00 s | 2.52 s |

整體正確率與平均 RT 反映一般認知效率。P003 在三者中表現最好，RT 也最快，顯示決策速度與準確性兼具。
P008 的 RT 最慢，但正確率介於兩者之間。

### B. 規則習得能力

| 指標 | P003 | P004 | P008 |
|---|---|---|---|
| **Categories Completed (CC)** | **9** | 8 | 8 |
| Trials to 1st Category (TTCFC) | 5 | 6 | 5 |

**CC（完成 category 數）** 是最直接的 WCST 成就指標，反映受試者能夠多少次成功習得並應用某個規則。
此版本 64 試次中最多可完成 8–9 個 category（視最後一個 category 的起始位置而定）。

**TTCFC（完成第一個 category 所需試次數）** 反映初始學習速度。
P003 與 P008 均以最少的 5 次（即恰好連續答對 5 次，無任何錯誤）完成第一個 category，
顯示起始的 Color 規則對他們而言相對直觀。P004 多用了一次，代表第一個規則稍微摸索了一下。

### C. 堅持性錯誤：認知彈性的核心指標

| 指標 | P003 | P004 | P008 |
|---|---|---|---|
| **Perseverative Errors (PE)** | 10 | 12 | 12 |
| Non-Perseverative Errors (NPE) | 1 | 5 | 3 |
| **Persev. Rate** | **91%** | 71% | 80% |

**PE（堅持性錯誤）** 指規則切換後，受試者仍依照**舊規則**作答的錯誤。
例如 Color→Shape 切換後，受試者仍按顏色選擇牌堆——這反映出**無法放棄舊有策略**的傾向，
是額葉執行功能缺損的主要行為指標。

**NPE（非堅持性錯誤）** 是與舊規則無關的隨機錯誤，通常反映注意力起伏或偶發失誤。

**Persev. Rate = PE / TE × 100%** 顯示錯誤的「質」。
三位受試者的 Persev. Rate 均偏高（71–91%），代表他們的錯誤幾乎都發生在規則切換後剛轉換的那幾試，
屬於正常的「切換成本」（switch cost），而非隨機犯錯。

若臨床族群的 PE 數量偏高且 Persev. Rate 極高（如 >80%），或同一規則切換後需要很多試次才能糾正，
則可能反映額葉彈性不足。

### D. 規則維持能力

| 指標 | P003 | P004 | P008 |
|---|---|---|---|
| **Failures to Maintain Set (FMS)** | 1 | 1 | **0** |

**FMS** 指受試者**已達到 3–4 次連續正確**、顯示掌握了當下規則，卻在完成 5 次前突然出錯。
這與 PE 不同——PE 反映切換困難（放不下舊規則），FMS 反映**維持困難**（抓到了但又鬆開）。

三位受試者的 FMS 均為 0–1 次，屬於非常低的水準，代表一旦習得規則後維持得相當穩定。

### E. 反應時間分析

| 指標 | P003 | P004 | P008 |
|---|---|---|---|
| RT（正確） | 1.56 s | 1.82 s | 2.19 s |
| RT（錯誤） | 1.68 s | 2.50 s | **3.60 s** |
| RT [Color] | 1.39 s | 2.01 s | 2.88 s |
| RT [Shape] | 1.62 s | 2.05 s | 2.45 s |
| RT [Count] | 1.76 s | 1.94 s | 2.21 s |

P008 的錯誤試次 RT（3.60 s）遠高於正確試次（2.19 s），差距達 1.4 秒，
顯示出錯時有明顯的**猶豫或困惑**——即受試者在做出錯誤反應前其實有較長的思考。
P004 也有類似但較小的差距（正確 1.82 s vs. 錯誤 2.50 s）。
P003 的正確與錯誤 RT 幾乎相同（1.56 vs. 1.68 s），反應速度穩定。

**RT 隨規則的變化**：P003 的 Count rule RT（1.76 s）高於 Color rule（1.39 s），
可能反映數量判斷相對費力。P008 則相反（Color 最慢），個人差異值得注意。
Panel 2 的 7 試次滾動平均線可觀察各受試者的 RT 在實驗過程中是否有系統性下降（學習效應）。

---

## 注意事項

- 中途中止的資料（< 64 試次）不納入分析，原始檔仍保留於 `data/` 資料夾。
