/**
 * Web Audio API Utilities for VaaniRx:
 * 1. Industrial Cold-Room Noise Synthesizer (82 dB fan hum simulation)
 * 2. PCM Stream Player with instant CLEAR_AUDIO barge-in support
 */

class ColdRoomNoiseGenerator {
  constructor() {
    this.audioCtx = null;
    this.noiseNode = null;
    this.gainNode = null;
    this.filterNode = null;
    this.oscNode = null;
    this.isPlaying = false;
  }

  init() {
    if (!this.audioCtx) {
      const w = /** @type {any} */ (window);
      const AudioContext = w.AudioContext || w.webkitAudioContext;
      this.audioCtx = new AudioContext();
    }
  }

  start() {
    this.init();
    if (this.audioCtx.state === 'suspended') {
      this.audioCtx.resume();
    }
    if (this.isPlaying) return;

    const bufferSize = this.audioCtx.sampleRate * 2;
    const noiseBuffer = this.audioCtx.createBuffer(1, bufferSize, this.audioCtx.sampleRate);
    const output = noiseBuffer.getChannelData(0);
    // Brown / Pink noise for deep industrial ambient hum
    let lastOut = 0.0;
    for (let i = 0; i < bufferSize; i++) {
      const white = Math.random() * 2 - 1;
      output[i] = (lastOut + (0.02 * white)) / 1.02;
      lastOut = output[i];
      output[i] *= 3.5;
    }

    this.noiseNode = this.audioCtx.createBufferSource();
    this.noiseNode.buffer = noiseBuffer;
    this.noiseNode.loop = true;

    // Lowpass filter for HVAC blower rumble
    this.filterNode = this.audioCtx.createBiquadFilter();
    this.filterNode.type = 'lowpass';
    this.filterNode.frequency.value = 380;

    // 120Hz electrical compressor hum oscillator
    this.oscNode = this.audioCtx.createOscillator();
    this.oscNode.type = 'sine';
    this.oscNode.frequency.value = 120;

    const oscGain = this.audioCtx.createGain();
    oscGain.gain.value = 0.15;
    this.oscNode.connect(oscGain);

    this.gainNode = this.audioCtx.createGain();
    // 82 dB ambient simulation calibrated to comfortable listening level
    this.gainNode.gain.setValueAtTime(0.001, this.audioCtx.currentTime);
    this.gainNode.gain.exponentialRampToValueAtTime(0.10, this.audioCtx.currentTime + 0.5);

    this.noiseNode.connect(this.filterNode);
    this.filterNode.connect(this.gainNode);
    oscGain.connect(this.gainNode);
    this.gainNode.connect(this.audioCtx.destination);

    this.noiseNode.start(0);
    this.oscNode.start(0);
    this.isPlaying = true;
  }

  stop() {
    if (!this.isPlaying) return;
    try {
      if (this.gainNode && this.audioCtx) {
        this.gainNode.gain.exponentialRampToValueAtTime(0.0001, this.audioCtx.currentTime + 0.3);
      }
      setTimeout(() => {
        if (this.noiseNode) {
          this.noiseNode.stop();
          this.noiseNode.disconnect();
          this.noiseNode = null;
        }
        if (this.oscNode) {
          this.oscNode.stop();
          this.oscNode.disconnect();
          this.oscNode = null;
        }
        this.isPlaying = false;
      }, 350);
    } catch (e) {
      console.warn("Noise stop error:", e);
      this.isPlaying = false;
    }
  }
}

export const coldRoomNoise = new ColdRoomNoiseGenerator();

class PCMPlayer {
  constructor(sampleRate = 24000) {
    this.sampleRate = sampleRate;
    this.audioCtx = null;
    this.scheduledTime = 0;
    this.activeSources = [];
  }

  init() {
    if (!this.audioCtx) {
      const w = /** @type {any} */ (window);
      const AudioContext = w.AudioContext || w.webkitAudioContext;
      this.audioCtx = new AudioContext({ sampleRate: this.sampleRate });
    }
    if (this.audioCtx.state === 'suspended') {
      this.audioCtx.resume();
    }
  }

  playChunk(base64Data) {
    this.init();
    const binaryStr = window.atob(base64Data);
    const len = binaryStr.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) {
      bytes[i] = binaryStr.charCodeAt(i);
    }
    
    // 16-bit PCM to Float32
    const int16Array = new Int16Array(bytes.buffer);
    const float32Array = new Float32Array(int16Array.length);
    for (let i = 0; i < int16Array.length; i++) {
      float32Array[i] = int16Array[i] / 32768.0;
    }

    const audioBuffer = this.audioCtx.createBuffer(1, float32Array.length, this.sampleRate);
    audioBuffer.getChannelData(0).set(float32Array);

    const source = this.audioCtx.createBufferSource();
    source.buffer = audioBuffer;
    source.connect(this.audioCtx.destination);

    const currentTime = this.audioCtx.currentTime;
    if (this.scheduledTime < currentTime) {
      this.scheduledTime = currentTime + 0.02; // Small 20ms jitter buffer
    }

    source.start(this.scheduledTime);
    this.scheduledTime += audioBuffer.duration;
    this.activeSources.push(source);

    source.onended = () => {
      const idx = this.activeSources.indexOf(source);
      if (idx > -1) {
        this.activeSources.splice(idx, 1);
      }
    };
  }

  clearAudio() {
    console.log("[PCMPlayer] Immediate barge-in stop: Clearing audio queue");
    for (const source of this.activeSources) {
      try {
        source.stop();
        source.disconnect();
      } catch {
        // Ignored
      }
    }
    this.activeSources = [];
    if (this.audioCtx) {
      this.scheduledTime = this.audioCtx.currentTime;
    }
  }
}

export const pcmPlayer = new PCMPlayer(24000);
