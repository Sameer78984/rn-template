"""Swappable, strictly isolated auth provider generator (`custom`, `supabase`, `firebase`, `clerk`).

How isolation works:
- Only the **active** provider's SDK import and code are written to `src/lib/auth/provider.ts`.
- `src/lib/auth/use-social-auth.ts` is generated strictly for the active provider + selected OAuth providers.
- `src/features/auth/login-screen.tsx` is a single unified Sign In / Sign Up screen using inline SVG icons.
- `src/app/_layout.tsx` and `src/app/(app)/_layout.tsx` use marker-managed blocks to add `<ClerkProvider>` /
  Clerk's `useAuth()` guard or strip every Clerk reference when switching to any other provider.
- Missing `EXPO_PUBLIC_*` placeholders are appended to `.env` without overwriting existing values.

To add a new provider: add one entry to `AUTH_PROVIDERS` with `label`, `packages`, `env`, and `template`.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from . import ui
from .pm import PM_CONFIG, detect_current_pm
from .ui import _installed_in_project, load_state, run_step, update_file


AUTH_PROVIDER_CUSTOM_TS = """import type { AuthAdapter, AuthCredentials, AuthSession } from './types';

import { getToken, removeToken, setToken } from './utils';

const API_URL = process.env.EXPO_PUBLIC_API_URL ?? '';
const TRAILING_SLASH_RE = /\\/$/;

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
"""

AUTH_PROVIDER_SUPABASE_TS = """import type { AuthAdapter, AuthCredentials, AuthSession } from './types';
import { createClient } from '@supabase/supabase-js';

import { storage } from '@/lib/storage';

const SUPABASE_URL = process.env.EXPO_PUBLIC_SUPABASE_URL ?? '';
const SUPABASE_ANON_KEY = process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY ?? '';

if (!SUPABASE_URL || !SUPABASE_ANON_KEY) {
  console.warn(
    '[auth/supabase] Missing EXPO_PUBLIC_SUPABASE_URL or EXPO_PUBLIC_SUPABASE_ANON_KEY in .env',
  );
}

const storageAdapter = {
  getItem: (key: string) => storage.getString(key) ?? null,
  setItem: (key: string, value: string) => storage.set(key, value),
  removeItem: (key: string) => storage.remove(key),
};

export const supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY, {
  auth: {
    storage: storageAdapter,
    autoRefreshToken: true,
    persistSession: true,
    detectSessionInUrl: false,
  },
});

export const authProvider: AuthAdapter = {
  provider: 'supabase',

  async signIn({ email, password }: AuthCredentials): Promise<AuthSession> {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password });
    if (error || !data.session) {
      throw error ?? new Error('No Supabase session returned');
    }
    return {
      accessToken: data.session.access_token,
      refreshToken: data.session.refresh_token,
      user: {
        id: data.session.user.id,
        email: data.session.user.email ?? null,
        displayName: (data.session.user.user_metadata?.full_name as string | undefined) ?? null,
      },
    };
  },

  async signUp({ email, password }: AuthCredentials): Promise<AuthSession | null> {
    const { data, error } = await supabase.auth.signUp({ email, password });
    if (error) {
      throw error;
    }
    if (!data.session) {
      return null;
    }
    return {
      accessToken: data.session.access_token,
      refreshToken: data.session.refresh_token,
      user: {
        id: data.session.user.id,
        email: data.session.user.email ?? null,
      },
    };
  },

  async signOut(): Promise<void> {
    const { error } = await supabase.auth.signOut();
    if (error) {
      throw error;
    }
  },

  async getSession(): Promise<AuthSession | null> {
    const { data } = await supabase.auth.getSession();
    const session = data.session;
    if (!session) {
      return null;
    }
    return {
      accessToken: session.access_token,
      refreshToken: session.refresh_token,
      user: {
        id: session.user.id,
        email: session.user.email ?? null,
      },
    };
  },
};
"""

AUTH_PROVIDER_FIREBASE_TS = """import type { AuthAdapter, AuthCredentials, AuthSession } from './types';
import { getApps, initializeApp } from 'firebase/app';
import {
  createUserWithEmailAndPassword,
  getAuth,
  signInWithEmailAndPassword,
  signOut as firebaseSignOut,
} from 'firebase/auth';

const firebaseConfig = {
  apiKey: process.env.EXPO_PUBLIC_FIREBASE_API_KEY ?? '',
  authDomain: process.env.EXPO_PUBLIC_FIREBASE_AUTH_DOMAIN ?? '',
  projectId: process.env.EXPO_PUBLIC_FIREBASE_PROJECT_ID ?? '',
  storageBucket: process.env.EXPO_PUBLIC_FIREBASE_STORAGE_BUCKET ?? '',
  messagingSenderId: process.env.EXPO_PUBLIC_FIREBASE_MESSAGING_SENDER_ID ?? '',
  appId: process.env.EXPO_PUBLIC_FIREBASE_APP_ID ?? '',
};

if (!firebaseConfig.apiKey || !firebaseConfig.projectId) {
  console.warn('[auth/firebase] Missing EXPO_PUBLIC_FIREBASE_* config values in .env');
}

