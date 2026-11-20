# Clingframe 中文快速开始

Clingframe 将视频中的运动表面保存为可编辑模板。你可以替换文字或图片，复用已经计算的变形和可见区域，并把模板交给其他人继续创作。

## 试用真实模板

准备 Node.js 22.12 或更新版本，以及支持 WebGL 2 的浏览器。在仓库根目录执行：

```text
cd web
npm ci
npm run dev
```

打开 **http://127.0.0.1:5173**，选择 **Try a real surface**。把工程提供的 [design.png](../web/public/examples/design.png) 添加为图片图层，同时保留文字图层。每个图层可以独立调整位置、缩放、旋转和透明度，也可以隐藏、调整顺序或删除，完成后保存项目。这个路径无需安装 Python、下载模型或使用 NVIDIA GPU。

示例文件 [cloth.clingframe](../web/public/examples/cloth.clingframe) 为 **722,630 字节，约 723 KB**，包含真实 DOT 布料视频、TAPNext++ 生成的运动网格和 SAM2.1 生成的可见区域。展示采用 **64 帧、12 fps、约 5.33 秒**的时间轴。原始相机采集帧率尚未确认；12 fps 是展示视频设置的播放速度。[素材记录](inputs.md)列出了原始帧与来源。

模型准备、命令行输出和真实 HTTP 上传到下载流程已经运行。当前 20 项前端自动化检查覆盖真实模板、原创 PNG、多图层、修正网格以及文件保存与重新读取。同一 Windows 主机上的全新 Python 环境已复现完整模型与视频输出流程。浏览器交互与浏览器视频导出仍待完整验收；其他机器与真实用户采用尚未验证。

保存的 `editor.json` 使用版本 2，编辑器也能读取版本 1 的设计数据。视频和表面清单仍使用版本 1。开发者可以阅读[项目格式说明](project-format.md)，了解图片资源、图层和运动修正的存储方式。

## 准备自己的视频

作者服务使用本地 NVIDIA CUDA GPU。已经运行的环境为 Windows、Python 3.12.13、PyTorch 2.9.1+cu128，以及具有 24 GB 显存的 RTX 5090 Laptop GPU。最低显存要求尚未确定。

