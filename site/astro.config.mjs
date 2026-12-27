import { defineConfig } from 'astro/config';
import { base, origin } from './src/site.ts';

export default defineConfig({
  site: origin,
  base,
  trailingSlash: 'always',
  compressHTML: true,
});
