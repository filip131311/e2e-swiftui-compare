// Detox (grey-box). Same scenario as the other four tools.
// A SwiftUI Toggle row carries the label and value, but only its trailing switch reacts to a tap.
// Coordinate taps need the element to have stopped moving (screen pushes are still animating
// when Detox reports the destination as visible).
const settledFrame = async (el) => {
  let last = '';
  for (let i = 0; i < 30; i++) {
    const { frame } = await el.getAttributes();
    if (JSON.stringify(frame) === last) return frame;
    last = JSON.stringify(frame);
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error('element never settled');
};

const flip = async (row) => {
  const frame = await settledFrame(row);
  await row.tap({ x: frame.width - 45, y: frame.height / 2 });
};

describe('Ice Cubes display settings', () => {
  it('changes the theme from a fresh install', async () => {
    // Detox cannot touch system alerts, so the notification prompt is pre-answered.
    await device.launchApp({ newInstance: true, permissions: { notifications: 'NO' } });
    await waitFor(element(by.label('Suggestions'))).toBeVisible().withTimeout(15000);

    // Add Account sheet: type an instance and wait for the server lookup.
    await element(by.type('UITextField')).typeText('mastodon.social');
    await waitFor(element(by.label('Sign in'))).toBeVisible().withTimeout(15000);
    await expect(element(by.label('Instance info'))).toBeVisible();

    // Close the sheet. Expect the Trending timeline.
    await element(by.label('Cancel')).tap();
    await waitFor(element(by.label('Instance info'))).not.toBeVisible().withTimeout(7500);
    await expect(element(by.label('Trending'))).toBeVisible();

    // Settings -> Display Settings.
    await element(by.label('Settings')).atIndex(0).tap();
    await waitFor(element(by.label('App Version: 2.1.7'))).toBeVisible().withTimeout(7500);
    await element(by.label('Display Settings')).atIndex(0).tap();
    await waitFor(element(by.label('Match System'))).toBeVisible().withTimeout(7500);

    // Turn off Match System, then pick the Ice Cube Neon - Dark theme.
    const matchSystem = element(by.label('Match System'));
    await expect(matchSystem).toHaveValue('1');
    await flip(matchSystem);
    await waitFor(matchSystem).toHaveValue('0').withTimeout(7500);
    await element(by.label('Theme, Ice Cube - Light')).tap();
    await waitFor(element(by.label('Theme Selector')).atIndex(0)).toBeVisible().withTimeout(7500);
    // The theme cards use .onTapGesture, which Detox's in-app element.tap() does not trigger,
    // so tap the card's centre through the XCUITest-backed device.tap().
    const frame = await settledFrame(element(by.label('Ice Cube Neon - Dark')));
    await device.tap({ x: Math.round(frame.x + frame.width / 2), y: Math.round(frame.y + frame.height / 2) });
    await element(by.label('Display Settings')).atIndex(0).tap();
    await waitFor(element(by.label('Theme, Ice Cube Neon - Dark'))).toBeVisible().withTimeout(7500);

    // Scroll down and turn on Show Pending Button at Bottom.
    const pending = element(by.label('Show Pending Button at Bottom'));
    await waitFor(pending).toBeVisible().whileElement(by.type('UICollectionView')).scroll(200, 'down');
    await expect(pending).toHaveValue('0');
    await flip(pending);
    await waitFor(pending).toHaveValue('1').withTimeout(7500);

    // Back to Settings.
    await element(by.id('BackButton')).atIndex(0).tap();
    await waitFor(element(by.label('App Version: 2.1.7'))).toBeVisible().withTimeout(7500);
  });
});
