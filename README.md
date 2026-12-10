# 深度譯文誌 · Reading Digest（私人線上行動閱讀器）

專為手機閱讀、PWA「加入主畫面」與 **Remote AGY** 設計的私人部落格，透過 **GitHub Pages** 免費託管，並以 **AES-256-GCM 瀏覽器端端對端加密** ＋ `noindex` / `robots.txt` 確保文章不會外洩或被搜尋引擎收錄。

## 特色

* **真正可線上開啟的私人部落格**：手機瀏覽器開啟即讀，支援 iPhone Safari「分享 → 加入主畫面」或 Android Chrome「安裝應用程式」，變身全螢幕獨立閱讀器 App。
* **端對端 AES-256-GCM 加密保護**：即使使用免費版公開 GitHub 倉庫託管 GitHub Pages，推送到 GitHub 的 `docs/index.html` 內文也是全密文（PBKDF2-SHA256 250,000 次迭代 + AES-256-GCM），且 `posts/` 與 `.blog-secret` 預設由 `.gitignore` 排除，絕不外洩明文。手機上輸入通行碼並勾選「記住此裝置」後，下次開啟會自動無感解鎖。
* **線上美型中英混排字體**：自動載入 Google Fonts 的 **Newsreader**、**Noto Serif TC（思源宋體）** 與 **Noto Sans TC（思源黑體）**，搭配柔和低對比護眼色調。
* **雙軌輸出**：同一份 `posts/*.md` 同時可編譯為「線上加密 GitHub Pages 版（`docs/`）」與「Remote AGY 免密離線 Artifact 版」。

## 首次上線步驟（只需做一次，約 2 分鐘）

### 1. 設定你的專屬閱讀通行碼（只存在你本機）
在專案根目錄建立 `.blog-secret` 檔案，寫入你想要的通行碼（不會被 Git 上傳）：

```powershell
Set-Content -Path .blog-secret -Value "你的專屬通行碼" -NoNewline
```

### 2. 編譯加密版線上部落格
```powershell
python build.py --web
```

### 3. 推送到 GitHub 並開啟 GitHub Pages
1. 到 GitHub 建立一個新倉庫（例如 `reading-blog`）。
2. 在本機專案資料夾執行：
   ```powershell
   git add docs/
   git commit -m "Publish encrypted reading blog"
   git remote add origin https://github.com/EusdenLin/reading-blog.git
   git push -u origin main
   ```
3. 到 GitHub 倉庫的 **Settings → Pages → Build and deployment**：
   * Source 選 **Deploy from a branch**
   * Branch 選 **`main`**、資料夾選 **`/docs`**，按下 **Save**。
4. 等約 30 秒，打開 `https://eusdenlin.github.io/reading-blog/` 即可在手機上解鎖閱讀！

## 日後透過 Remote AGY 新增文章

只要把此資料夾加入 Antigravity 的 **Projects**，以後用手機開 Remote AGY 貼上新 X 連結說「翻譯並發布到線上 blog」，Agent 就會自動：
1. 翻譯存進本機 `posts/`
2. 執行 `.\publish.ps1` 重新加密打包 `docs/` 並 `git push`
3. 約 20 秒後手機線上版自動出現新文章！
