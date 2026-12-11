# life

一个可以走进去的个人主页。从雨夜书房开始。

[打开 life](https://xuhailin.github.io/life/)

## 本地预览

在仓库根目录运行：

```sh
python3 -m http.server 8848 --bind 127.0.0.1 --directory docs
```

打开 [本地预览](http://127.0.0.1:8848/)。

## 场景

网页入口在 `docs/index.html`，3D 运行代码和资源在 `docs/life/`。[Blender 场景制作说明](scenes/life/README.md)

GitHub Pages 从 `main` 的 `/docs` 发布。可编辑的 `.blend` 文件保存在本机，生成脚本可以从网页资产目录重建示例场景。