export const firebaseApp = getApps().length ? getApps()[0] : initializeApp(firebaseConfig);
export const firebaseAuth = getAuth(firebaseApp);

export const authProvider: AuthAdapter = {
  provider: 'firebase',

  async signIn({ email, password }: AuthCredentials): Promise<AuthSession> {
    const cred = await signInWithEmailAndPassword(firebaseAuth, email, password);
    const accessToken = await cred.user.getIdToken();
    return {
      accessToken,
      refreshToken: cred.user.refreshToken,
      user: {
        id: cred.user.uid,
        email: cred.user.email,
        displayName: cred.user.displayName,
      },
    };
  },

  async signUp({ email, password }: AuthCredentials): Promise<AuthSession | null> {
    const cred = await createUserWithEmailAndPassword(firebaseAuth, email, password);
    const accessToken = await cred.user.getIdToken();
    return {
      accessToken,
      refreshToken: cred.user.refreshToken,
      user: {
        id: cred.user.uid,
        email: cred.user.email,
        displayName: cred.user.displayName,
      },
    };
  },

  async signOut(): Promise<void> {
    await firebaseSignOut(firebaseAuth);
  },

  async getSession(): Promise<AuthSession | null> {
    const user = firebaseAuth.currentUser;
    if (!user) {
      return null;
    }
    const accessToken = await user.getIdToken();
    return {
      accessToken,
      refreshToken: user.refreshToken,
      user: {
        id: user.uid,
        email: user.email,
        displayName: user.displayName,
      },
    };
  },
};
"""

AUTH_PROVIDER_CLERK_TS = """import type { AuthAdapter, AuthCredentials, AuthSession } from './types';

import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

import { storage } from '@/lib/storage';

export const CLERK_PUBLISHABLE_KEY = process.env.EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY ?? '';

if (!CLERK_PUBLISHABLE_KEY) {
  console.warn('[auth/clerk] Missing EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY in .env');
}

/**
 * Encrypted token cache using expo-secure-store on iOS/Android
 * (falls back to @/lib/storage on web).
 * Wired automatically into <ClerkProvider> in src/app/_layout.tsx by setup.py.
 */
export const clerkTokenCache = {
  async getToken(key: string): Promise<string | null> {
    if (Platform.OS === 'web') {
      return storage.getString(key) ?? null;
    }
    return SecureStore.getItemAsync(key);
  },
  async saveToken(key: string, value: string): Promise<void> {
    if (Platform.OS === 'web') {
      storage.set(key, value);
      return;
    }
    await SecureStore.setItemAsync(key, value);
  },
  async clearToken(key: string): Promise<void> {
    if (Platform.OS === 'web') {
      storage.remove(key);
      return;
    }
    await SecureStore.deleteItemAsync(key);
  },
};

/**
 * Clerk uses React hooks (`useSignIn`, `useSignUp`, `useAuth`) inside components.
 * Use those hooks directly with `<ClerkProvider>` and `clerkTokenCache`.
 */
export const authProvider: AuthAdapter = {
  provider: 'clerk',
  async signIn(_credentials: AuthCredentials): Promise<AuthSession> {
    throw new Error('Use Clerk `useSignIn()` hook inside a component wrapped in <ClerkProvider>.');
  },
  async signUp(_credentials: AuthCredentials): Promise<AuthSession | null> {
    throw new Error('Use Clerk `useSignUp()` hook inside a component wrapped in <ClerkProvider>.');
  },
  async signOut(): Promise<void> {
    throw new Error('Use Clerk `useAuth().signOut()` hook inside a component wrapped in <ClerkProvider>.');
  },
  async getSession(): Promise<AuthSession | null> {
    return null;
  },
};
"""

AUTH_PROVIDERS: dict[str, dict[str, object]] = {
    "custom": {
        "label": "Custom REST / JWT (default)",
        "packages": [],
        "env": {
            "EXPO_PUBLIC_API_URL": "https://dummyjson.com/",
        },
        "template": AUTH_PROVIDER_CUSTOM_TS,
    },
    "supabase": {
        "label": "Supabase Auth",
        "packages": ["@supabase/supabase-js"],
        "env": {
            "EXPO_PUBLIC_SUPABASE_URL": "https://YOUR_PROJECT.supabase.co",
            "EXPO_PUBLIC_SUPABASE_ANON_KEY": "your-supabase-anon-key",
        },
        "template": AUTH_PROVIDER_SUPABASE_TS,
    },
    "firebase": {
        "label": "Firebase Auth",
        "packages": ["firebase"],
        "env": {
            "EXPO_PUBLIC_FIREBASE_API_KEY": "your-firebase-api-key",
            "EXPO_PUBLIC_FIREBASE_AUTH_DOMAIN": "your-project.firebaseapp.com",
            "EXPO_PUBLIC_FIREBASE_PROJECT_ID": "your-project-id",
            "EXPO_PUBLIC_FIREBASE_STORAGE_BUCKET": "your-project.appspot.com",
            "EXPO_PUBLIC_FIREBASE_MESSAGING_SENDER_ID": "000000000000",
            "EXPO_PUBLIC_FIREBASE_APP_ID": "1:000000000000:web:xxxxxxxx",
        },
        "template": AUTH_PROVIDER_FIREBASE_TS,
    },
    "clerk": {
        "label": "Clerk Auth (Expo)",
        "packages": ["@clerk/expo", "expo-secure-store", "expo-auth-session", "expo-web-browser"],
        "env": {
            "EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY": "pk_test_your_publishable_key",
        },
        "template": AUTH_PROVIDER_CLERK_TS,
    },
}


OAUTH_OPTIONS: dict[str, dict[str, str]] = {
    "google": {"label": "Google", "clerk_strategy": "oauth_google", "supabase_provider": "google"},
    "microsoft": {"label": "Microsoft", "clerk_strategy": "oauth_microsoft", "supabase_provider": "azure"},
    "apple": {"label": "Apple", "clerk_strategy": "oauth_apple", "supabase_provider": "apple"},
    "github": {"label": "GitHub", "clerk_strategy": "oauth_github", "supabase_provider": "github"},
}


def parse_oauth_list(raw: str) -> list[str]:
    text = raw.strip().lower()
    if not text or text in ("none", "off", "0"):
        return []
    num_map = {"1": "google", "2": "microsoft", "3": "apple", "4": "github"}
    out: list[str] = []
    for part in re.split(r"[,\s]+", text):
        token = num_map.get(part, part)
        if token in OAUTH_OPTIONS and token not in out:
            out.append(token)
    return out


def render_use_social_auth(provider: str, oauth_providers: list[str]) -> str:
    strategies = [OAUTH_OPTIONS[o]["clerk_strategy"] for o in oauth_providers if o in OAUTH_OPTIONS]
    if not strategies:
        return """import { useState } from 'react';

