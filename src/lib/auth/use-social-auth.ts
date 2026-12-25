import { useState } from 'react';
import { Alert } from 'react-native';

export type SocialStrategy = 'oauth_google' | 'oauth_microsoft';

const PROVIDER_LABELS: Record<SocialStrategy, string> = {
  oauth_google: 'Google',
  oauth_microsoft: 'Microsoft',
};

/**
 * OAuth hook (managed by setup.py).
 * Wire your backend / SDK redirect URL here for Google, Microsoft.
 */
export function useSocialAuth() {
  const [loadingStrategy, setLoadingStrategy] = useState<SocialStrategy | null>(null);

  const handleSocialAuth = async (strategy: SocialStrategy) => {
    if (loadingStrategy) {
      return;
    }
    setLoadingStrategy(strategy);
    const provider = PROVIDER_LABELS[strategy];
    try {
      Alert.alert(
        `${provider} Sign-In`,
        `Connect ${provider} OAuth for custom auth inside src/lib/auth/use-social-auth.ts.`,
      );
    }
    finally {
      setLoadingStrategy(null);
    }
  };

  return { handleSocialAuth, loadingStrategy };
}

export default useSocialAuth;
