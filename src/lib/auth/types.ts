export type AuthProviderId = 'custom' | 'supabase' | 'firebase' | 'clerk';

export type AuthUser = {
  id: string;
  email: string | null;
  displayName?: string | null;
};

export type AuthSession = {
  accessToken: string;
  refreshToken?: string | null;
  user: AuthUser;
};

export type AuthCredentials = {
  email: string;
  password: string;
};

export type AuthAdapter = {
  provider: AuthProviderId;
  signIn: (credentials: AuthCredentials) => Promise<AuthSession>;
  signUp: (credentials: AuthCredentials) => Promise<AuthSession | null>;
  signOut: () => Promise<void>;
  getSession: () => Promise<AuthSession | null>;
};
