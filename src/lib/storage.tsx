import Constants, { ExecutionEnvironment } from 'expo-constants';
import * as React from 'react';

type Listener = () => void;

type StorageAdapter = {
  getString: (key: string) => string | undefined;
  getBoolean: (key: string) => boolean | undefined;
  set: (key: string, value: string | boolean | number) => void;
  remove: (key: string) => void;
  delete: (key: string) => void;
};

const isExpoGo = Constants.executionEnvironment === ExecutionEnvironment.StoreClient;

const listeners = new Map<string, Set<Listener>>();

function notify(key: string) {
  listeners.get(key)?.forEach(cb => cb());
}

function subscribe(key: string, listener: Listener) {
  if (!listeners.has(key)) {
    listeners.set(key, new Set());
  }
  listeners.get(key)!.add(listener);
  return () => {
    listeners.get(key)?.delete(listener);
  };
}

function createAsyncStorageAdapter(): StorageAdapter {
  const AsyncStorage = require('@react-native-async-storage/async-storage').default;
  const cache = new Map<string, string>();

  // Hydrate in-memory cache on startup for synchronous reads in Expo Go
  void AsyncStorage.getAllKeys().then(async (keys: string[]) => {
    if (!keys.length) {
      return;
    }
    const entries: [string, string | null][] = await AsyncStorage.multiGet(keys);
    for (const [k, v] of entries) {
      if (v !== null) {
        cache.set(k, v);
        notify(k);
      }
    }
  });

  return {
    getString(key: string) {
      return cache.get(key);
    },
    getBoolean(key: string) {
      const raw = cache.get(key);
      if (raw === undefined) {
        return undefined;
      }
      return raw === 'true';
    },
    set(key: string, value: string | boolean | number) {
      const str = String(value);
      cache.set(key, str);
      notify(key);
      void AsyncStorage.setItem(key, str);
    },
    remove(key: string) {
      cache.delete(key);
      notify(key);
      void AsyncStorage.removeItem(key);
    },
    delete(key: string) {
      this.remove(key);
    },
  };
}

function createMMKVAdapter(): StorageAdapter {
  const { createMMKV } = require('react-native-mmkv');
  const mmkv = createMMKV();

  return {
    getString: (key: string) => mmkv.getString(key),
    getBoolean: (key: string) => mmkv.getBoolean(key),
    set: (key: string, value: string | boolean | number) => {
      mmkv.set(key, value);
      notify(key);
    },
    remove: (key: string) => {
      if (typeof mmkv.remove === 'function') {
        mmkv.remove(key);
      }
      else {
        mmkv.delete(key);
      }
      notify(key);
    },
    delete: (key: string) => {
      if (typeof mmkv.remove === 'function') {
        mmkv.remove(key);
      }
      else {
        mmkv.delete(key);
      }
      notify(key);
    },
  };
}

/** True when using native MMKV (dev builds, preview, and production). */
export const isUsingMMKV = !isExpoGo;

/**
 * Unified storage engine:
 * - Expo Go (development preview): AsyncStorage + in-memory cache
 * - Native / Production builds (EAS / prebuild): native MMKV + Nitro
 */
export const storage: StorageAdapter = isExpoGo
  ? createAsyncStorageAdapter()
  : createMMKVAdapter();

export function useStorageString(key: string, _storage?: StorageAdapter) {
  const value = React.useSyncExternalStore(
    cb => subscribe(key, cb),
    () => storage.getString(key),
    () => undefined,
  );
  const setValue = React.useCallback(
    (next: string | undefined) => {
      if (next === undefined) {
        storage.remove(key);
      }
      else {
        storage.set(key, next);
      }
    },
    [key],
  );
  return [value, setValue] as const;
}

export function useStorageBoolean(key: string, _storage?: StorageAdapter) {
  const value = React.useSyncExternalStore(
    cb => subscribe(key, cb),
    () => storage.getBoolean(key),
    () => undefined,
  );
  const setValue = React.useCallback(
    (next: boolean | undefined) => {
      if (next === undefined) {
        storage.remove(key);
      }
      else {
        storage.set(key, next);
      }
    },
    [key],
  );
  return [value, setValue] as const;
}

export function getItem<T>(key: string): T | null {
  const value = storage.getString(key);
  return value ? JSON.parse(value) || null : null;
}

export async function setItem<T>(key: string, value: T) {
  storage.set(key, JSON.stringify(value));
}

export async function removeItem(key: string) {
  storage.remove(key);
}
