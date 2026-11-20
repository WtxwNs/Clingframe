import type { Project } from './project';

export function sourceCreditText(project: Project): string | undefined {
  const bytes = project.files['SOURCE.txt'];
  if (bytes === undefined) return undefined;
  if (bytes.byteLength > 64 * 1024) throw new Error('SOURCE.txt exceeds the 64 KiB source credit limit.');
  return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
}
