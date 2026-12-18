// Appium (XCUITest driver) + WebdriverIO. Same scenario as the other four tools.
// Run: node icecubes-theme.test.mjs   (Appium server on :4723, app freshly installed)
import assert from 'node:assert/strict';
import { remote } from 'webdriverio';

const UDID = process.env.UDID ?? '1E273101-2926-4A76-88D0-544C7EA5C2FD';
const BUNDLE = process.env.BUNDLE ?? 'com.example.IceCubesApp';

const driver = await remote({
  hostname: '127.0.0.1',
  port: 4723,
  logLevel: 'error',
  capabilities: {
    platformName: 'iOS',
    'appium:automationName': 'XCUITest',
    'appium:udid': UDID,
    'appium:bundleId': BUNDLE,
    'appium:noReset': true, // the harness reinstalls the app before every run
    'appium:newCommandTimeout': 120,
  },
});

const step = (msg) => console.log(`› ${msg}`);
// Titles show up twice (navigation bar + heading), so a label lookup takes the first match.
const byLabel = (label) => driver.$(`~${label}`, { strict: false });
const chain = (c) => driver.$(`-ios class chain:${c}`);
const button = (label) => chain(`**/XCUIElementTypeButton[\`label == "${label}"\`]`);
const visible = (el, timeout = 7500) => el.waitForDisplayed({ timeout });
// A SwiftUI Toggle is a Switch row wrapping the real Switch; only the inner one flips.
const toggleRow = (label) => chain(`**/XCUIElementTypeSwitch[\`label == "${label}"\`]`);
const toggleKnob = (label) => chain(`**/XCUIElementTypeSwitch[\`label == "${label}"\`]/XCUIElementTypeSwitch`);
const waitValue = (el, value) =>
  driver.waitUntil(async () => (await el.getAttribute('value')) === value, {
    timeout: 7500,
    timeoutMsg: `expected switch value ${value}`,
  });

try {
  step('Fresh install of Ice Cubes. Dismiss the iOS notification prompt');
  await driver.waitUntil(async () => (await driver.getAlertText().catch(() => '')).includes('Notifications'), {
    timeout: 15000,
    timeoutMsg: 'notification prompt never appeared',
  });
  await driver.dismissAlert(); // "Don’t Allow"
  await visible(byLabel('Suggestions'));

  step('Add Account sheet: type an instance and wait for the server lookup');
  const field = chain('**/XCUIElementTypeTextField');
  await field.click();
  await field.addValue('mastodon.social');
  await visible(byLabel('Sign in'), 15000);
  await visible(byLabel('Instance info'));

  step('Close the sheet. Expect the Trending timeline');
  await button('Cancel').click();
  await byLabel('Instance info').waitForDisplayed({ reverse: true });
  await visible(byLabel('Trending'));

  step('Open Settings, then Display Settings');
  await button('Settings').click();
  await visible(byLabel('App Version: 2.1.7'));
  await button('Display Settings').click();
  await visible(toggleRow('Match System'));

  step('Turn off Match System, then pick the Ice Cube Neon - Dark theme');
  assert.equal(await toggleRow('Match System').getAttribute('value'), '1');
  await toggleKnob('Match System').click();
  await waitValue(toggleRow('Match System'), '0');
  await button('Theme, Ice Cube - Light').click();
  await visible(byLabel('Theme Selector'));
  await byLabel('Ice Cube Neon - Dark').click();
  await button('Display Settings').click();
  await visible(button('Theme, Ice Cube Neon - Dark'));

  step('Scroll down and turn on Show Pending Button at Bottom');
  const pending = 'Show Pending Button at Bottom';
  const { height } = await driver.getWindowRect();
  // Scroll until the row exists and sits clear of the floating tab bar.
  await driver.waitUntil(
    async () => {
      const row = toggleRow(pending);
      if ((await row.isExisting()) && (await row.isDisplayed())) {
        const { y } = await row.getLocation();
        if (y < height * 0.8) return true;
      }
      await driver.execute('mobile: swipe', { direction: 'up' });
      return false;
    },
    { timeout: 30000, interval: 100, timeoutMsg: `${pending} never scrolled into view` },
  );
  assert.equal(await toggleRow(pending).getAttribute('value'), '0');
  await toggleKnob(pending).click();
  await waitValue(toggleRow(pending), '1');

  step('Back to Settings');
  await byLabel('BackButton').click();
  await visible(byLabel('App Version: 2.1.7'));

  console.log('PASS');
} catch (err) {
  console.error('FAIL', err.message);
  process.exitCode = 1;
} finally {
  await driver.deleteSession();
}
