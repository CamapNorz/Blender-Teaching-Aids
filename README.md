# Blender 建模教練

第一次開 Blender？這個擴充功能會在 **Blender 的 3D 視窗內**一步步帶你做一張低多邊形桌子。不必切到網頁，遇到問題可以看提示，再用檢查確認自己做對了什麼。

## 1. 下載安裝檔

**[直接下載 Blender 建模教練 v0.2.2（ZIP）](https://raw.githubusercontent.com/CamapNorz/Blender-Teaching-Aids/main/downloads/blender_tutor-0.2.2.zip)**

- 檔名應是 `blender_tutor-0.2.2.zip`。**不要解壓縮，也不要用 GitHub 的「Code → Download ZIP」**，那是整個原始碼專案，不是安裝檔。
- 需要 Blender **5.2 或更新版本**；這個安裝檔已在 **Blender 5.3.0** 測試。

## 2. 安裝到 Blender

1. 開啟 Blender，點左上角 **編輯（Edit）→ 偏好設定（Preferences）**。
2. 在左側選 **附加元件（Add-ons）** 或 **取得擴充功能（Get Extensions）**。
3. 點右上角的 **▼** 選單，選 **從磁碟安裝（Install from Disk…）**。
4. 找到剛下載的 **`blender_tutor-0.2.2.zip`**，選取並安裝。若未自動啟用，回到 **附加元件（Add-ons）**，搜尋「建模教練」，勾選 **Blender 建模教練**。

## 3. 開始第一課

1. 建議先用 **檔案（File）→ 新增（New）→ 一般（General）** 開一個新場景，保留預設立方體。
2. 把滑鼠移到中間的 **3D 視窗（3D Viewport）**，按 **N** 打開右側欄。
3. 點右側的 **建模教練** 分頁，再按 **開始桌子教學**。
4. 照提示在 Blender 裡操作。每一步做完後按 **檢查並繼續**。通過就進下一步；沒通過會告訴你要調整什麼，也可以按 **給我提示**。

第一課帶你做桌面、套用縮放、建立及複製四條桌腳，再加入倒角。教練檢查的是**模型結果**，不是你按了哪個鍵；它不會替你建模、修改或重新命名模型。想下次繼續，正常儲存你的 **`.blend`** 檔即可。

### 找不到建模教練分頁？

- 先確認滑鼠在 **3D 視窗**，不是時間軸或屬性面板，再按 **N**。
- 已開啟側欄但沒看到分頁：到 **Edit → Preferences → Add-ons** 搜尋「建模教練」，確認它已勾選。若找不到，確認安裝的是上方指定的 ZIP，並查看 Blender 版本。
- 只想重做課程：**重設教學**只清除目前場景的課程進度，保留桌面、桌腳和其他物件。想從一個乾淨場景重新做，請另開新檔。

## 開發與測試

- `blender_tutor/`：擴充功能原始碼，獨立於 [Blender 快捷鍵查詢網站](https://github.com/CamapNorz/Blender-shortcut)。
- `tests/blender_smoke.py`：測試課程檢查、完成與安全重設。
- `downloads/`：可直接安裝的 ZIP，不是原始碼封存檔。

```sh
blender --background --factory-startup --python-exit-code 1 --python tests/blender_smoke.py
blender --command extension build --source-dir blender_tutor --output-dir downloads
```

授權： [GPL-3.0-or-later](https://spdx.org/licenses/GPL-3.0-or-later.html)。
