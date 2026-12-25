/* eslint-disable max-lines-per-function */
import { useRouter } from 'expo-router';
import * as React from 'react';
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  TextInput,
} from 'react-native';
import Svg, { Path } from 'react-native-svg';
import { FocusAwareStatusBar, SafeAreaView, Text, View } from '@/components/ui';
import { authProvider } from '@/lib/auth/provider';
import { useAuthStore } from './use-auth-store';
import useSocialAuth from '@/lib/auth/use-social-auth';

type AuthMode = 'signIn' | 'signUp';

export function LoginScreen() {
  const router = useRouter();
  const [mode, setMode] = React.useState<AuthMode>('signIn');
  const [email, setEmail] = React.useState('');
  const [password, setPassword] = React.useState('');
  const [confirmPassword, setConfirmPassword] = React.useState('');
  const [error, setError] = React.useState<string | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  const { handleSocialAuth, loadingStrategy } = useSocialAuth();
  const storeSignIn = useAuthStore.use.signIn();

  const isBusy = submitting || loadingStrategy !== null;

  async function handleSubmit() {
    setError(null);
    if (!email.trim() || !password) {
      setError('Please enter your email and password.');
      return;
    }
    if (mode === 'signUp' && password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    setSubmitting(true);
    try {
      if (mode === 'signIn') {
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
      }
    }
    catch (err) {
      const message = err instanceof Error ? err.message : 'Authentication failed. Please try again.';
      setError(message);
    }
    finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <FocusAwareStatusBar />
      <SafeAreaView className="flex-1 bg-white dark:bg-charcoal-950">
        <KeyboardAvoidingView
          className="flex-1"
          behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        >
          <ScrollView
            contentContainerClassName="flex-grow justify-center px-6 py-10"
            keyboardShouldPersistTaps="handled"
          >
            <View className="mb-8 items-center">
              <Text className="text-3xl font-extrabold tracking-tight text-neutral-900 dark:text-white">
                {mode === 'signIn' ? 'Welcome back' : 'Create account'}
              </Text>
              <Text className="mt-2 text-center text-sm text-neutral-500 dark:text-neutral-400">
                {mode === 'signIn'
                  ? 'Sign in to continue to your account'
                  : 'Sign up with your email to get started'}
              </Text>
            </View>

            <View className="mb-6 flex-row rounded-2xl bg-neutral-100 p-1 dark:bg-charcoal-900">
              {(['signIn', 'signUp'] as const).map(tab => (
                <Pressable
                  key={tab}
                  onPress={() => {
                    setMode(tab);
                    setError(null);
                  }}
                  className={`flex-1 rounded-xl py-2.5 ${
                    mode === tab ? 'bg-white dark:bg-charcoal-700' : ''
                  }`}
                >
                  <Text
                    className={`text-center text-sm font-semibold ${
                      mode === tab
                        ? 'text-neutral-900 dark:text-white'
                        : 'text-neutral-500 dark:text-neutral-400'
                    }`}
                  >
                    {tab === 'signIn' ? 'Sign In' : 'Sign Up'}
                  </Text>
                </Pressable>
              ))}
            </View>

            <View className="gap-4">
              <View>
                <Text className="mb-1.5 text-xs font-medium text-neutral-600 dark:text-neutral-300">
                  Email
                </Text>
                <TextInput
                  value={email}
                  onChangeText={setEmail}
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
                  value={password}
                  onChangeText={setPassword}
                  placeholder="••••••••"
                  placeholderTextColor="#9CA3AF"
                  secureTextEntry
                  autoCapitalize="none"
                  className="rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-3 text-base text-neutral-900 dark:border-neutral-700 dark:bg-charcoal-900 dark:text-white"
                />
              </View>

              {mode === 'signUp' && (
                <View>
                  <Text className="mb-1.5 text-xs font-medium text-neutral-600 dark:text-neutral-300">
                    Confirm Password
                  </Text>
                  <TextInput
                    value={confirmPassword}
                    onChangeText={setConfirmPassword}
                    placeholder="••••••••"
                    placeholderTextColor="#9CA3AF"
                    secureTextEntry
                    autoCapitalize="none"
                    className="rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-3 text-base text-neutral-900 dark:border-neutral-700 dark:bg-charcoal-900 dark:text-white"
                  />
                </View>
              )}

              {error && (
                <Text className="text-center text-sm text-red-500">
                  {error}
                </Text>
              )}

              <Pressable
                accessibilityRole="button"
                disabled={isBusy}
                onPress={handleSubmit}
                className="mt-2 items-center justify-center rounded-2xl bg-cyan-500 py-3.5 active:opacity-85"
              >
                {submitting
                  ? <ActivityIndicator size="small" color="#FFFFFF" />
                  : (
                      <Text className="text-base font-bold text-white">
                        {mode === 'signIn' ? 'Sign In' : 'Create Account'}
                      </Text>
                    )}
              </Pressable>
            </View>
            <View className="my-5 flex-row items-center gap-3">
              <View className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
              <Text className="text-xs font-medium tracking-widest text-neutral-500 uppercase dark:text-neutral-400">
                Or continue with
              </Text>
              <View className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
            </View>

            <View className="flex-row flex-wrap gap-3">
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Continue with Google"
                disabled={isBusy}
                onPress={() => !isBusy && handleSocialAuth('oauth_google')}
                className="flex-1 flex-row items-center justify-center gap-2 rounded-2xl border border-neutral-200 bg-neutral-100 py-3.5 active:opacity-80 dark:border-neutral-700 dark:bg-charcoal-800"
              >
                {loadingStrategy === 'oauth_google'
                  ? <ActivityIndicator size="small" color="#22D3EE" />
                  : (
                      <>
                        <Svg width={20} height={20} viewBox="0 0 24 24">
                          <Path fill="#4285F4" d="M23.49 12.27c0-.8-.07-1.58-.2-2.32H12v4.39h6.45c-.28 1.5-1.12 2.77-2.39 3.62v3h3.87c2.26-2.08 3.56-5.15 3.56-8.69z" />
                          <Path fill="#34A853" d="M12 24c3.24 0 5.95-1.07 7.93-2.9l-3.87-3c-1.07.72-2.44 1.15-4.06 1.15-3.12 0-5.77-2.11-6.71-4.95H1.3v3.1C3.27 21.31 7.31 24 12 24z" />
                          <Path fill="#FBBC05" d="M5.29 14.3A7.2 7.2 0 0 1 4.91 12c0-.8.14-1.58.38-2.3V6.6H1.3A11.98 11.98 0 0 0 0 12c0 1.94.46 3.77 1.3 5.4l3.99-3.1z" />
                          <Path fill="#EA4335" d="M12 4.75c1.76 0 3.34.61 4.58 1.8l3.44-3.44C17.95 1.18 15.24 0 12 0 7.31 0 3.27 2.69 1.3 6.6l3.99 3.1c.94-2.84 3.59-4.95 6.71-4.95z" />
                        </Svg>
                        <Text className="text-sm font-semibold text-neutral-900 dark:text-white">Google</Text>
                      </>
                    )}
              </Pressable>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Continue with Microsoft"
                disabled={isBusy}
                onPress={() => !isBusy && handleSocialAuth('oauth_microsoft')}
                className="flex-1 flex-row items-center justify-center gap-2 rounded-2xl border border-neutral-200 bg-neutral-100 py-3.5 active:opacity-80 dark:border-neutral-700 dark:bg-charcoal-800"
              >
                {loadingStrategy === 'oauth_microsoft'
                  ? <ActivityIndicator size="small" color="#22D3EE" />
                  : (
                      <>
                        <Svg width={18} height={18} viewBox="0 0 21 21">
                          <Path fill="#F25022" d="M0 0h10v10H0z" />
                          <Path fill="#7FBA00" d="M11 0h10v10H11z" />
                          <Path fill="#00A4EF" d="M0 11h10v10H0z" />
                          <Path fill="#FFB900" d="M11 11h10v10H11z" />
                        </Svg>
                        <Text className="text-sm font-semibold text-neutral-900 dark:text-white">Microsoft</Text>
                      </>
                    )}
              </Pressable>
            </View>
          </ScrollView>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </>
  );
}

export default LoginScreen;
