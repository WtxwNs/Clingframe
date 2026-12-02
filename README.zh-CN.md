# Clingframe

[English](README.md) · **简体中文**

**把真实视频中的运动表面，变成可以反复修改设计的模板。**

[![真实服装视频与导出的表面文字](docs/media/garment-preview.webp)](docs/media/garment-marker.mp4)

[打开在线编辑器](https://wtxwns.github.io/Clingframe/) · [观看 34 秒实际操作](docs/media/garment-studio.webm) · [查看完整导出视频](docs/media/garment-marker.mp4)

给布料或纸面添加文字和图片，设计会使用模板中保存的表面运动与遮挡信息。
作者在本地准备一次运动数据，其他人就能在浏览器中更换设计并导出视频。
适合需要为同一段素材制作多个文字、图案版本的视频创作者和设计人员。

上面的预览来自 Cooper Hewitt 的真实服装折叠视频：文字跟随同一片布面运动，
手指经过时会遮住部分文字。预览保留原速，展示约 2.67 秒的局部画面。
素材采用 CC BY 3.0，来源和改动见[署名说明](examples/garment-SOURCE.txt)。
操作录像从已准备好的模板开始，包含编辑、播放、保存、重新打开和完整导出。

## 直接体验

通过当前版本的桌面 Chrome 或 Edge 打开 **[在线编辑器](https://wtxwns.github.io/Clingframe/)**。
使用内置模板无需账号、安装或模型下载。

1. 选择 **Try garment marker**（服装标记）、**Try cloth surface**（布料）或 **Try paper surface**（纸张）。
2. 修改文字，或者通过 **Add artwork** 添加自己的图片；可以调整位置、大小、旋转、透明度和图层顺序。
3. 播放完整视频，检查设计的运动、可读性和遮挡。
4. 选择 **Export video** 导出视频，或选择 **Save project** 保存可编辑项目。

保存的 `.clingframe` 文件包含原视频、运动数据、遮挡掩码和设计图层。
接收者通过 **Open project** 打开它，就能制作其他设计版本，继续使用已有的运动数据。
[模板传递说明](docs/try-a-template.md)提供了具体步骤和自愿反馈入口。

项目文件和图片在浏览器内部处理。实际 HTTPS 检查完成了服装模板的编辑、保存、
重新打开和完整导出；网络请求只读取网页、程序资源和所选模板，没有上传项目或调用作者服务。
浏览器需要支持 WebGL 2 和 WebCodecs，实际导出已在 Windows 上的 Chromium 中检查。

### 离线使用

下载 **[Clingframe.html](https://github.com/WtxwNs/Clingframe/releases/download/v0.1.0-alpha.3/Clingframe.html)**
并通过 Chrome 或 Edge 直接打开。约 4.97 MB 的单个文件包含编辑器、三个模板、
示例图片和完整许可说明。三个模板均已完成编辑、保存、重新打开和导出检查，期间没有 HTTP 请求。

[发布页面](https://github.com/WtxwNs/Clingframe/releases/tag/v0.1.0-alpha.3)还提供静态网页压缩包、
Python 安装包、服装模板和实际操作录像。

## 能够编辑什么

| 功能 | 操作与结果 |
| --- | --- |
| 文字与图片 | 添加多个独立图层，调整变换、透明度、可见性、顺序和混合方式。 |
| 表面运动 | 使用 **Correct motion** 修正特定帧中的追踪位置，保存修正并支持撤销、重做。 |
| 遮挡 | 复用准备阶段产生的前景掩码与追踪置信度，控制设计的可见部分。 |
| 完整视频 | 按原始帧序和时间戳合成、编码，并保留支持格式的原有编码音频。 |
| 来源署名 | 通过 **Source credit** 查看、下载模板的署名；保存项目保留原始文件，视频导出写入 comment 元数据。 |

无音轨和 AAC 项目导出 H.264 MP4，Opus 或 Vorbis 项目导出 VP9 WebM。
浏览器缺少所需编码器时会显示错误。已实际检查无音轨、AAC 和 Opus 路径；
Vorbis 输出尚未独立验证。发布作品时保留署名，部分分享服务会移除视频元数据。

## 从源代码启动编辑器

需要 Git、Node.js 22.12 或更新版本，以及支持上述浏览器功能的桌面浏览器：

```sh
git clone https://github.com/WtxwNs/Clingframe.git
cd Clingframe
npm --prefix web ci
npm --prefix web run dev
```

打开 **http://127.0.0.1:5173**。这条路径可以编辑已有模板。
静态构建和直接打开 HTML 的构建方法见[浏览器开发说明](web/README.md)，
网页发布方法见[托管说明](docs/hosting.md)。

## 使用自己的视频

在本地作者界面上传原始视频，选择连续时间区间、输出尺寸和帧率，确认生成片段后，
再选择四个表面角点和可选的掩码提示。
TAPNext++ 负责追踪运动与可见性，SAM2.1 负责分割表面或前景对象，
Clingframe 将结果组织成可编辑、可分享的模板。

准备新视频需要本地 NVIDIA CUDA GPU、Python 环境和模型权重。
已验证设备为具有 24 GB 显存的 RTX 5090 Laptop GPU，环境为 Windows、
Python 3.12.13、PyTorch 2.9.1+cu128。默认权重合计约 **2.72 GB**，
Python 依赖需要额外下载；最低显存要求尚未确定。

按照[中文操作说明](docs/quickstart.zh-CN.md#制作自己的模板)和
[完整安装指南](docs/authoring.md)安装依赖、下载权重后，在仓库根目录执行：

```powershell
npm --prefix web run build
.\.venv\Scripts\clingframe.exe studio --checkpoint .cache/models/tapnextpp_ckpt.pt --mask-checkpoint .cache/models/sam2.1_hiera_small.pt
```

打开 **http://127.0.0.1:8768**，上传原始视频，选择连续片段并确认输出尺寸和帧率，
选择 **Apply clip** 后，选择清晰的参考帧，
按照左上、右上、右下、左下的顺序指定表面四角，按需标记遮挡对象，然后执行准备。
完成后直接编辑生成的模板。自己的视频由本地服务接收，在线编辑器会显示本地运行说明。

## 示例与适用范围

| 示例 | 模板大小 | 内容 |
| --- | ---: | --- |
| [服装标记](web/public/examples/garment.clingframe) | 1.09 MB | Cooper Hewitt 服装折叠近景，80 帧、960 × 540，保持原始约 29.97 fps，采用 CC BY 3.0。 |
| [布料](web/public/examples/cloth.clingframe) | 706 KB | CC0 DOT 数据集中的真实布料，64 帧、1224 × 1024。 |
| [纸张](web/public/examples/paper.clingframe) | 1.23 MB | CC0 DOT 数据集中的真实纸张，64 帧、1224 × 1024。 |

布料和纸张使用明确设置的 12 fps 展示时间线，原始相机采集帧率未知。
两者属于技术验证素材。服装案例检查了该短镜头中的小型布面标记与手指遮挡。
原始输入、选点和准备命令见[素材来源](docs/inputs.md)。

- 模糊、纹理不足、大幅折叠、表面转向背面和镜头切换会影响追踪。使用连续镜头，并检查自己的输出。
- 原始视频上传限制为 512 MB，允许超过 30 秒及采用可变帧率。选定片段按用户确认的
  尺寸和帧率转换，输出限制为 30 秒、解码 RGB 数据 2 GiB；超过限制时需要缩短片段
  或选择较小尺寸。帧率转换会按时间复制或舍弃部分帧，声音保留所选时间区间。
- 服装案例的一处部分遮挡白色标记未达到通用像素变化检查门槛；具体范围和结果保存在[验证记录](docs/validation.md#garment-panel-marker)。
- 更多服装、包装素材和逐像素分割准确性尚未验证；其他机器上的兼容性、真实用户采用和持续复用也仍待证据。

完整处理记录、数值结果、独立复现和媒体导出检查见[验证记录](docs/validation.md)。

## 开发与许可

项目格式是包含 JSON 几何、视频、掩码和设计素材的 ZIP 文件。
开发者可以依据[格式说明](docs/project-format.md)读取模板，复用 Python 渲染功能，
或者通过 CLI 接入自己的模板生成流程。[贡献指南](CONTRIBUTING.md)说明了检查命令和问题报告方式。

Clingframe 源代码采用 [Apache-2.0](LICENSE)。模型、依赖和素材保留各自的许可证，
具体来源与分发要求见[第三方说明](THIRD_PARTY.md)。
