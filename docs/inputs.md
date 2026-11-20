# 真实相机输入

## DOT 布料 C10 / cam001

来源：[George Mason University Dataverse](https://doi.org/10.13021/ORC2020/XXLVXM)，数据集作者 Xinyuan Li、Yu Guo、Yubei Tu、Yu Ji、Yanchen Liu、Jinwei Ye、Changxi Zheng，论文 *Textureless Deformable Object Tracking with Invisible Markers*，ICCP 2024。官方 API 元数据声明 **CC0-1.0**，副本保存在 `.cache/inputs/dot-metadata.json`。

官方 `C01-10.zip` 文件编号为 3425。获取脚本使用标准 ZIP 和 HTTP 范围读取功能，从中提取 C10 的普通光照相机 cam001 图片及对应坐标。官方说明文件保存在 `.cache/inputs/DOT-readme.txt`；它明确说明普通光照相机画面没有 UV 标记，并提供每帧表面对应点与相机标定。

本地输入：

- `.cache/inputs/C10/images/normal_view/`：未经修改的官方 JPEG。
- `.cache/inputs/C10/coordinates/2d/`：对应的官方坐标文本。
- `.cache/inputs/C10/calib_info.txt`：官方相机标定。
- `.cache/inputs/C10/frame000450_cam001.3d.csv`：官方第 450 帧 3D 点。
- `.cache/inputs/dot-cloth-C10-cam001.mp4`：原始图片按顺序编码的展示视频。
- `.cache/inputs/dot-cloth-C10-cam001.annotations.json`：明确记录使用的原始帧编号、图像尺寸、坐标单位与展示速度。

图像尺寸为 1224×1024，每帧有 225 个对应点。发布的 2D 坐标应乘以 **0.5** 后用于这些图像。验证使用官方 cam001 的 `fu=2321.057704`、`u0=633.512012`、`v0=512.165181`、`aspect=0.999740`，将官方第 450 帧 3D 点投影到像素平面，与缩放后的 225 个对应点比较，最大坐标差为 **0.457496 像素**。这些坐标属于数据集标注，不能充当 Clingframe 的预测结果。

当前文件包含原始 **450—513 帧，共 64 个连续帧**，已全部解码检查。首尾对应点的平均位移为 **38.749 像素**，最大位移为 **111.474 像素**。原图片帧序列完整保留；展示视频持续 64/12 秒。参考帧四角取标注点编号 `[0,14,224,210]`，坐标为 `[(603.390303,228.490379),(934.618308,236.662811),(929.399999,565.302055),(602.865583,564.039051)]`。

`scripts/pack_annotated_input.py` 使用 `project.pack_project` 将真实标注打包为渲染器检查项目，名称为 `DOT annotated surface — renderer check`，`tracking_model` 为 `DOT published correspondences`。参考帧的 225 个点按 15×15 行列顺序排列；每行 X 和每列 Y 的增量均为正。网格连接由产品的 `grid()` 生成，全部顶点位置直接取自已发布标注。项目中的 confidence 字段只标记坐标存在性，未提供模型置信度和遮挡判定。该项目用于检查视频合成与编辑流程。

项目文件：`.cache/inputs/dot-annotated-renderer.clingframe`，包含原始相机图片编码的视频、225 个点的 64 帧坐标和 392 个三角形。

展示编码使用 12 fps；原始采集帧率尚未在已读取说明中确认。集成时必须读取 annotations JSON 中的 `source_frame_indices`，保留相邻原始帧的顺序，并注明展示速度。帧编号与采集时间不能混用。

## RoboTAP 刚体示教

来源：[RoboTAP 官方项目页](https://robotap.github.io/)，页面将该片段描述为 stencil 插入任务的机器人示教。下载地址为 `https://storage.googleapis.com/dm-tapnet/robotap/videos/four_block_stencil_w2_demonstration.mp4`。

本地文件 `.cache/inputs/robotap-stencil-demo.mp4`：3,716,621 字节，1920×1080，30 fps，181 帧。已通过 PyAV 完整解码。视频保持官方文件内容。[TAPnet 官方许可证说明](https://github.com/google-deepmind/tapnet#license) 将 RoboTAP videos 列为 **CC BY 4.0**；使用时注明 Google DeepMind、RoboTAP 作者团队与上述来源。

这个独立示教文件尚未取得对应的点轨迹标注和前景遮挡区域标注。它目前适合作为真实输入读取与输出编码的集成材料，遮挡正确性需要额外的明确证据。

## 获取与验证

运行 `python scripts/acquire_inputs.py` 获取布料连续帧并验证标定投影。依赖 NumPy、PyAV、remotezip，均直接导入。下载与派生媒体仅保存在忽略的 `.cache/inputs` 目录。视频、坐标与元数据通过文件解析和数值计算检查，未使用视觉工具。
