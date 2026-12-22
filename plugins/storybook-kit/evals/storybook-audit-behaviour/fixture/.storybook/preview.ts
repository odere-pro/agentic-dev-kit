import type { Preview } from '@storybook/react-vite';

const preview: Preview = {
  parameters: { viewport: { defaultViewport: 'mobile1' }, a11y: { test: 'off' } },
};

export default preview;