export type SocialStrategy = never;

export function useSocialAuth() {
  const [loadingStrategy] = useState<string | null>(null);
  const handleSocialAuth = async (_strategy: SocialStrategy) => {};
  return { handleSocialAuth, loadingStrategy };
}

export default useSocialAuth;
"""
    union_type = " | ".join(f"'{s}'" for s in strategies)
    label_cases = "\n".join(
        f"  {OAUTH_OPTIONS[o]['clerk_strategy']}: '{OAUTH_OPTIONS[o]['label']}',"
        for o in oauth_providers if o in OAUTH_OPTIONS
    )

    if provider == "clerk":
        return f"""import {{ useSSO }} from '@clerk/expo';
import {{ useState }} from 'react';
import {{ Alert }} from 'react-native';

export type SocialStrategy = {union_type};

const PROVIDER_LABELS: Record<SocialStrategy, string> = {{
{label_cases}
}};

export function useSocialAuth() {{
  const [loadingStrategy, setLoadingStrategy] = useState<SocialStrategy | null>(null);
  const {{ startSSOFlow }} = useSSO();

  const handleSocialAuth = async (strategy: SocialStrategy) => {{
    if (loadingStrategy) {{
      return; // guard against concurrent flows
    }}
    setLoadingStrategy(strategy);
    const provider = PROVIDER_LABELS[strategy];
    try {{
      const {{ createdSessionId, setActive }} = await startSSOFlow({{ strategy }});
      if (!createdSessionId || !setActive) {{
        Alert.alert(
          'Sign-in incomplete',
          `${{provider}} sign-in did not complete. Please try again.`,
        );
        return;
      }}
      await setActive({{ session: createdSessionId }});
    }}
    catch (error) {{
      console.error('Error in social auth:', error);
      Alert.alert('Error', `Failed to sign in with ${{provider}}. Please try again.`);
    }}
    finally {{
      setLoadingStrategy(null);
    }}
  }};

  return {{ handleSocialAuth, loadingStrategy }};
}}

export default useSocialAuth;
"""

    if provider == "supabase":
        supa_cases = "\n".join(
            f"  {OAUTH_OPTIONS[o]['clerk_strategy']}: '{OAUTH_OPTIONS[o]['supabase_provider']}',"
            for o in oauth_providers if o in OAUTH_OPTIONS
        )
        return f"""import {{ useState }} from 'react';
import {{ Alert }} from 'react-native';

import {{ supabase }} from './provider';

export type SocialStrategy = {union_type};

const PROVIDER_LABELS: Record<SocialStrategy, string> = {{
{label_cases}
}};

const SUPABASE_PROVIDERS: Record<SocialStrategy, 'google' | 'azure' | 'apple' | 'github'> = {{
{supa_cases}
}};

export function useSocialAuth() {{
  const [loadingStrategy, setLoadingStrategy] = useState<SocialStrategy | null>(null);

  const handleSocialAuth = async (strategy: SocialStrategy) => {{
    if (loadingStrategy) {{
      return;
    }}
    setLoadingStrategy(strategy);
    const provider = PROVIDER_LABELS[strategy];
    try {{
      const {{ error }} = await supabase.auth.signInWithOAuth({{
        provider: SUPABASE_PROVIDERS[strategy],
      }});
      if (error) {{
        throw error;
      }}
    }}
    catch (error) {{
      console.error('Error in Supabase OAuth:', error);
      Alert.alert('Error', `Failed to sign in with ${{provider}}. Please try again.`);
    }}
    finally {{
      setLoadingStrategy(null);
    }}
  }};

  return {{ handleSocialAuth, loadingStrategy }};
}}

