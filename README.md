# 王胜华个人网站 / Shenghua Wang

纯静态中英双语个人作品档案，无需运行时构建依赖。域名 `shenghua.prison-art.cn`，中文首页位于 `/`，独立英文首页位于 `/en/`。

## 共享数据与模板

为避免长期维护两套重复内容，站点由一份共享数据与模板生成：

- `data/site.json`：七部纪录片、九期《狱望》、正在进行的创作及双语界面文案的唯一数据源。
- `tools/templates/home.html`：中文首页模板源，含 `<!-- FILM_CATALOG -->`、`<!-- ISSUE_GRID -->`、`<!-- WIP_SECTION -->`、`<!-- PROJECT_GRID -->` 等共享区块标记；英文首页由同一模板自动展开生成。
- `tools/templates/pages/`：既有旅行、行旅、台历与 404 页面的模板源，英文版由中文源自动生成。
- `tools/build.py`：生成全部中英文页面、`sitemap.xml` 与 `CONTENT-TODO.md`。

新增或补充素材时，编辑 `data/site.json`（或模板源），在仓库根目录运行 `python tools/build.py`，即可同步更新所有中英文页面。

## GitHub Pages 部署

仓库根目录直接部署：文件（含 `CNAME`、`.nojekyll`、`assets/`）位于 `main` 分支根目录，Settings → Pages 选择 Deploy from a branch、main、`/(root)`。`CNAME` 内容为 `shenghua.prison-art.cn`。修改走独立分支 → PR → 合并 `main`，等待 Pages 构建完成。

## 页面结构

- `/` 与 `/en/`：中英文独立首页，保留纪录片、出版、行旅、狱望周边、独立项目、正在进行的创作与关于我。
- `films/<slug>.html` 与 `en/films/<slug>.html`：七部纪录片统一模板的中英文详情页，含海报、片名、年份、片长、主创、简介，以及按需显示的剧照与创作手记区块。
- `magazine-01.html` ～ `magazine-09.html` 与 `en/magazine-01.html` ～ `en/magazine-09.html`：《狱望》九期统一模板的中英文档案页。第九期保留在线阅读与免费下载；第一至第八期仅展示已有封面与已确认出版时间，不开放 PDF 下载。
- `journeys.html`、10 个 `travel-*.html`、`calendar-2027.html` 及对应 `en/` 版本：既有内容保留原有网址，英文版为静态页面；旅行正文保留中文原文并附说明。
- `404.html` 与 `en/404.html`：中英文自定义 404 页。

## 双语与元数据

- 语言切换为独立页面之间的链接跳转，各页均含 `canonical`、`hreflang`（zh-CN / en / x-default）、`description`、Open Graph、Twitter 卡片与 JSON-LD 结构化数据。
- 纪录片详情页使用 `Movie`、杂志档案页使用 `PublicationIssue`、首页使用 `ProfilePage`；社交分享封面优先使用对应真实海报或杂志封面。
- `sitemap.xml` 收录全部中英文页面并附 `lastmod` 与 `xhtml:link` 语言互指；`robots.txt` 已指向 sitemap。

## PDF 电子版

《狱望》第九期原始 PDF 按 31.5 MB 拆分为 `assets/prison-art-09-part1.bin` 与 `part2.bin`，仅在点击「阅读」或「下载」时由浏览器按需合并，字节与原文件完全一致（SHA-256: 16e5837069c749a7628585b7efca152e63312495f13cb8d945c20e3b9ccd9f4b），合并不改变内容、不重排字体。加载过程显示体积与进度提示，并按 PDF 文件头与 blob 实际大小校验完整性。

## 待补充素材

详见 `CONTENT-TODO.md`。缺失的剧照、创作手记、早期期刊目录与内页、以及「捕梦要略」「中本聪庙」的正式介绍，均不虚构、不在公开页面显示空区块。
