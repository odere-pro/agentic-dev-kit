import type { ReactNode } from 'react';

export function ThemeFrame({ theme, children }: { theme: string; children: ReactNode }) {
  return <div data-theme={theme}>{children}</div>;
}
