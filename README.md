# Blender 建模教練

在 Blender 3D 視窗裡練習建模。每課先說明工具何時有用，再讓你實作；按「檢查」會看到模型是否達標，以及下一步該改哪裡。不是看完教學就算通過。

## 下載與安裝

**[直接下載 v0.19.0 安裝 ZIP](https://raw.githubusercontent.com/CamapNorz/Blender-Teaching-Aids/main/downloads/blender_tutor-0.19.0.zip)**

需要 **Blender 5.2 或更新版本**。本版安裝與課程背景測試使用 Blender 5.3.0。

1. 下載 `blender_tutor-0.19.0.zip`，**不要解壓縮**。別選 GitHub 的「Code → Download ZIP」，那是整個原始碼專案。
2. 開啟 Blender，選 **編輯 → 偏好設定 → 取得擴充功能**（或「附加元件」）。
3. 用右上方選單選 **從磁碟安裝（Install from Disk…）**，指定剛下載的 ZIP。若未啟用，到「附加元件」搜尋並勾選「Blender 建模教練」。

## 怎麼開其他課程？

1. 建議先開 **檔案 → 新增 → 一般**，用新場景練習。
2. 滑鼠放在 **3D 視窗**，按 `N` 打開右側欄，點 **建模教練**。
3. 在 **課程選單**選主題，找到欲學的課並按「開始」或「繼續」。不用先做完桌子；也能用「課程地圖」找下一課。
4. 依面板提示操作，再按 **檢查並繼續**。如果找不到分頁，先確認滑鼠位於 3D 視窗、擴充功能已啟用，而且沒裝成只有桌子課的舊版。

進度跟著 `.blend` 存檔。切課不清除其他課進度；重設課程也不會刪除場景物件。部分課程會請你指定練習物件；請用新建的模型，不要拿正式作品當測試。教練能量測網格與修改器的結果；像比例美感、UV 拉伸是否可接受等，仍要由你目視判斷。

找不到 Overlays？請看 3D 視窗右上角兩個重疊圓形與旁邊的箭頭。第二課可直接按面板上的「開啟 Blender 疊加顯示」；編輯模式的面與中心點另有按鈕。這是 Blender 原生顯示，與建模教練的視窗教學卡不同。

## 練習經驗值（XP）

首次通過可驗證步驟獲得 10 XP，整堂課的實作驗收都完成再得 25 XP；每 100 XP 升一級。點提示、失敗、重設或換檔重複通過都不會刷分。XP 只存於本機 Blender 設定檔，不需登入、沒有排行榜、不限制選課。在附加元件偏好設定可關閉。舊 .blend 進度保留，但不自動回補 XP。

## 25 堂課，十二個主題

| 主題 | 練習 |
| --- | --- |
| 建模基礎 | 低模桌子、網格選取與環切、內插與擠出收納箱 |
| 網格修復與鏡射 | 合併重疊點與修正法線、半邊網格與 Mirror 接縫 |
| 硬表面修改器 | 套用比例與倒角、細分與支撐邊 |
| 功能零件與交件 | Boolean 通孔面板、保留原件的乾淨交件副本 |
| UV 與貼圖準備 | 紙盒接縫與展開、UV 排版與棋盤格驗收 |
| 曲線與沿線排列 | 以獨立截面做 Bézier 線材、用 Array 接 Curve 做沿線排列 |
| 有機建模與重拓樸 | 有機卵石控制網格、四邊面貼覆練習 |
| 幾何節點入門 | 可調式方塊陣列、參數調整與實體化 |
| 整合實作與作品交付 | 桌上收納盤：規劃與建模、UV 與交付 |
| 雕刻入門 | 雕刻紙鎮：重網格與大形、遮罩與凹點 |
| 即時資產與列印交付 | 小道具：即時網格交付、列印小樣：單位與壁厚 |
| 建模前暖身 | 物件／編輯模式、尺寸、軸向、吸附與樞紐 |

## 開發與測試

原始碼在 `blender_tutor/`，測試在 `tests/`。可用下列命令逐一跑背景測試：

```sh
for test in tests/*_smoke.py; do
  blender --background --factory-startup --python-exit-code 1 --python "$test" || exit 1
done
```

[舊版 v0.2.2（僅桌子教學）](https://raw.githubusercontent.com/CamapNorz/Blender-Teaching-Aids/main/downloads/blender_tutor-0.2.2.zip) · [Blender 快捷鍵查詢網站](https://github.com/CamapNorz/Blender-shortcut)

授權：[GPL-3.0-or-later](https://spdx.org/licenses/GPL-3.0-or-later.html)。
