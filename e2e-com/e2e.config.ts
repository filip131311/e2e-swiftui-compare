import type { E2EConfig } from 'e2e';
import { mobile } from '@e2e-dev/mobile';

// Deterministic run: locators and assertions only, so no model and no API key.
export default {
  targets: [
    {
      name: 'ios',
      engine: mobile({ platform: 'ios', device: process.env.UDID ?? '1E273101-2926-4A76-88D0-544C7EA5C2FD' }),
      app: { bundleId: 'com.example.IceCubesApp' },
    },
  ],
  workers: 1,
} satisfies E2EConfig;
