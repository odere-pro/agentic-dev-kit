import type { Preview } from '@storybook/react-vite';

const preview: Preview = {
  parameters: {
    a11y: { test: 'error' },
    options: { storySort: { order: ['Forms', 'Data'] } },
    viewport: { defaultViewport: 'mobile1' },
  },
  globalTypes: {
    density: { defaultValue: 'cosy', toolbar: { title: 'Density', items: ['cosy', 'compact'] } },
  },
};

export default preview;
