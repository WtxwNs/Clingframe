import {
  ALL_FORMATS, BufferSource, BufferTarget, CanvasSink, CanvasSource,
  EncodedAudioPacketSource, EncodedPacketSink, Input, Mp4OutputFormat,
  Output, Quality, WebMOutputFormat, canEncodeVideo,
} from 'mediabunny';
import type { EditorState, Project } from './project';
import type { SurfaceRenderer } from './renderer';
import type { MaskFrames } from './masks';
import { sourceCreditText } from './source-credit';

export interface ExportProjectVideoOptions {
  project: Project;
  state: EditorState;
  canvas: HTMLCanvasElement;
  renderer: SurfaceRenderer;
  occlusion?: MaskFrames;
  signal: AbortSignal;
  onProgress: (completed: number, total: number) => void;
}

export async function exportProjectVideo({ project, state, canvas, renderer, occlusion, signal, onProgress }: ExportProjectVideoOptions): Promise<{ bytes: Uint8Array; mime: string; extension: string; frames: number }> {
  signal.throwIfAborted();
  const { width, height, fps, frame_count: total } = project.manifest;
  const bytes = project.files[project.manifest.source];
  if (!bytes?.length) throw new Error('The project source video is missing.');
  if (canvas.width !== width || canvas.height !== height) throw new Error('The export canvas dimensions do not match the project.');
  const comment = sourceCreditText(project);
  const input = new Input({ formats: ALL_FORMATS, source: new BufferSource(bytes) });
  let output: Output | undefined;
  let completed = false;
  const abort = () => input.dispose();
  signal.addEventListener('abort', abort, { once: true });
  try {
    const videoTracks = await input.getVideoTracks();
    const audioTracks = await input.getAudioTracks();
    signal.throwIfAborted();
    if (videoTracks.length !== 1) throw new Error('Export requires exactly one source video track.');
    if (audioTracks.length > 1) throw new Error('Export supports one source audio track. Convert this source to a single audio track.');
    const videoTrack = videoTracks[0];
    if (!await videoTrack.canDecode()) throw new Error('This browser cannot decode the source video for frame-by-frame export.');
    const audioTrack = audioTracks[0];
    const audioCodec = audioTrack ? await audioTrack.getCodec() : undefined;
    if (audioTrack && audioCodec !== 'aac' && audioCodec !== 'opus' && audioCodec !== 'vorbis') {
      throw new Error('Export preserves AAC, Opus or Vorbis source audio. Convert the source audio to one of these codecs.');
    }
    const webm = audioCodec === 'opus' || audioCodec === 'vorbis';
    const codec = webm ? 'vp9' : 'avc';
    const quality = new Quality({ bitrate: 12_000_000 });
    if (!await canEncodeVideo(codec, { width, height, frameRate: fps, quality })) {
      throw new Error(`This browser cannot encode ${codec.toUpperCase()} at ${width} × ${height}. Use a browser with this video encoder enabled.`);
    }
    signal.throwIfAborted();
    const target = new BufferTarget();
    output = new Output({ format: webm ? new WebMOutputFormat() : new Mp4OutputFormat(), target });
    if (comment !== undefined) output.setMetadataTags({ comment });
    const videoSource = new CanvasSource(canvas, { codec, quality, latencyMode: 'quality' });
    output.addVideoTrack(videoSource, { frameRate: fps });
    const audioSource = audioCodec ? new EncodedAudioPacketSource(audioCodec) : undefined;
    if (audioSource) output.addAudioTrack(audioSource);
    await output.start();
    onProgress(0, total);

    // 原音频编码包及时间戳直接复用，保留声音与视频的相对时间。
    if (audioTrack && audioSource) {
      const decoderConfig = await audioTrack.getDecoderConfig();
      if (!decoderConfig) throw new Error('The source audio decoder configuration is missing.');
      let packetCount = 0;
      for await (const packet of new EncodedPacketSink(audioTrack).packets()) {
        signal.throwIfAborted();
        await audioSource.add(packet, packetCount === 0 ? { decoderConfig } : undefined);
        packetCount++;
      }
      if (!packetCount) throw new Error('The source audio track contains no packets.');
      audioSource.close();
    }

    const sink = new CanvasSink(videoTrack, { poolSize: 1 });
    const tolerance = Math.max(.001, .01 / fps);
    let frames = 0;
    for await (const decoded of sink.canvases()) {
      signal.throwIfAborted();
      if (frames >= total) throw new Error(`The source video contains more than the expected ${total} frames.`);
      if (decoded.canvas.width !== width || decoded.canvas.height !== height) throw new Error(`Source frame ${frames} has dimensions that differ from the project.`);
      if (!Number.isFinite(decoded.timestamp) || Math.abs(decoded.timestamp - frames / fps) > tolerance) {
        throw new Error(`Source frame ${frames} does not match the project's constant-frame-rate timeline.`);
      }
      renderer.renderFrame(decoded.canvas, frames, state, occlusion);
      // 编码器处理速度不影响输出帧数或媒体时间戳。
      await videoSource.add(frames / fps, 1 / fps);
      signal.throwIfAborted();
      frames++;
      onProgress(frames, total);
    }
    if (frames !== total) throw new Error(`The source video decoded ${frames} frames; the project requires ${total}.`);
    videoSource.close();
    signal.throwIfAborted();
    await output.finalize();
    signal.throwIfAborted();
    if (!target.buffer?.byteLength) throw new Error('The video encoder produced an empty file.');
    completed = true;
    return { bytes: new Uint8Array(target.buffer), mime: webm ? 'video/webm' : 'video/mp4', extension: webm ? 'webm' : 'mp4', frames };
  } finally {
    signal.removeEventListener('abort', abort);
    input.dispose();
    if (output && !completed && output.state !== 'finalized') await output.cancel();
  }
}
