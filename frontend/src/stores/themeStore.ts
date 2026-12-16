import { create } from "zustand";

export type Theme = "light" | "dark";

// Per origin, so 5173 and 5174 each remember their own choice. Light is the default: an unset,
// unreadable or unknown value is always light (the OS preference is deliberately NOT consulted).
const KEY = "lms.theme";

export function readTheme(): Theme {
  try {
    return localStorage.getItem(KEY) === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

export function applyTheme(theme: Theme): void {
  const root = document.documentElement;
  root.classList.toggle("dark", theme === "dark");
  root.style.colorScheme = theme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "dark" ? "#0b1220" : "#3B6CF6");
}

interface ThemeState {
  theme: Theme;
  setTheme: (theme: Theme) => void;
  toggle: () => void;
}

export const useTheme = create<ThemeState>((set, get) => ({
  theme: readTheme(),
  setTheme: (theme) => {
    try { localStorage.setItem(KEY, theme); } catch { /* storage unavailable: applies for this visit only */ }
    applyTheme(theme);
    set({ theme });
  },
  toggle: () => get().setTheme(get().theme === "dark" ? "light" : "dark"),
}));
