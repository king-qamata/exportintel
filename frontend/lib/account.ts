import type { UserAccount } from "./types";

export const ACTIVE_ACCOUNT_STORAGE_KEY = "exportintel_active_account";

export function loadActiveAccount(): UserAccount | null {
  if (typeof window === "undefined") {
    return null;
  }

  const raw = window.localStorage.getItem(ACTIVE_ACCOUNT_STORAGE_KEY);
  if (!raw) {
    return null;
  }

  try {
    return JSON.parse(raw) as UserAccount;
  } catch {
    return null;
  }
}

export function saveActiveAccount(account: UserAccount): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.setItem(ACTIVE_ACCOUNT_STORAGE_KEY, JSON.stringify(account));
  window.dispatchEvent(new Event("exportintel-account-changed"));
}

export function clearActiveAccount(): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.removeItem(ACTIVE_ACCOUNT_STORAGE_KEY);
  window.dispatchEvent(new Event("exportintel-account-changed"));
}
