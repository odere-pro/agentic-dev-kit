import { expect } from 'storybook/test';
import Button from './Button.astro';

export default {
  title: 'Components/Button',
  component: Button,
  args: { label: 'Save' },
};

export const Default = {
  play: async ({ canvas, canvasElement }) => {
    await expect(canvas.getByRole('button', { name: 'Save' })).toBeVisible();
    await expect(canvasElement).toMatchScreenshot('button');
  },
};

export const Disabled = { args: { disabled: true } };
