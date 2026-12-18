/** @type {Detox.DetoxConfig} */
module.exports = {
  testRunner: {
    args: { $0: 'jest', config: 'e2e/jest.config.js' },
    jest: { setupTimeout: 120000 },
  },
  apps: {
    icecubes: {
      type: 'ios.app',
      binaryPath: '../build/DerivedData/Build/Products/Debug-iphonesimulator/Ice Cubes.app',
    },
  },
  devices: {
    simulator: {
      type: 'ios.simulator',
      device: { id: process.env.UDID || '1E273101-2926-4A76-88D0-544C7EA5C2FD' },
    },
  },
  configurations: {
    'ios.sim': { device: 'simulator', app: 'icecubes' },
  },
};
