# 本地模型资源说明

该目录用于放置 `净光物联` 项目运行真实模型所需的大体积本地资源。

默认资源文件包括：

- `best2.pt`
- `score_light.tif`
- `score_land.tif`
- `cover_huan1.tif`
- `广告牌.txt`
- `上射光.txt`
- `路灯.txt`
- `车灯.txt`

说明：

- `cover_huan1.tif` 为项目内部统一标准名。
- 如果原始文件名为 `cover_hunan1.tif`，部署时可手动复制或重命名为 `cover_huan1.tif`。
- `.pt` 和 `.tif` 文件体积较大，默认不提交到 GitHub。
- 项目运行时会优先从当前目录读取这些资源。

如需自定义路径，可使用环境变量：

- `LIGHT_INSPECTOR_ASSETS_DIR`
- `LIGHT_INSPECTOR_MODEL_PATH`
- `LIGHT_INSPECTOR_SCORE_LIGHT_TIF`
- `LIGHT_INSPECTOR_SCORE_LAND_TIF`
- `LIGHT_INSPECTOR_COVER_TIF`
- `LIGHT_INSPECTOR_TIPS_DIR`
