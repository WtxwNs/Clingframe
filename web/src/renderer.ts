import type { EditorState, Project } from './project';
import { frameAt } from './project';
import type { MaskFrames } from './masks';

const vertexSource = `#version 300 es
in vec2 a_position;
in vec2 a_uv;
in float a_confidence;
uniform vec2 u_resolution;
out vec2 v_uv;
out float v_confidence;
void main() {
  gl_Position = vec4(a_position.x / u_resolution.x * 2.0 - 1.0, 1.0 - a_position.y / u_resolution.y * 2.0, 0.0, 1.0);
  v_uv = a_uv;
  v_confidence = a_confidence;
}`;

const fragmentSource = `#version 300 es
precision highp float;
uniform sampler2D u_source;
uniform sampler2D u_art;
uniform sampler2D u_occlusion;
uniform vec2 u_resolution;
uniform int u_mode;
uniform int u_blend;
uniform bool u_has_occlusion;
uniform float u_opacity;
uniform float u_confidence;
in vec2 v_uv;
in float v_confidence;
out vec4 out_color;
void main() {
  if (u_mode == 0) { out_color = texture(u_source, v_uv); return; }
  if (u_mode == 2) { out_color = vec4(vec3(1.0, .67, .25) * .65, .65); return; }
  vec2 screen_uv = vec2(gl_FragCoord.x / u_resolution.x, 1.0 - gl_FragCoord.y / u_resolution.y);
  vec4 art = texture(u_art, v_uv);
  vec3 source = texture(u_source, screen_uv).rgb;
  float alpha = art.a * u_opacity * smoothstep(u_confidence, min(1.0, u_confidence + .15), v_confidence);
  if (u_has_occlusion) alpha *= 1.0 - texture(u_occlusion, screen_uv).r;
  vec3 color = art.a > .00001 ? art.rgb / art.a : vec3(0.0);
  if (u_blend == 1) color *= source;
  if (u_blend == 2) color = 1.0 - (1.0 - color) * (1.0 - source);
  out_color = vec4(color * alpha, alpha);
}`;

