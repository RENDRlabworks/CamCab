export type Theme = "dark" | "light";

export const THEME_KEY = "camcab:theme";

/** Browser chrome colour per theme. Matches --background in globals.css. */
export const THEME_COLOR: Record<Theme, string> = {
  dark: "#0a0a0b",
  light: "#e4e6e7",
};

/**
 * Runs in <head> before first paint. Dark is the default look, light is a
 * choice the collector makes and we remember.
 */
export const THEME_SCRIPT = `(function(){var t="dark";try{if(localStorage.getItem("${THEME_KEY}")==="light")t="light"}catch(e){}document.documentElement.dataset.theme=t;var m=document.querySelector('meta[name="theme-color"]');if(m)m.content=t==="light"?"${THEME_COLOR.light}":"${THEME_COLOR.dark}"})()`;

export function readTheme(): Theme {
  return document.documentElement.dataset.theme === "light" ? "light" : "dark";
}

export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme;
  document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')?.setAttribute("content", THEME_COLOR[theme]);
  try {
    localStorage.setItem(THEME_KEY, theme);
  } catch {
    // Private mode: the choice lasts until the tab closes.
  }
}
