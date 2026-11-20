export class SourceAudio {
  private context?: AudioContext;
  private media?: HTMLVideoElement;
  private source?: MediaElementAudioSourceNode;
  private monitor?: GainNode;
  private destination?: MediaStreamAudioDestinationNode;
  private muted = true;

  setMuted(media: HTMLVideoElement, muted: boolean) {
    this.muted = muted;
    if (media === this.media && this.monitor) {
      media.muted = false;
      this.monitor.gain.value = muted ? 0 : 1;
    } else media.muted = muted;
  }

  async capture(media: HTMLVideoElement): Promise<MediaStreamTrack[]> {
    if (!this.context) this.context = new AudioContext();
    if (this.media !== media) {
      this.release();
      this.media = media;
      this.source = this.context.createMediaElementSource(media);
      this.monitor = this.context.createGain();
      this.destination = this.context.createMediaStreamDestination();
      this.source.connect(this.monitor);
      this.monitor.connect(this.context.destination);
      this.source.connect(this.destination);
    }
    media.muted = false;
    this.monitor!.gain.value = 0;
    await this.context.resume();
    if (this.context.state !== 'running') throw new Error('The browser could not start audio capture. Click Export video again to allow audio processing.');
    return this.destination!.stream.getAudioTracks().map(track => track.clone());
  }

  restore(media: HTMLVideoElement) { this.setMuted(media, this.muted); }

  release() {
    this.source?.disconnect();
    this.monitor?.disconnect();
    this.destination?.stream.getTracks().forEach(track => track.stop());
    this.media = undefined;
    this.source = undefined;
    this.monitor = undefined;
    this.destination = undefined;
  }
}