export class SurfaceRenderer {
  readonly canvas: HTMLCanvasElement;
  private gl: WebGL2RenderingContext;
  private program: WebGLProgram;
  private vertices: WebGLBuffer;
  private indices: WebGLBuffer;
  private textures: WebGLTexture[];
  private project?: Project;
  private mesh = new Float32Array();
  private triangles = new Uint32Array();
  private lines = new Uint32Array();
  private uniforms: Record<string, WebGLUniformLocation | null> = {};
  private preview?: { frame: number; positions: number[][] };

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    const gl = canvas.getContext('webgl2', { alpha: false, antialias: true, preserveDrawingBuffer: true });
    if (!gl) throw new Error('This browser needs WebGL 2 to render tracked surfaces. Enable hardware acceleration or use a current Chrome, Edge, Firefox or Safari.');
    this.gl = gl;
    const compile = (type: number, source: string) => {
      const shader = gl.createShader(type);
      if (!shader) throw new Error('The browser could not allocate a graphics shader.');
      gl.shaderSource(shader, source); gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader) || 'The surface shader did not compile.');
      return shader;
    };
    const program = gl.createProgram();
    if (!program) throw new Error('The browser could not allocate a graphics program.');
    gl.attachShader(program, compile(gl.VERTEX_SHADER, vertexSource));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fragmentSource));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) || 'The surface renderer could not start.');
    this.program = program;
    gl.useProgram(program);
    this.vertices = gl.createBuffer()!; this.indices = gl.createBuffer()!;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.vertices);
    for (const [name, size, offset] of [['a_position', 2, 0], ['a_uv', 2, 8], ['a_confidence', 1, 16]] as const) {
      const location = gl.getAttribLocation(program, name);
      gl.enableVertexAttribArray(location); gl.vertexAttribPointer(location, size, gl.FLOAT, false, 20, offset);
    }
    for (const name of ['resolution', 'mode', 'blend', 'has_occlusion', 'opacity', 'confidence', 'source', 'art', 'occlusion']) this.uniforms[name] = gl.getUniformLocation(program, `u_${name}`);
    this.textures = [0, 1, 2].map(index => {
      const texture = gl.createTexture()!;
      gl.activeTexture(gl.TEXTURE0 + index); gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 0]));
      return texture;
    });
    gl.uniform1i(this.uniforms.source, 0); gl.uniform1i(this.uniforms.art, 1); gl.uniform1i(this.uniforms.occlusion, 2);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }

  setProject(project: Project) {
    const max = this.gl.getParameter(this.gl.MAX_TEXTURE_SIZE) as number;
    if (project.manifest.width > max || project.manifest.height > max) throw new Error(`This video exceeds your browser's ${max}px texture limit.`);
    this.project = project;
    this.preview = undefined;
    this.canvas.width = project.manifest.width; this.canvas.height = project.manifest.height;
    this.gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    this.mesh = new Float32Array(project.surface.uv.length * 5);
    this.triangles = new Uint32Array(project.surface.triangles.flat());
    this.lines = new Uint32Array(project.surface.triangles.flatMap(([a, b, c]) => [a, b, b, c, c, a]));
  }

  updateArtwork(artwork: HTMLCanvasElement) { this.upload(1, artwork); }
  previewFrame(frame?: number, positions?: number[][]) { this.preview = frame !== undefined && positions ? { frame, positions } : undefined; }

  private upload(index: number, source: TexImageSource) {
    const gl = this.gl;
    gl.activeTexture(gl.TEXTURE0 + index); gl.bindTexture(gl.TEXTURE_2D, this.textures[index]);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, index === 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, source);
  }

  render(video: HTMLVideoElement, state: EditorState, occlusion?: MaskFrames, grid = false, original = false, frameTime = video.currentTime) {
    if (!this.project || video.readyState < 2) return;
    this.renderFrame(video, frameAt(frameTime, this.project.manifest), state, occlusion, grid, original);
  }

  renderFrame(source: TexImageSource, frame: number, state: EditorState, occlusion?: MaskFrames, grid = false, original = false) {
    if (!this.project) throw new Error('Open a surface project before rendering a frame.');
    if (!Number.isInteger(frame) || frame < 0 || frame >= this.project.manifest.frame_count) throw new Error(`Frame ${frame} is outside this surface project.`);
    const gl = this.gl;
    if (gl.isContextLost()) throw new Error('The graphics context was lost. Reload the editor and reopen your saved project.');
    const { width, height } = this.project.manifest;
    this.upload(0, source);
    gl.useProgram(this.program);
    gl.uniform2f(this.uniforms.resolution, width, height);
    gl.uniform1i(this.uniforms.mode, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.vertices);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 0, 0, 1, width, 0, 1, 0, 1, 0, height, 0, 1, 1, width, height, 1, 1, 1]), gl.DYNAMIC_DRAW);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    if (original) return;
    if (occlusion) {
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.textures[2]);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, width, height, 0, gl.RED, gl.UNSIGNED_BYTE, occlusion.at(frame));
    }
    const positions = this.preview?.frame === frame ? this.preview.positions : this.project.surface.vertices[frame];
    positions.forEach((point, index) => this.mesh.set([point[0], point[1], ...this.project!.surface.uv[index], this.project!.surface.confidence[frame][index]], index * 5));
    gl.bufferData(gl.ARRAY_BUFFER, this.mesh, gl.DYNAMIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.indices);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, this.triangles, gl.STATIC_DRAW);
    gl.uniform1i(this.uniforms.mode, 1);
    gl.uniform1i(this.uniforms.blend, ['normal', 'multiply', 'screen'].indexOf(state.blend));
    gl.uniform1i(this.uniforms.has_occlusion, occlusion ? 1 : 0);
    gl.uniform1f(this.uniforms.opacity, 1);
    gl.uniform1f(this.uniforms.confidence, Math.min(.99, state.confidence));
    gl.drawElements(gl.TRIANGLES, this.triangles.length, gl.UNSIGNED_INT, 0);
    if (grid) {
      gl.uniform1i(this.uniforms.mode, 2);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, this.lines, gl.STATIC_DRAW);
      gl.drawElements(gl.LINES, this.lines.length, gl.UNSIGNED_INT, 0);
    }
  }
}
