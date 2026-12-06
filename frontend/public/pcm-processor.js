// @ts-nocheck
/* global AudioWorkletProcessor, registerProcessor */
class PCMProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this._buffer = [];
    this._chunkSize = 2048;
    this._isSpeaking = false;
    this._silenceFrames = 0;
    this._speechFrames = 0;
    this._coldRoomMode = false;
    this._noiseFloor = 0.002;
    this._baseSpeech = 0.006;
    this._baseSilence = 0.004;

    this.port.onmessage = (e) => {
      if (e.data && e.data.type === 'SET_COLD_ROOM_MODE') {
        this._coldRoomMode = Boolean(e.data.enabled);
        this._baseSpeech = this._coldRoomMode ? 0.009 : 0.006;
        this._baseSilence = this._coldRoomMode ? 0.006 : 0.004;
      }
    };
  }

  _rms(samples) {
    let sum = 0;
    for (let i = 0; i < samples.length; i++) sum += samples[i] * samples[i];
    return Math.sqrt(sum / samples.length);
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || !input[0]) return true;

    const channelData = input[0];
    const energy = this._rms(channelData);

    if (!this._isSpeaking) {
      const alpha = energy > this._noiseFloor ? 0.01 : 0.05;
      this._noiseFloor = Math.min(0.008, this._noiseFloor * (1 - alpha) + energy * alpha);
    }

    if (energy > Math.max(this._baseSpeech, this._noiseFloor * 1.8)) {
      this._silenceFrames = 0;
      this._speechFrames++;
      if (!this._isSpeaking && this._speechFrames >= 2) {
        this._isSpeaking = true;
        this.port.postMessage({ type: 'VAD_START', energy, noiseFloor: this._noiseFloor });
      }
    } else if (energy < Math.max(this._baseSilence, this._noiseFloor * 1.3)) {
      this._speechFrames = 0;
      if (this._isSpeaking) {
        this._silenceFrames++;
        if (this._silenceFrames >= 35) {
          this._isSpeaking = false;
          this._silenceFrames = 0;
          this.port.postMessage({ type: 'VAD_END' });
        }
      }
    }

    // Always stream real mic PCM to Gemini Live (never mute with zeros)
    for (let i = 0; i < channelData.length; i++) {
      this._buffer.push(channelData[i]);
    }

    while (this._buffer.length >= this._chunkSize) {
      const chunk = this._buffer.splice(0, this._chunkSize);
      const pcm = new Int16Array(chunk.length);
      for (let i = 0; i < chunk.length; i++) {
        const s = Math.max(-1, Math.min(1, chunk[i]));
        pcm[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
      }
      this.port.postMessage({ type: 'PCM_CHUNK', buffer: pcm.buffer }, [pcm.buffer]);
    }

    return true;
  }
}

registerProcessor('pcm-processor', PCMProcessor);
