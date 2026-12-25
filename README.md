# 王胜华个人网站 / Shenghua Wang

纯静态中英双语个人作品档案，无需构建依赖。域名 `shenghua.prison-art.cn`。

## GitHub Pages 部署

仓库根目录直接部署：将文件（含 `CNAME`、`.nojekyll`、`assets/`）放在 `main` 分支根目录，在 Settings → Pages 中选择 Deploy from a branch、main、`/(root)`。`CNAME` 内容为 `shenghua.prison-art.cn`。修改建议走独立分支 → PR → 合并 `main`，等待 Pages 构建完成。

## 内容结构

- `index.html`：首页，含 7 部纪录片简介（6 张海报，《迷尘》待补海报）、《狱望》九期档案、2027 台历、狱望周边、4 个独立项目、2 个公众号二维码及关于我；不设 YouTube 链接或播放入口，保留 CathayPlay 等其他平台链接。
- `magazine-09.html`：《狱望》第九期目录、精选内页与免费电子版。
- `calendar-2027.html`：世界监狱建筑图鉴 2027 台历封面与 12 个月内页。
- `journeys.html` 与 10 个 `travel-*.html`：旅行摄影图集与原创游记（英文模式保留中文原文并附提示）。
- `style.css`、`site.js`、`journey.js`：样式、中英切换 / 导航高亮 / PDF 加载 / 灯箱、行旅视频背景控制。

## 双语与元数据

- 中英切换通过 `data-en` / `data-alt-en` 属性与 `site.js` 实现，语言偏好保存在 `localStorage`。
- 各页均含 `title`、`description`、canonical、Open Graph 与结构化数据（JSON-LD）；`sitemap.xml` 与 `robots.txt` 已配置。

## PDF 电子版

《狱望》第九期原始 PDF 按 31.5 MB 拆分为 `assets/prison-art-09-part1.bin` 与 `part2.bin`，仅在点击「阅读」或「下载」时由浏览器按需合并，字节与原文件完全一致（SHA-256: 16e5837069c749a7628585b7efca152e63312495f13cb8d945c20e3b9ccd9f4b），合并不改变内容、不重排字体。加载过程显示体积与进度提示，并按 PDF 文件头与 blob 实际大小校验完整性；替换 PDF 分片时无需修改脚本常量。
