import { Link, Tabs, useRootNavigationState, useRouter } from 'expo-router';
import * as React from 'react';
import { ActivityIndicator, View } from 'react-native';

import { Pressable, Text } from '@/components/ui';
import {
  Feed as FeedIcon,
  Settings as SettingsIcon,
  Style as StyleIcon,
} from '@/components/ui/icons';
// BEGIN rn-template:tab-auth-import
import { useAuthStore as useAuth } from '@/features/auth/use-auth-store';
// END rn-template:tab-auth-import
import { useIsFirstTime } from '@/lib/hooks/use-is-first-time';

export default function TabLayout() {
  const [isFirstTime] = useIsFirstTime();
  const router = useRouter();
  const rootNavigationState = useRootNavigationState();
  const isNavReady = Boolean(rootNavigationState?.key);
  // BEGIN rn-template:tab-auth-guard
  const status = useAuth.use.status();

  const isAuthPending = false;
  const redirectTo = isFirstTime
    ? '/onboarding'
    : status === 'signOut'
      ? '/login'
      : null;
  // END rn-template:tab-auth-guard

  React.useEffect(() => {
    if (!isNavReady || !redirectTo) {
      return;
    }
    router.replace(redirectTo);
  }, [isNavReady, redirectTo, router]);

  if (isAuthPending || redirectTo) {
    return (
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
        <ActivityIndicator size="large" />
      </View>
    );
  }

  return (
    <Tabs>
      <Tabs.Screen
        name="index"
        options={{
          title: 'Feed',
          tabBarIcon: ({ color }) => <FeedIcon color={color} />,
          headerRight: () => <CreateNewPostLink />,
          tabBarButtonTestID: 'feed-tab',
        }}
      />

      <Tabs.Screen
        name="style"
        options={{
          title: 'Style',
          headerShown: false,
          tabBarIcon: ({ color }) => <StyleIcon color={color} />,
          tabBarButtonTestID: 'style-tab',
        }}
      />
      <Tabs.Screen
        name="settings"
        options={{
          title: 'Settings',
          headerShown: false,
          tabBarIcon: ({ color }) => <SettingsIcon color={color} />,
          tabBarButtonTestID: 'settings-tab',
        }}
      />
    </Tabs>
  );
}

function CreateNewPostLink() {
  return (
    <Link href="/feed/add-post" asChild>
      <Pressable>
        <Text className="px-3 text-primary-300">Create</Text>
      </Pressable>
    </Link>
  );
}
