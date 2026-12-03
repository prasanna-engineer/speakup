// voiceSetting.ts — Remembers the Voice chat on/off choice in this browser.
// Storage can be blocked, so every read and write is wrapped in try/catch.

export function loadVoiceChat(): boolean {
  try {
    return localStorage.getItem("speakup_voice_chat") === "on";
  } catch {
    return false;
  }
}

export function saveVoiceChat(on: boolean) {
  try {
    localStorage.setItem("speakup_voice_chat", on ? "on" : "off");
  } catch {
    /* Not saved; it still works until the page is closed */
  }
}
