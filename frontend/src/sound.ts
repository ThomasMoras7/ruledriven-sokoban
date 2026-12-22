import clickUrl from "./assets/sounds/click.ogg";
import pushUrl from "./assets/sounds/push.ogg";
import step1Url from "./assets/sounds/step-1.ogg";
import step2Url from "./assets/sounds/step-2.ogg";
import step3Url from "./assets/sounds/step-3.ogg";
import targetUrl from "./assets/sounds/target.ogg";
import winUrl from "./assets/sounds/win.ogg";

export type SoundName = "click" | "push" | "step" | "target" | "win";

// Short CC0 sounds from Kenney (see assets/sounds/LICENSE.txt). Each sound is
// preloaded once; the step sound rotates through three takes so repeated moves
// do not sound mechanical.
const SOUNDS: Record<SoundName, { urls: string[]; volume: number }> = {
  click: { urls: [clickUrl], volume: 0.35 },
  step: { urls: [step1Url, step2Url, step3Url], volume: 0.4 },
  push: { urls: [pushUrl], volume: 0.65 },
  target: { urls: [targetUrl], volume: 0.75 },
  win: { urls: [winUrl], volume: 0.8 },
};

const players = Object.fromEntries(
  (Object.keys(SOUNDS) as SoundName[]).map((name) => [
    name,
    SOUNDS[name].urls.map((url) => {
      const audio = new Audio(url);
      audio.preload = "auto";
      audio.volume = SOUNDS[name].volume;
      return audio;
    }),
  ]),
) as Record<SoundName, HTMLAudioElement[]>;

const cursors: Record<SoundName, number> = { click: 0, push: 0, step: 0, target: 0, win: 0 };

export function playSound(name: SoundName) {
  const pool = players[name];
  const audio = pool[cursors[name] % pool.length];
  cursors[name] += 1;
  try {
    audio.currentTime = 0;
    void audio.play().catch(() => {
      // Playback can be blocked before a user gesture; sound is optional.
    });
  } catch {
    // Ignore audio errors so the game keeps working.
  }
}
