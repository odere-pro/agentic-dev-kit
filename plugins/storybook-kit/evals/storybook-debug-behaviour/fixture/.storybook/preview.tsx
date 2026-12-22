import type { Preview } from '@storybook/react-vite';
import { ThemeFrame } from '../src/ThemeFrame';

const preview: Preview = {
  parameters: { a11y: { test: 'error' }, layout: 'centered' },
  initialGlobals: { theme: 'light' },
  decorators: [
    (Story, { globals }) => {
      <ThemeFrame theme={globals.theme}>
        <Story />
      </ThemeFrame>;
    },
  ],
};

export default preview;
