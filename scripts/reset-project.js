#!/usr/bin/env node
/**
 * reset-project.js — Minimize the template into a clean 2-tab app:
 *   1. Home     (src/app/(app)/index.tsx — blank themed starter screen)
 *   2. Settings (src/app/(app)/settings.tsx — kept intact)
 *
 * Replaced/removed files are backed up to `.template-backup/reset-project/`.
 * Usage:
 *   node scripts/reset-project.js             # interactive prompt
 *   node scripts/reset-project.js --dry-run   # preview changes only
 *   node scripts/reset-project.js --yes       # skip confirmation prompt
 */

const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');
const YES_RE = /^y(es)?$/i;

const ROOT = path.resolve(__dirname, '..');
const BACKUP_DIR = path.join(ROOT, '.template-backup', 'reset-project');
const args = process.argv.slice(2);
const DRY_RUN = args.includes('--dry-run');
const AUTO_YES = args.includes('--yes') || args.includes('-y');

const MINIMAL_LAYOUT = `import { Redirect, Tabs } from 'expo-router';
import * as React from 'react';

import { Home as HomeIcon, Settings as SettingsIcon } from '@/components/ui/icons';
import { useAuthStore as useAuth } from '@/features/auth/use-auth-store';
import { useIsFirstTime } from '@/lib/hooks/use-is-first-time';

export default function TabLayout() {
  const status = useAuth.use.status();
  const [isFirstTime] = useIsFirstTime();

  if (isFirstTime) {
    return <Redirect href="/onboarding" />;
  }
  if (status === 'signOut') {
    return <Redirect href="/login" />;
  }
  return (
    <Tabs>
      <Tabs.Screen
        name="index"
        options={{
          title: 'Home',
          tabBarIcon: ({ color }) => <HomeIcon color={color} />,
          tabBarButtonTestID: 'home-tab',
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
`;

const MINIMAL_HOME = `import * as React from 'react';

import { SafeAreaView, Text, View } from '@/components/ui';

export default function HomeScreen() {
  return (
    <SafeAreaView className="flex-1 bg-white dark:bg-charcoal-950">
      <View className="flex-1 items-center justify-center px-6">
        <Text className="text-center text-2xl font-bold text-neutral-900 dark:text-white">
          Home
        </Text>
        <Text className="mt-2 text-center text-sm text-neutral-500 dark:text-neutral-400">
          Edit src/app/(app)/index.tsx to start building your app.
        </Text>
      </View>
    </SafeAreaView>
  );
}
`;

const FILES_TO_WRITE = [
  { rel: 'src/app/(app)/_layout.tsx', content: MINIMAL_LAYOUT },
  { rel: 'src/app/(app)/index.tsx', content: MINIMAL_HOME },
];

const PATHS_TO_REMOVE = [
  'src/app/(app)/style.tsx',
  'src/app/feed',
];

function backupPath(rel) {
  const src = path.join(ROOT, rel);
  if (!fs.existsSync(src)) {
    return;
  }
  const dest = path.join(BACKUP_DIR, rel);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.cpSync(src, dest, { recursive: true, force: true });
}

function run() {
  console.log('\nReset project -> 2-tab minimal starter (Home + Settings)');
  console.log('Files to update:');
  for (const item of FILES_TO_WRITE) {
    console.log(`  • ${item.rel}`);
  }
  console.log('Demo routes to remove (backed up first):');
  const existingRemovals = PATHS_TO_REMOVE.filter(rel => fs.existsSync(path.join(ROOT, rel)));
  if (existingRemovals.length === 0) {
    console.log('  • (none found)');
  }
  else {
    for (const rel of existingRemovals) {
      console.log(`  • ${rel}`);
    }
  }

  if (DRY_RUN) {
    console.log('\nDRY RUN — no files were modified.');
    return;
  }

  // Backup and apply
  for (const item of FILES_TO_WRITE) {
    backupPath(item.rel);
    const full = path.join(ROOT, item.rel);
    fs.mkdirSync(path.dirname(full), { recursive: true });
    fs.writeFileSync(full, item.content, 'utf8');
  }
  for (const rel of existingRemovals) {
    backupPath(rel);
    fs.rmSync(path.join(ROOT, rel), { recursive: true, force: true });
  }

  console.log('\n✓ Done! Your app is now minimized to Home + Settings.');
  console.log(`  Backup saved at: ${path.relative(ROOT, BACKUP_DIR)}`);
  console.log('  Next: restart Metro with --clear (e.g. bunx expo start --clear).');
}

if (DRY_RUN || AUTO_YES) {
  run();
}
else {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  rl.question('\nBackup demo files and reset app to Home + Settings? [y/N] ', (answer) => {
    rl.close();
    if (YES_RE.test(answer.trim())) {
      run();
    }
    else {
      console.log('Aborted — no files were modified.');
    }
  });
}