export default useSocialAuth;
"""

    return f"""import {{ useState }} from 'react';
import {{ Alert }} from 'react-native';

export type SocialStrategy = {union_type};

const PROVIDER_LABELS: Record<SocialStrategy, string> = {{
{label_cases}
}};

/**
 * OAuth hook (managed by setup.py).
 * Wire your backend / SDK redirect URL here for {', '.join(o.title() for o in oauth_providers)}.
 */
export function useSocialAuth() {{
  const [loadingStrategy, setLoadingStrategy] = useState<SocialStrategy | null>(null);

  const handleSocialAuth = async (strategy: SocialStrategy) => {{
    if (loadingStrategy) {{
      return;
    }}
    setLoadingStrategy(strategy);
    const provider = PROVIDER_LABELS[strategy];
    try {{
      Alert.alert(
        `${{provider}} Sign-In`,
        `Connect ${{provider}} OAuth for {provider} auth inside src/lib/auth/use-social-auth.ts.`,
      );
    }}
    finally {{
      setLoadingStrategy(null);
    }}
  }};

  return {{ handleSocialAuth, loadingStrategy }};
}}

export default useSocialAuth;
"""


def render_login_screen(provider: str, oauth_providers: list[str]) -> str:
    icon_svgs = {
        "google": """<Svg width={20} height={20} viewBox="0 0 24 24">
                          <Path fill="#4285F4" d="M23.49 12.27c0-.8-.07-1.58-.2-2.32H12v4.39h6.45c-.28 1.5-1.12 2.77-2.39 3.62v3h3.87c2.26-2.08 3.56-5.15 3.56-8.69z" />
                          <Path fill="#34A853" d="M12 24c3.24 0 5.95-1.07 7.93-2.9l-3.87-3c-1.07.72-2.44 1.15-4.06 1.15-3.12 0-5.77-2.11-6.71-4.95H1.3v3.1C3.27 21.31 7.31 24 12 24z" />
                          <Path fill="#FBBC05" d="M5.29 14.3A7.2 7.2 0 0 1 4.91 12c0-.8.14-1.58.38-2.3V6.6H1.3A11.98 11.98 0 0 0 0 12c0 1.94.46 3.77 1.3 5.4l3.99-3.1z" />
                          <Path fill="#EA4335" d="M12 4.75c1.76 0 3.34.61 4.58 1.8l3.44-3.44C17.95 1.18 15.24 0 12 0 7.31 0 3.27 2.69 1.3 6.6l3.99 3.1c.94-2.84 3.59-4.95 6.71-4.95z" />
                        </Svg>""",
        "microsoft": """<Svg width={18} height={18} viewBox="0 0 21 21">
                          <Path fill="#F25022" d="M0 0h10v10H0z" />
                          <Path fill="#7FBA00" d="M11 0h10v10H11z" />
                          <Path fill="#00A4EF" d="M0 11h10v10H0z" />
                          <Path fill="#FFB900" d="M11 11h10v10H11z" />
                        </Svg>""",
        "apple": """<Svg width={20} height={20} viewBox="0 0 24 24">
                          <Path fill="#FFFFFF" d="M16.36 12.76c-.03-2.55 2.08-3.78 2.17-3.84-1.18-1.73-3.02-1.97-3.68-1.99-1.56-.16-3.05.92-3.84.92-.79 0-2.01-.9-3.31-.88-1.7.03-3.27.99-4.15 2.52-1.77 3.07-.45 7.62 1.27 10.1.84 1.22 1.84 2.58 3.15 2.53 1.26-.05 1.74-.82 3.27-.82 1.53 0 1.96.82 3.29.79 1.36-.03 2.22-1.24 3.05-2.46.96-1.41 1.36-2.77 1.38-2.84-.03-.01-2.57-.99-2.6-3.93zM13.86 5.28c.7-.85 1.17-2.03 1.04-3.21-1.01.04-2.23.67-2.95 1.52-.65.75-1.22 1.95-1.07 3.1 1.13.09 2.28-.57 2.98-1.41z" />
                        </Svg>""",
        "github": """<Svg width={20} height={20} viewBox="0 0 24 24">
                          <Path fill="#FFFFFF" d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.57.1.78-.25.78-.55v-1.94c-3.2.7-3.87-1.54-3.87-1.54-.52-1.33-1.28-1.68-1.28-1.68-1.04-.71.08-.7.08-.7 1.15.08 1.76 1.18 1.76 1.18 1.02 1.75 2.68 1.24 3.34.95.1-.74.4-1.24.73-1.53-2.55-.29-5.24-1.28-5.24-5.68 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.62 1.58.23 2.75.11 3.04.73.8 1.18 1.83 1.18 3.08 0 4.41-2.69 5.39-5.25 5.67.41.35.78 1.05.78 2.12v3.14c0 .31.21.66.79.55A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5z" />
                        </Svg>""",
    }

    has_oauth = bool(oauth_providers)
    social_buttons_jsx = ""
    if has_oauth:
        btn_items = []
        for o in oauth_providers:
            strat = OAUTH_OPTIONS[o]["clerk_strategy"]
            lbl = OAUTH_OPTIONS[o]["label"]
            svg = icon_svgs[o]
            btn_items.append(
                f"""              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Continue with {lbl}"
                disabled={{isBusy}}
                onPress={{() => !isBusy && handleSocialAuth('{strat}')}}
                className="flex-1 flex-row items-center justify-center gap-2 rounded-2xl border border-neutral-200 bg-neutral-100 py-3.5 active:opacity-80 dark:border-neutral-700 dark:bg-charcoal-800"
              >
                {{loadingStrategy === '{strat}'
                  ? <ActivityIndicator size="small" color="#22D3EE" />
                  : (
                      <>
                        {svg}
                        <Text className="text-sm font-semibold text-neutral-900 dark:text-white">{lbl}</Text>
                      </>
                    )}}
              </Pressable>"""
            )
        social_buttons_jsx = f"""
            <View className="my-5 flex-row items-center gap-3">
              <View className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
              <Text className="text-xs font-medium tracking-widest text-neutral-500 uppercase dark:text-neutral-400">
                Or continue with
              </Text>
              <View className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
            </View>

            <View className="flex-row flex-wrap gap-3">
{chr(10).join(btn_items)}
            </View>"""

    svg_import = "import Svg, { Path } from 'react-native-svg';\n" if has_oauth else ""
    social_import = "import useSocialAuth from '@/lib/auth/use-social-auth';\n" if has_oauth else ""
    social_hook = "  const { handleSocialAuth, loadingStrategy } = useSocialAuth();\n" if has_oauth else "  const loadingStrategy = null;\n"

    if provider == "clerk":
        clerk_first_import = "import { useSignIn, useSignUp } from '@clerk/expo';\n"
        submit_imports = ""
        submit_hooks = """  const { signIn, fetchStatus: signInStatus } = useSignIn();
  const { signUp, fetchStatus: signUpStatus } = useSignUp();"""
        is_busy_expr = """  const isBusy
    = submitting
      || loadingStrategy !== null
      || signInStatus === 'fetching'
      || signUpStatus === 'fetching';"""
        submit_body = """      if (mode === 'signIn') {
        const { error: signInError } = await signIn.create({
          identifier: email.trim(),
          password,
        });
        if (signInError) {
          setError(signInError.message ?? 'Sign-in failed. Please try again.');
          return;
        }
        if (signIn.status === 'complete') {
          await signIn.finalize();
          router.replace('/');
        }
        else {
          setError('Sign-in incomplete. Please check your verification step.');
        }
      }
      else {
        const { error: signUpError } = await signUp.create({
          emailAddress: email.trim(),
          password,
        });
        if (signUpError) {
          setError(signUpError.message ?? 'Sign-up failed. Please try again.');
          return;
        }
        if (signUp.status === 'complete') {
          await signUp.finalize();
          router.replace('/');
        }
        else {
          setError('Account created — verify your email to finish signing in.');
        }
      }"""
    else:
        clerk_first_import = ""
        submit_imports = f"import {{ authProvider }} from '@/lib/auth/provider';\n{social_import}import {{ useAuthStore }} from './use-auth-store';\n"
        submit_hooks = "  const storeSignIn = useAuthStore.use.signIn();"
        is_busy_expr = "{is_busy_expr}"
        submit_body = """      if (mode === 'signIn') {
        const session = await authProvider.signIn({ email: email.trim(), password });
        storeSignIn({ access: session.accessToken, refresh: session.refreshToken ?? '' });
        router.replace('/');
      }
      else {
        const session = await authProvider.signUp({ email: email.trim(), password });
        if (session) {
          storeSignIn({ access: session.accessToken, refresh: session.refreshToken ?? '' });
          router.replace('/');
        }
        else {
          setMode('signIn');
          setError('Account created! Please sign in with your credentials.');
        }
      }"""

    tail_imports = submit_imports if provider != "clerk" else social_import

    return f"""/* eslint-disable max-lines-per-function */
{clerk_first_import}import {{ useRouter }} from 'expo-router';
import * as React from 'react';
import {{
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  TextInput,
}} from 'react-native';
import {{ SafeAreaView }} from 'react-native-safe-area-context';
{svg_import}import {{ FocusAwareStatusBar, Text, View }} from '@/components/ui';
{tail_imports}
type AuthMode = 'signIn' | 'signUp';

