# UV 標牌與可攜 PNG 交件

建模教練 → 課程選單 → UV 與貼圖準備 → 第四十三課。

用一個簡單 UV 標牌、一個實際指派給面的材質、一張外部 PNG。Image Texture 的 Color 接到正在使用的 Principled BSDF 的 Base Color；Material Output 的 Surface 要使用它。Vector 可沿用預設渲染 UV，也可接 Texture Coordinate 的 UV 或指定 UV Map。教練不支援驗收任意混合著色網路。

在 Image Editor 選同一張圖，Image → Pack。相對路徑仍要附原圖；打包則把圖片裝進下一次存檔的 .blend。改用另一張圖或打包閒置圖片都無法完成。支援的練習資料是一張最大 4096²／8 MiB PNG；教練只讀活動材質、面上的 UV 與已內嵌的 PNG 資料，不開外部圖片或寫檔。

另存新的交件副本，再從不含原 PNG 的資料夾開啟交件副本，檢查 Material Preview；保留來源，不要刪掉原圖。FBX/glTF 貼圖打包須另行驗證。
