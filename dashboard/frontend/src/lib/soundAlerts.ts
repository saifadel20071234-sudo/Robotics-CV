/** Synthesized non-intrusive industrial Web Audio alerts (no external audio assets needed). */

let audioCtx: AudioContext | null = null;

function getCtx(): AudioContext | null {
  if (typeof window === "undefined") return null;
  if (!audioCtx) {
    const Ctor = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (Ctor) audioCtx = new Ctor();
  }
  if (audioCtx && audioCtx.state === "suspended") {
    audioCtx.resume().catch(() => {});
  }
  return audioCtx;
}

export function playAlertTone(kind: "review" | "fault"): void {
  const ctx = getCtx();
  if (!ctx) return;

  const now = ctx.currentTime;
  const playBeep = (freq: number, start: number, duration: number, type: OscillatorType) => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, start);
    gain.gain.setValueAtTime(0.001, start);
    gain.gain.exponentialRampToValueAtTime(0.08, start + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.001, start + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(start);
    osc.stop(start + duration);
  };

  if (kind === "review") {
    // Gentle amber two-note chime
    playBeep(660, now, 0.14, "sine");
    playBeep(880, now + 0.16, 0.18, "sine");
  } else {
    // Distinct machine stop / fault double-pulse
    playBeep(440, now, 0.16, "triangle");
    playBeep(330, now + 0.2, 0.24, "triangle");
  }
}