export function LoginScreen() {{
  const router = useRouter();
  const [mode, setMode] = React.useState<AuthMode>('signIn');
  const [email, setEmail] = React.useState('');
  const [password, setPassword] = React.useState('');
  const [confirmPassword, setConfirmPassword] = React.useState('');
  const [error, setError] = React.useState<string | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

{social_hook}{submit_hooks}

  const isBusy = submitting || loadingStrategy !== null;

  async function handleSubmit() {{
    setError(null);
    if (!email.trim() || !password) {{
      setError('Please enter your email and password.');
      return;
    }}
    if (mode === 'signUp' && password !== confirmPassword) {{
      setError('Passwords do not match.');
      return;
    }}
    setSubmitting(true);
    try {{
{submit_body}
    }}
    catch (err) {{
      const message = err instanceof Error ? err.message : 'Authentication failed. Please try again.';
      setError(message);
    }}
    finally {{
      setSubmitting(false);
    }}
  }}

  return (
    <>
      <FocusAwareStatusBar />
      <SafeAreaView
        style={{{{ flex: 1 }}}}
        className="bg-white dark:bg-charcoal-950"
      >
        <KeyboardAvoidingView
          style={{{{ flex: 1 }}}}
          behavior={{Platform.OS === 'ios' ? 'padding' : undefined}}
        >
          <ScrollView
            style={{{{ flex: 1 }}}}
            contentContainerStyle={{{{
              flexGrow: 1,
              justifyContent: 'center',
              paddingHorizontal: 24,
              paddingVertical: 40,
            }}}}
            keyboardShouldPersistTaps="handled"
          >
            <View className="mb-8 items-center">
              <Text className="text-3xl font-extrabold tracking-tight text-neutral-900 dark:text-white">
                {{mode === 'signIn' ? 'Welcome back' : 'Create account'}}
              </Text>
              <Text className="mt-2 text-center text-sm text-neutral-500 dark:text-neutral-400">
                {{mode === 'signIn'
                  ? 'Sign in to continue to your account'
                  : 'Sign up with your email to get started'}}
              </Text>
            </View>

            <View className="mb-6 flex-row rounded-2xl bg-neutral-100 p-1 dark:bg-charcoal-900">
              {{(['signIn', 'signUp'] as const).map(tab => (
                <Pressable
                  key={{tab}}
                  onPress={{() => {{
                    setMode(tab);
                    setError(null);
                  }}}}
                  className={{`flex-1 rounded-xl py-2.5 ${{
                    mode === tab ? 'bg-white dark:bg-charcoal-700' : ''
                  }}`}}
                >
                  <Text
                    className={{`text-center text-sm font-semibold ${{
                      mode === tab
                        ? 'text-neutral-900 dark:text-white'
                        : 'text-neutral-500 dark:text-neutral-400'
                    }}`}}
                  >
                    {{tab === 'signIn' ? 'Sign In' : 'Sign Up'}}
                  </Text>
                </Pressable>
              ))}}
            </View>

            <View className="gap-4">
              <View>
                <Text className="mb-1.5 text-xs font-medium text-neutral-600 dark:text-neutral-300">
                  Email
                </Text>
                <TextInput
                  value={{email}}
                  onChangeText={{setEmail}}
                  placeholder="you@example.com"
                  placeholderTextColor="#9CA3AF"
                  keyboardType="email-address"
                  autoCapitalize="none"
                  autoComplete="email"
                  className="rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-3 text-base text-neutral-900 dark:border-neutral-700 dark:bg-charcoal-900 dark:text-white"
                />
              </View>

              <View>
                <Text className="mb-1.5 text-xs font-medium text-neutral-600 dark:text-neutral-300">
                  Password
                </Text>
                <TextInput
                  value={{password}}
                  onChangeText={{setPassword}}
                  placeholder="••••••••"
                  placeholderTextColor="#9CA3AF"
                  secureTextEntry
                  autoCapitalize="none"
                  className="rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-3 text-base text-neutral-900 dark:border-neutral-700 dark:bg-charcoal-900 dark:text-white"
                />
              </View>

              {{mode === 'signUp' && (
                <View>
                  <Text className="mb-1.5 text-xs font-medium text-neutral-600 dark:text-neutral-300">
                    Confirm Password
                  </Text>
                  <TextInput
                    value={{confirmPassword}}
                    onChangeText={{setConfirmPassword}}
                    placeholder="••••••••"
                    placeholderTextColor="#9CA3AF"
                    secureTextEntry
                    autoCapitalize="none"
                    className="rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-3 text-base text-neutral-900 dark:border-neutral-700 dark:bg-charcoal-900 dark:text-white"
                  />
                </View>
              )}}

              {{error && (
                <Text className="text-center text-sm text-red-500">
                  {{error}}
                </Text>
              )}}

              <Pressable
                accessibilityRole="button"
                disabled={{isBusy}}
                onPress={{handleSubmit}}
                className="mt-2 items-center justify-center rounded-2xl bg-cyan-500 py-3.5 active:opacity-85"
              >
                {{submitting
                  ? <ActivityIndicator size="small" color="#FFFFFF" />
                  : (
                      <Text className="text-base font-bold text-white">
                        {{mode === 'signIn' ? 'Sign In' : 'Create Account'}}
                      </Text>
                    )}}
              </Pressable>
            </View>{social_buttons_jsx}
          </ScrollView>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </>
  );
}}

