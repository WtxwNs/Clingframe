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

## DOT 纸张 P01 / cam001

[官方项目说明](https://fluorescentdot.github.io/)将 Paper 列为独立物体类别；完整官方说明 `.cache/inputs/DOT-readme.txt` 列出 P1–P20，提供正常光图像、逐帧二维/三维对应点和相机校准。此片段通过同一套准备和合成流程生成纸面设计模板，处理与误差结果见[验证记录](validation.md)。

来源为同一 [DOT 数据集](https://doi.org/10.13021/ORC2020/XXLVXM)，许可为 **CC0-1.0**。官方元数据副本 `.cache/inputs/dot-metadata.json` 标明 `P01-10.zip` 文件编号 **2842**；归档目录保存在 `.cache/inputs/dot-paper-members.json`。`scripts/acquire_paper_input.py` 使用 remotezip 按 HTTP 范围读取 P01 的 450–513 连续原始帧及对应点，无需下载完整归档。

P01 的参考对应点是 **13 行×15 列，共 195 点**。cam001 标定参数为 `fu=2313.992196`、`u0=632.577736`、`v0=513.904400`、`aspect=0.999845`；图像为 **1224×1024**。将官方第 450 帧三维点投影后，与发布二维坐标乘以 **0.5** 的结果比较，最大坐标差为 **0.506428 像素**。参考网格每行 X 与每列 Y 均递增，最小增量分别为 37.027358 和 36.043991 像素。

`examples/dot-paper.surface.json` 的四角取自点编号 `[0,14,194,180]`，采用 7×7 模型查询网格；`examples/dot-paper.mask.json` 使用点编号 97 作为 surface 模式正提示。提示点来自纸面对应点，分割准确率尚未验证。

原始资料保存在 `.cache/inputs/P01/`。输出视频路径为 `.cache/inputs/dot-paper-P01-cam001.mp4`，标注路径为 `.cache/inputs/dot-paper-P01-cam001.annotations.json`。脚本保留原始顺序，使用 **12 fps** 展示；原始采集帧率未知，标注中的 `original_fps` 为 `null`。对应点用于输入校准和后续误差检查，不作为模型预测输出。

已完成 **64 帧**下载、编码及完整解码检查。首尾对应点平均位移 **13.147376 像素**，最大位移 **17.941879 像素**；第 485 帧相对参考帧的最大位移为 **84.897664 像素**，中间运动随后返回。实际模型追踪、分割、模板打包与设计视频合成均已运行，输出文件已通过独立解码和数值检查。

## 获取与验证

```text
python scripts/acquire_inputs.py
python scripts/acquire_paper_input.py
```

两条命令分别获取布料和纸张连续帧，并验证标定投影。依赖 NumPy、PyAV、remotezip，均直接导入；安装方式见[开发依赖说明](../CONTRIBUTING.md)。下载与派生媒体保存在忽略的 `.cache/inputs` 目录。视频、坐标与元数据通过文件解析和数值计算检查，未使用视觉工具。

## Cooper Hewitt 服装展开示范

来源为 Cooper Hewitt 的 *Collections in Motion: Folding Miyake Dress*（2014-02-12）。[Commons 文件页](https://commons.wikimedia.org/wiki/File:Collections_in_Motion-_Folding_Miyake_Dress.webm)说明纺织修复师 Kira Eng-Wilmot 展开并重新折叠 Issey Miyake 与 Reality Lab 设计的服装，标明 **CC BY 3.0**，并记录 2016-07-20 对原视频许可的复核。分发时署名 **Cooper Hewitt**，附[许可证链接](https://creativecommons.org/licenses/by/3.0/)与来源，并说明裁剪、缩放及合成等改动。

官方原发布地址为 `https://www.youtube.com/watch?v=Sw2gyvEQkQU`；Commons 下载地址为 `https://upload.wikimedia.org/wikipedia/commons/a/a4/Collections_in_Motion-_Folding_Miyake_Dress.webm`。文件页记载原文件为 18,533,422 字节、1920×1080、40.638 秒。

已通过 yt-dlp 从官方 YouTube 视频获取格式 136 的 1280×720 视频，9,134,483 字节；当前官方元数据仍标明 Cooper Hewitt 与 Creative Commons Attribution 许可。PyAV 完整解码得到 1216 帧，实际帧率为 **30000/1001 fps**。原文件与元数据分别保存在 `.cache/inputs/cooper-hewitt-youtube.mp4` 和 `.cache/inputs/cooper-hewitt-youtube.info.json`。

运行 `python scripts/acquire_garment_input.py --source .cache/inputs/cooper-hewitt-youtube.mp4` 生成 `.cache/inputs/cooper-hewitt-folding-miyake-dress-10-14s.mp4`。片段包含原始编号 300–419 的 **120 个连续帧**，首尾原始时间为 **10.01–13.980633 秒**，保持原速，尺寸 960×540，H.264 编码，无音轨；输出时长 4.004 秒。全部帧和时间戳已解码验证，来源与改动记录在同目录的 `.provenance.json` 文件。该时间区间包含机位切换；表面追踪案例使用下述单镜头范围。

发布的服装标记案例使用原视频 **340–419 帧**，同一个近景镜头，共 **80 帧**、约 **2.669333 秒**。原始时间为 11.344667–13.980633 秒，保持 30000/1001 fps，缩放至 960×540。可复现的实际模型输入为 [`examples/garment-fold.mp4`](../examples/garment-fold.mp4)，来源记录为 [`garment-fold.provenance.json`](../examples/garment-fold.provenance.json)。

参考帧为片段第 20 帧，选择被抬起的左侧单片布面；四角和双手前景提示分别保存在 `examples/garment-fold.surface.json` 与 `examples/garment-fold.mask.json`。TAPNext++ 和 SAM2.1 完整准备约 14.92 秒。浏览器中的白色 `FOLD / 01` 标记用于标识这片布面；手指覆盖时只保留可见部分。范围、实际输出检查及限制见[验证记录](validation.md#garment-panel-marker)。

准备命令：

```text
clingframe prepare examples/garment-fold.mp4 --surface examples/garment-fold.surface.json --checkpoint .cache/models/tapnextpp_ckpt.pt --mask examples/garment-fold.mask.json --mask-checkpoint .cache/models/sam2.1_hiera_small.pt --output .cache/my-garment-run
```

模板包含完整 `SOURCE.txt` 署名与来源记录，按 CC BY 3.0 提供。发布派生视频时保留作者、原作品名称、来源与许可链接，并说明追加的改动。[可复制的署名](../examples/garment-SOURCE.txt)。
