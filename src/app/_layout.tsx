import type { ViewProps } from 'react-native';
import { BottomSheetModalProvider } from '@gorhom/bottom-sheet';

import { isRunningInExpoGo } from 'expo';
import { Stack, ThemeProvider } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import * as SystemUI from 'expo-system-ui';
import * as React from 'react';
import { LogBox, Platform, StyleSheet } from 'react-native';
import FlashMessage from 'react-native-flash-message';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { KeyboardProvider } from 'react-native-keyboard-controller';
import { configureReanimatedLogger, ReanimatedLogLevel } from 'react-native-reanimated';
import { useThemeConfig } from '@/components/ui/use-theme-config';
// BEGIN rn-template:auth-import
import { hydrateAuth } from '@/features/auth/use-auth-store';
// END rn-template:auth-import

import { APIProvider } from '@/lib/api';
import { loadSelectedTheme } from '@/lib/hooks/use-selected-theme';
// Import  global CSS file
import '../global.css';

export { ErrorBoundary } from 'expo-router';

// eslint-disable-next-line react-refresh/only-export-components
export const unstable_settings = {
  anchor: '(app)',
};

// Silence upstream third-party Reanimated web-deps warnings on native (both
// Metro console and LogBox) while preserving real Reanimated errors.
configureReanimatedLogger({
  level: ReanimatedLogLevel.error,
  strict: false,
});

// Suppress noisy upstream third-party warnings in Expo Go; app code already
// uses react-native-safe-area-context.
LogBox.ignoreLogs([
  'SafeAreaView has been deprecated',
  '[Reanimated] Dependencies should only be used on the web',
]);

// BEGIN rn-template:auth-hydrate
hydrateAuth();
// END rn-template:auth-hydrate
loadSelectedTheme();
// Prevent the splash screen from auto-hiding before asset loading is complete.
SplashScreen.preventAutoHideAsync().catch(() => {});
// Set the animation options. Matches expo-splash-screen's internal Expo Go guard.
if (!isRunningInExpoGo()) {
  SplashScreen.setOptions({
    duration: 500,
    fade: true,
  });
}

export default function RootLayout() {
  const hasHiddenSplashRef = React.useRef(false);

  const hideSplash = React.useCallback(() => {
    if (hasHiddenSplashRef.current) {
      return;
    }

    hasHiddenSplashRef.current = true;
    SplashScreen.hideAsync().catch(() => {});
  }, []);

  const onLayoutRootView = React.useCallback(() => {
    hideSplash();
  }, [hideSplash]);

  React.useEffect(() => {
    const id = requestAnimationFrame(hideSplash);
    return () => cancelAnimationFrame(id);
  }, [hideSplash]);

  const theme = useThemeConfig();

  React.useEffect(() => {
    if (Platform.OS !== 'web') {
      SystemUI.setBackgroundColorAsync(theme.colors.background).catch(() => {});
    }
  }, [theme.colors.background]);

  return (
    <Providers onLayout={onLayoutRootView} theme={theme}>
      <Stack
        screenOptions={{
          contentStyle: { backgroundColor: theme.colors.background },
        }}
      >
        <Stack.Screen name="(app)" options={{ headerShown: false }} />
        <Stack.Screen name="onboarding" options={{ headerShown: false }} />
        <Stack.Screen name="login" options={{ headerShown: false }} />
      </Stack>
    </Providers>
  );
}

function Providers({
  children,
  onLayout,
  theme,
}: {
  children: React.ReactNode;
  onLayout: ViewProps['onLayout'];
  theme: ReturnType<typeof useThemeConfig>;
}) {
  return (
    <GestureHandlerRootView
      onLayout={onLayout}
      style={[styles.container, { backgroundColor: theme.colors.background }]}
      // eslint-disable-next-line better-tailwindcss/no-unknown-classes
      className={theme.dark ? `dark` : undefined}
    >
      <StatusBar style={theme.dark ? 'light' : 'dark'} />
      <KeyboardProvider>
        <ThemeProvider value={theme}>
          {/* BEGIN rn-template:auth-provider-open */}
          {/* END rn-template:auth-provider-open */}
          <APIProvider>
            <BottomSheetModalProvider>
              {children}
              <FlashMessage position="top" />
            </BottomSheetModalProvider>
          </APIProvider>
          {/* BEGIN rn-template:auth-provider-close */}
          {/* END rn-template:auth-provider-close */}
        </ThemeProvider>
      </KeyboardProvider>
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
});