export default LoginScreen;
"""


def _sync_root_layout_auth(provider: str, dry_run: bool) -> bool:
    rl_path = ui.ROOT / "src" / "app" / "_layout.tsx"
    if not rl_path.exists():
        return False

    def _transform(src: str) -> str:
        if provider == "clerk":
            imp = "import { ClerkProvider } from '@clerk/expo';\nimport { CLERK_PUBLISHABLE_KEY, clerkTokenCache } from '@/lib/auth/provider';"
            hyd = "// Clerk manages session hydration automatically via <ClerkProvider>."
            open_tag = "<ClerkProvider publishableKey={CLERK_PUBLISHABLE_KEY} tokenCache={clerkTokenCache}>"
            close_tag = "</ClerkProvider>"
        else:
            imp = "import { hydrateAuth } from '@/features/auth/use-auth-store';"
            hyd = "hydrateAuth();"
            open_tag = ""
            close_tag = ""

        out = re.sub(
            r"// BEGIN rn-template:auth-import.*?// END rn-template:auth-import",
            f"// BEGIN rn-template:auth-import\n{imp}\n// END rn-template:auth-import",
            src,
            flags=re.S,
        )
        out = re.sub(
            r"// BEGIN rn-template:auth-hydrate.*?// END rn-template:auth-hydrate",
            f"// BEGIN rn-template:auth-hydrate\n{hyd}\n// END rn-template:auth-hydrate",
            out,
            flags=re.S,
        )
        out = re.sub(
            r"\{\/\* BEGIN rn-template:auth-provider-open \*\/\}.*?\{\/\* END rn-template:auth-provider-open \*\/\}",
            "{/* BEGIN rn-template:auth-provider-open */}"
            + (f"\n          {open_tag}\n          " if open_tag else "\n          ")
            + "{/* END rn-template:auth-provider-open */}",
            out,
            flags=re.S,
        )
        out = re.sub(
            r"\{\/\* BEGIN rn-template:auth-provider-close \*\/\}.*?\{\/\* END rn-template:auth-provider-close \*\/\}",
            "{/* BEGIN rn-template:auth-provider-close */}"
            + (f"\n          {close_tag}\n          " if close_tag else "\n          ")
            + "{/* END rn-template:auth-provider-close */}",
            out,
            flags=re.S,
        )
        return out

    return update_file(rl_path, _transform, dry_run)


def _sync_tab_layout_auth(provider: str, dry_run: bool) -> bool:
    tl_path = ui.ROOT / "src" / "app" / "(app)" / "_layout.tsx"
    if not tl_path.exists():
        return False

    def _transform(src: str) -> str:
        if provider == "clerk":
            imp = "import { useAuth } from '@clerk/expo';"
            guard = """  const { isLoaded, isSignedIn } = useAuth();

  const isAuthPending = !isFirstTime && !isLoaded;
  const redirectTo = isFirstTime
    ? '/onboarding'
    : !isLoaded
      ? null
      : !isSignedIn
        ? '/login'
        : null;"""
        else:
            imp = "import { useAuthStore as useAuth } from '@/features/auth/use-auth-store';"
            guard = """  const status = useAuth.use.status();

  const isAuthPending = false;
  const redirectTo = isFirstTime
    ? '/onboarding'
    : status === 'signOut'
      ? '/login'
      : null;"""

        out = re.sub(
            r"// BEGIN rn-template:tab-auth-import.*?// END rn-template:tab-auth-import",
            f"// BEGIN rn-template:tab-auth-import\n{imp}\n// END rn-template:tab-auth-import",
            src,
            flags=re.S,
        )
        out = re.sub(
            r"  // BEGIN rn-template:tab-auth-guard.*?  // END rn-template:tab-auth-guard",
            f"  // BEGIN rn-template:tab-auth-guard\n{guard}\n  // END rn-template:tab-auth-guard",
            out,
            flags=re.S,
        )
        return out

    return update_file(tl_path, _transform, dry_run)


def detect_current_auth_provider() -> str:
    state = load_state()
    if state and state.get("auth_provider") in AUTH_PROVIDERS:
        return str(state["auth_provider"])
    provider_file = ui.ROOT / "src" / "lib" / "auth" / "provider.ts"
    if provider_file.exists():
        content = provider_file.read_text(encoding="utf-8")
        for key in ("supabase", "firebase", "clerk", "custom"):
            if f"provider: '{key}'" in content:
                return key
    return "custom"


def _upsert_env_vars(env_path: Path, vars_to_add: dict[str, str], comment: str, dry_run: bool) -> bool:
    existing = env_path.read_text(encoding="utf-8") if env_path.exists() else ""
    existing_keys = set(re.findall(r"^([A-Z0-9_]+)=", existing, flags=re.M))
    missing = {k: v for k, v in vars_to_add.items() if k not in existing_keys}
    if not missing:
        return False
    block = f"\n# {comment}\n" + "\n".join(f"{k}={v}" for k, v in missing.items()) + "\n"
    if not dry_run:
        env_path.write_text(existing.rstrip() + "\n" + block, encoding="utf-8")
    return True


def apply_auth_provider(
    provider: str,
    dry_run: bool,
    oauth_providers: Optional[list[str]] = None,
) -> list[str]:
    """Write auth provider boilerplate, useSocialAuth hook, unified LoginScreen, layouts, and .env."""
    if provider not in AUTH_PROVIDERS:
        return []
    if oauth_providers is None:
        state = load_state() or {}
        saved = state.get("oauth_providers")
        oauth_providers = [o for o in saved if o in OAUTH_OPTIONS] if isinstance(saved, list) else ["google", "microsoft"]

    info = AUTH_PROVIDERS[provider]
    changed: list[str] = []
    provider_file = ui.ROOT / "src" / "lib" / "auth" / "provider.ts"
    if not dry_run:
        provider_file.parent.mkdir(parents=True, exist_ok=True)
    current = provider_file.read_text(encoding="utf-8") if provider_file.exists() else ""
    template = str(info["template"])
    if current != template:
        if not dry_run:
            provider_file.write_text(template, encoding="utf-8")
        changed.append(f"src/lib/auth/provider.ts ({info['label']})")

    social_file = ui.ROOT / "src" / "lib" / "auth" / "use-social-auth.ts"
    social_code = render_use_social_auth(provider, oauth_providers)
    if (social_file.read_text(encoding="utf-8") if social_file.exists() else "") != social_code:
        if not dry_run:
            social_file.parent.mkdir(parents=True, exist_ok=True)
            social_file.write_text(social_code, encoding="utf-8")
        oauth_desc = ", ".join(oauth_providers) if oauth_providers else "none"
        changed.append(f"src/lib/auth/use-social-auth.ts ({provider}; oauth: {oauth_desc})")

    login_file = ui.ROOT / "src" / "features" / "auth" / "login-screen.tsx"
    login_code = render_login_screen(provider, oauth_providers)
    if (login_file.read_text(encoding="utf-8") if login_file.exists() else "") != login_code:
        if not dry_run:
            login_file.parent.mkdir(parents=True, exist_ok=True)
            login_file.write_text(login_code, encoding="utf-8")
        changed.append(f"src/features/auth/login-screen.tsx (unified Sign In / Sign Up)")

    if _sync_root_layout_auth(provider, dry_run):
        changed.append(f"src/app/_layout.tsx (synced auth wrapper for {provider})")
    if _sync_tab_layout_auth(provider, dry_run):
        changed.append(f"src/app/(app)/_layout.tsx (synced auth guard for {provider})")

    env_vars = info["env"]
    assert isinstance(env_vars, dict)
    if _upsert_env_vars(ui.ROOT / ".env", env_vars, f"Auth provider: {provider}", dry_run):
        changed.append(f".env (added {provider} EXPO_PUBLIC_* placeholders)")
    return changed


def sync_auth_dependencies(
    provider: str,
    pm: str,
    dry_run: bool,
    install_sdk: bool = True,
    remove_inactive: bool = False,
) -> dict[str, object]:
    """Install/remove auth provider SDKs with the picked package manager."""
    resolved_pm = pm if pm in PM_CONFIG else detect_current_pm()
    if resolved_pm not in PM_CONFIG:
        resolved_pm = "pnpm"
    pm_info = PM_CONFIG[resolved_pm]
    add_pkgs = list(AUTH_PROVIDERS[provider]["packages"]) if install_sdk else []
    all_auth_pkgs = [
        pkg for pid, pdata in AUTH_PROVIDERS.items() if pid != provider for pkg in pdata["packages"]
    ]
    rem_pkgs = _installed_in_project(all_auth_pkgs) if remove_inactive else []
    rem_cmd = [*pm_info["remove_cmd"].split(), *rem_pkgs] if rem_pkgs else []
    add_cmd = [*pm_info["add_cmd"].split(), *add_pkgs] if add_pkgs else []
    rem_str = " ".join(rem_cmd)
    add_str = " ".join(add_cmd)
    combined = " && ".join(s for s in (rem_str, add_str) if s) or "(no SDK changes needed)"

    if dry_run or (not rem_cmd and not add_cmd):
        return {
            "step": "auth_sync",
            "command": combined,
            "remove_command": rem_str,
            "add_command": add_str,
            "ok": True,
            "dry_run": dry_run,
        }

    warnings: list[str] = []
    if rem_cmd:
        rem_res = run_step(rem_cmd, "auth_remove")
        if not rem_res["ok"]:
            if rem_res.get("returncode") == 127:
                rem_res["command"] = combined
                return rem_res
            warnings.append(f"`{rem_str}` exited with {rem_res.get('returncode')}")
    add_res: dict[str, object] = {"ok": True, "returncode": 0, "stderr_tail": ""}
    if add_cmd:
        add_res = run_step(add_cmd, "auth_add")
    res: dict[str, object] = {
        "step": "auth_sync",
        "command": combined,
        "remove_command": rem_str,
        "add_command": add_str,
        "ok": bool(add_res["ok"]),
        "returncode": add_res.get("returncode", 0),
        "stderr_tail": add_res.get("stderr_tail", ""),
    }
    if warnings:
        res["warning"] = " | ".join(warnings)
    return res


