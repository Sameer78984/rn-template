import * as React from 'react';
import { createMMKV } from 'react-native-mmkv';

type Listener = () => void;

export type StorageAdapter = {
  getString: (key: string) => string | undefined;
  getBoolean: (key: string) => boolean | undefined;
  set: (key: string, value: string | boolean | number) => void;
  remove: (key: string) => void;
  delete: (key: string) => void;
};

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

const mmkv = createMMKV();

/** True when using native MMKV (dev builds, preview, and production). */
export const isUsingMMKV = true;

/** Pure native MMKV storage engine (managed by setup.py). */
export const storage: StorageAdapter = {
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
      (mmkv as { delete?: (k: string) => void }).delete?.(key);
    }
    notify(key);
  },
  delete: (key: string) => {
    if (typeof mmkv.remove === 'function') {
      mmkv.remove(key);
    }
    else {
      (mmkv as { delete?: (k: string) => void }).delete?.(key);
    }
    notify(key);
  },
};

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