安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)、Git 和 Node.js 后，在仓库根目录通过 PowerShell 执行。uv 可以按需获取 Python 3.12：

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
$env:SAM2_BUILD_CUDA = '0'
uv pip install --python .venv/Scripts/python.exe --no-build-isolation -e .
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"
```

CUDA 检查应输出 `True`。`SAM2_BUILD_CUDA=0` 关闭 SAM2 的可选连通区域扩展，模型仍通过 CUDA 运行。Clingframe 使用 `apply_postprocessing=False`。

下载官方权重：

```powershell
New-Item -ItemType Directory -Force .cache/models
curl.exe --fail --location --output .cache/models/tapnextpp_ckpt.pt https://storage.googleapis.com/dm-tapnet/tapnextpp/tapnextpp_ckpt.pt
curl.exe --fail --location --output .cache/models/sam2.1_hiera_small.pt https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_small.pt
```

TAPNext++ 权重约 **2.53 GB**，SAM2.1 small 权重约 **184 MB**。两者的官方代码和选用权重均采用 Apache-2.0。模型权重合计约 2.72 GB，PyTorch 与其他依赖还需要额外下载和磁盘空间。具体来源见[第三方说明](../THIRD_PARTY.md)。

已记录的运行使用上述 `dm-tapnet` 地址提供的 `tapnextpp_ckpt.pt`，适配器配置为 `input_resolution=256`，即 **256×256 模型输入**。输出轨迹转换回源视频的像素坐标。

构建界面并启动服务：

```powershell
npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\clingframe.exe studio --checkpoint .cache/models/tapnextpp_ckpt.pt --mask-checkpoint .cache/models/sam2.1_hiera_small.pt
```

打开 **http://127.0.0.1:8768**：

1. 上传视频，选择表面清晰可见的参考帧。
2. 按照**左上、右上、右下、左下**顺序选择四个角点。
3. 根据需要添加掩码提示。正向点选择对象，负向点排除区域；`surface` 表示目标表面，`foreground` 表示遮挡对象。
4. 执行表面准备，打开生成的模板并编辑设计。

服务仅监听本机地址。上传与转码一次执行一个任务；模型准备一次执行一个任务。任务失败会显示处理信息，取消准备会终止对应的模型进程。编辑器已经实现顶点关键帧、时空平滑、翻转检查、撤销与重做，以及原始网格和修正网格的保存；这些操作的浏览器体验仍待验收。

## 使用命令行

激活 Python 环境后，保存 `surface.json`。下面的坐标需要替换为你的视频中的实际表面位置：

PowerShell 也可以直接使用 `.\.venv\Scripts\clingframe.exe` 替代下列命令中的 `clingframe`。

```json
{
  "name": "My surface",
  "reference_frame": 0,
  "corners": [[100, 100], [500, 100], [500, 400], [100, 400]],
  "grid_size": 7
}
```

```text
clingframe prepare input.mp4 --surface surface.json --checkpoint .cache/models/tapnextpp_ckpt.pt --output .cache/my-surface
```

输出目录必须尚未存在。目录中会保存 `template.clingframe`、源视频、轨迹数据和耗时记录。添加 `--art artwork.png` 可以同时渲染 RGBA 图片。

掩码 JSON 使用 `points`、`labels` 和 `mode` 字段，`labels` 中的 `1` 表示正向点，`0` 表示负向点。准备命令可以追加：

```text
--mask mask.json --mask-checkpoint .cache/models/sam2.1_hiera_small.pt
```

使用已有模板渲染工程提供的原创图片：

```text
clingframe render web/public/examples/cloth.clingframe --art web/public/examples/design.png --output .cache/my-design.mp4
```

`render` 在 CPU 上复用模板中的运动和可见区域，无需模型推理或权重文件。它使用已安装的 Python 包。输入图片必须含有 RGBA 四个通道，图片覆盖模板的表面坐标区域；输出文件需要使用新的名称，格式为 H.264/AAC MP4。

命令行渲染使用 `--art` 指定的图片。已保存的文字、多图层组合及浏览器混合设置由编辑器导出路径处理，该路径仍待浏览器验收。示例 PNG 由 `scripts/make_demo_art.py` 使用 OpenCV 几何图形和 Hershey 文字生成，也可以替换为自己的 RGBA 图片。

## 开发与输入获取

素材获取脚本和真实 HTTP 检查使用 `httpx`、`requests`、`remotezip`，这些依赖已经在 `.[dev]` 中声明：

```powershell
$env:SAM2_BUILD_CUDA = '0'
uv pip install --python .venv/Scripts/python.exe --no-build-isolation -e '.[dev]'
```

激活环境后执行检查：

```text
python -m unittest discover -s tests -v
npm --prefix web test
npm --prefix web run build
```

## 已记录的结果与使用限制

64 帧布料视频采用 1224×1024 分辨率和 7×7 网格，在上述 GPU 上准备耗时 **14.82 秒**，包含图片渲染的总耗时为 **22.25 秒**。这是一次实际运行，计时从源视频解码完成后开始，未计入安装、下载和浏览器操作。另一轮真实 HTTP 流程的模型准备耗时为 **14.97 秒**，上传、进度、下载、解码与取消操作均已通过检查。

同一 Windows 主机新建的 Python 3.12.13 虚拟环境已通过 14 项 Python 检查，并生成完整的 64 帧模型模板与视频。该次准备耗时 **16.27 秒**，包含渲染的总耗时为 **22.57 秒**，复用了已下载的模型与素材。

模型网格与 DOT 标注插值结果的误差中位数为 **1.85 像素**，95 分位数为 **11.06 像素**，最大值为 **22.09 像素**。实际评价 **44 个查询点在 63 个非参考帧上的 2,772 个配对**。排除的 364 个配对包含**参考帧的 49 个点**，以及**参考帧标注凸包外的 5 个查询点在其他 63 帧上的 315 个配对**。该比较包含插值和标定误差，查询位置并非全部具有直接标注。实际画面可能出现明显漂移；分割结果尚未通过逐帧掩码标注评价。

当前模型质量证据覆盖这段布料视频，其他类型表面的处理质量仍待验证。

- 作者界面要求固定帧率、固定分辨率、偶数宽高以及至少两个视频帧；限制为 **30 秒、上传 512 MB、解码 RGB 数据 2 GiB**。命令行不施加界面的大小限制。
- 保留单条单声道或双声道音轨及其时间关系，转码为 48 kHz AAC，并裁剪到输出视频范围。多条音轨或环绕声需要预先明确选择音轨或转换声道。
- 模糊、纹理不足、表面自身遮挡和翻转会影响追踪。可靠锚点不足或三角形翻转时，准备过程会直接报错。
- 浏览器导出采用实时录制，需要保持页面可见。交互式播放、项目保存与重新打开、录制输出仍待完整验收；命令行渲染已经实际运行。
- 同一 Windows 主机的全新环境已完成安装与模型运行检查，其他机器和操作系统尚未完成复现。

源码使用 [Apache-2.0](../LICENSE)。依赖、模型权重和素材各自保留原有许可，详见[第三方说明](../THIRD_PARTY.md)。公开发布、真实用户使用和持续复用尚未取得验证证据。
