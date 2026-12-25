import type { AuthAdapter, AuthCredentials, AuthSession } from './types';

import { getToken, removeToken, setToken } from './utils';

const API_URL = process.env.EXPO_PUBLIC_API_URL ?? '';
const TRAILING_SLASH_RE = /\/$/;

/**
 * Custom REST / JWT auth adapter (managed by setup.py).
 * Switch providers anytime with: `python3 setup.py` -> Category 10 (Auth Provider)
 * or `python3 setup.py --auth <supabase|firebase|clerk|custom>`.
 */
export const authProvider: AuthAdapter = {
  provider: 'custom',

  async signIn({ email, password }: AuthCredentials): Promise<AuthSession> {
    if (!API_URL) {
      throw new Error('EXPO_PUBLIC_API_URL is not configured in .env');
    }
    const res = await fetch(`${API_URL.replace(TRAILING_SLASH_RE, '')}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      throw new Error(`Sign-in failed (${res.status})`);
    }
    const data = await res.json();
    const session: AuthSession = {
      accessToken: data.accessToken ?? data.token,
      refreshToken: data.refreshToken ?? null,
      user: {
        id: String(data.user?.id ?? ''),
        email: data.user?.email ?? email,
        displayName: data.user?.name ?? null,
      },
    };
    await setToken({
      access: session.accessToken,
      refresh: session.refreshToken ?? '',
    });
    return session;
  },

  async signUp({ email, password }: AuthCredentials): Promise<AuthSession | null> {
    if (!API_URL) {
      throw new Error('EXPO_PUBLIC_API_URL is not configured in .env');
    }
    const res = await fetch(`${API_URL.replace(TRAILING_SLASH_RE, '')}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      throw new Error(`Sign-up failed (${res.status})`);
    }
    return null;
  },

  async signOut(): Promise<void> {
    await removeToken();
  },

  async getSession(): Promise<AuthSession | null> {
    const token = getToken();
    if (!token?.access) {
      return null;
    }
    return {
      accessToken: token.access,
      refreshToken: token.refresh,
      user: { id: '', email: null },
    };
  },
};
