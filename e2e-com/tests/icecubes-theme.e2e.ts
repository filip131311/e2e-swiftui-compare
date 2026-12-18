// e2e (e2e.com) with the mobile engine. Same scenario as the other four tools.
import { test } from '@e2e-dev/mobile';
import { expect } from 'e2e';

test('changes the theme from a fresh install', async ({ app, device, screen }) => {
  // Fresh install of Ice Cubes. Launch and dismiss the iOS notification prompt.
  await app.open();
  await device.alert('dismiss');
  await expect(screen.getByText('Suggestions')).toBeVisible();

  // Add Account sheet: type an instance and wait for the server lookup.
  await screen.getByRole('textbox').fill('mastodon.social');
  await expect(screen.getByRole('button', 'Sign in')).toBeVisible({ timeout: 15000 });
  await expect(screen.getByText('Instance info')).toBeVisible();

  // Close the sheet. Expect the Trending timeline.
  await screen.getByRole('button', 'Cancel').tap();
  await expect(screen.getByText('Instance info')).not.toBeVisible();
  await expect(screen.getByText('Trending')).toBeVisible();

  // Settings -> Display Settings.
  await screen.getByRole('tab', 'Settings').tap();
  await expect(screen.getByText('App Version: 2.1.7')).toBeVisible();
  await screen.getByRole('button', 'Display Settings').tap();

  // Turn off Match System, then pick the Ice Cube Neon - Dark theme.
  const matchSystem = screen.getByRole('switch', 'Match System');
  await expect(matchSystem).toBeChecked();
  await matchSystem.uncheck();
  await expect(matchSystem).toBeChecked({ checked: false });
  await screen.getByRole('button', 'Theme, Ice Cube - Light').tap();
  await expect(screen.getByText('Theme Selector')).toBeVisible();
  await screen.getByText('Ice Cube Neon - Dark').tap();
  await screen.getByRole('button', 'Display Settings').tap();
  await expect(screen.getByRole('button', 'Theme, Ice Cube Neon - Dark')).toBeVisible();

  // Scroll down and turn on Show Pending Button at Bottom.
  const pending = screen.getByRole('switch', 'Show Pending Button at Bottom');
  await screen.scrollUntilVisible(pending);
  await expect(pending).toBeChecked({ checked: false });
  await pending.check();
  await expect(pending).toBeChecked();

  // Back to Settings.
  await screen.getByTestId('BackButton').tap();
  await expect(screen.getByText('App Version: 2.1.7')).toBeVisible();
});
