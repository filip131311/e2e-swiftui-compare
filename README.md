# One e2e test, five tools, one real SwiftUI app

The same end-to-end test written and run in **Argent e2e**, **e2e (e2e.com)**, **Appium**,
**Maestro** and **Detox**, against [Ice Cubes](https://github.com/Dimillian/IceCubesApp) —
an open-source Mastodon client written in SwiftUI (7.1k GitHub stars, AGPL-3.0).

The app is built from unmodified upstream source (commit `98098b9`, v2.1.7). It ships
**no accessibility identifiers**, so every tool has to find elements by visible text and
accessibility label, the way it would on most real SwiftUI codebases.

## Result

25 timed runs, 5 per tool, each from a fresh install. Raw data: [results/timings.csv](results/timings.csv).

| Tool | Version | Passed | Median | Range | vs Argent |
| --- | --- | --- | --- | --- | --- |
| **Argent e2e** | 0.39.0 | 5/5 | **21.3s** | 21.1 – 21.8s | 1.0x |
| **e2e (e2e.com)** | 0.26.1, `@e2e-dev/mobile` 0.13.1 | 5/5 | **25.5s** | 24.7 – 27.4s | 1.2x |
| **Appium** | 4.1.0, XCUITest driver 13.11.1, WebdriverIO 10.2.0 | 5/5 | **34.4s** | 33.2 – 34.9s | 1.6x |
| **Detox** | 20.51.4, patched | 5/5 | **41.1s** | 40.2 – 42.3s | 1.9x |
| **Maestro** | 2.8.0 | 5/5 | **60.9s** | 60.4 – 66.1s | 2.9x |

Stock Detox 20.51.4 crashes the app on every run (0/5, [results/detox-unpatched.csv](results/detox-unpatched.csv)).
The number above is with a two-line fix to Detox's own sync framework; see the Detox section.

Argent was also the most consistent: 0.7s between its fastest and slowest run, against
2.7s for e2e, 1.7s for Appium, 2.1s for Detox and 5.7s for Maestro.

Machine: Apple M4 Pro, macOS 26.7.3, Xcode 27.3, iPhone 17 simulator on iOS 26.5.

## Recordings

The videos are kept out of the git repository because of their size.
Locally they are in `recordings/`; the scripts that produce them are in the repository:

| File | What |
| --- | --- |
| `comparison.mp4` | 1920x1080 side-by-side of all five, with live timers. 21s: playback starts at 2x and speeds up each time a tool finishes (the speed is shown on screen), and the timers keep showing real seconds. |
| `comparison-social.mp4` | The same video at a smaller file size. |
| `argent.mp4`, `e2e.mp4`, `appium.mp4`, `maestro.mp4`, `detox.mp4` | One full-resolution clip per tool (1206x2622), cut to exactly the tool's timed window. |
| `raw/*.mov` | Untrimmed simulator recordings. |

The recorded runs are separate from the benchmark and a little slower, because the
simulator is also encoding video: Argent 23.4s, e2e 29.0s, Appium 34.7s, Detox 41.3s,
Maestro 62.6s ([results/recorded-runs.csv](results/recorded-runs.csv)). Quote the
table above for numbers and use the video for the picture.

Two things to know before posting:

- **The Trending timeline is blurred.** It is live data from mastodon.social, and on the
  recording day the top posts included profanity and politics. `prepare-clips.py` blurs the
  timeline for the 1–9 seconds it is on screen in each clip (`FEED_ON_SCREEN`); nothing else
  is altered. The untouched recordings are in `recordings/raw/`.
- In the e2e.com clip the last 3 seconds are a held frame. Its test finishes at about 26s;
  the runner then ends its device session, which sends the phone to the home screen, and
  exits at 29.0s. The clip keeps showing the app's last frame for that stretch
  (`HOLD_FROM` in `prepare-clips.py`). The timer is the full command time.

## The test

Identical in intent across all five tools:

1. Launch a freshly installed Ice Cubes and get past the iOS notification prompt.
2. On the Add Account sheet, type `mastodon.social` and wait for **Sign in** to appear
   (a real network round trip to the instance).
3. Cancel the sheet and assert the Trending timeline is showing.
4. Open the Settings tab, assert the app version, open Display Settings.
5. Assert **Match System** is on, turn it off, assert it is off.
6. Open the Theme Selector, pick **Ice Cube Neon - Dark**, go back, assert the row reads
   `Theme, Ice Cube Neon - Dark`.
7. Scroll down to **Show Pending Button at Bottom**, assert it is off, turn it on, assert
   it is on.
8. Go back and assert the Settings screen.

| Tool | Test file | Code lines |
| --- | --- | --- |
| Argent | [argent/.argent/e2e/icecubes-theme.yaml](argent/.argent/e2e/icecubes-theme.yaml) | 40 |
| e2e.com | [e2e-com/tests/icecubes-theme.e2e.ts](e2e-com/tests/icecubes-theme.e2e.ts) | 32 |
| Appium | [appium/icecubes-theme.test.mjs](appium/icecubes-theme.test.mjs) | 89 |
| Maestro | [maestro/icecubes-theme.yaml](maestro/icecubes-theme.yaml) | 53 |
| Detox | [detox/e2e/icecubes-theme.test.js](detox/e2e/icecubes-theme.test.js) | 47, plus the framework patch |

## What each tool was like to write

The app threw the same three problems at every tool. How each one coped is the
interesting part.

**Problem 1 — the system permission prompt.** It belongs to SpringBoard, not the app.

**Problem 2 — SwiftUI toggles.** A `Toggle` in a `Form` is exposed as a row, a label with
the same text, and an unnamed inner switch. Tapping the row or the label does nothing;
only the inner switch flips. The label never reports a checked state.

**Problem 3 — a pinned preview card.** Display Settings keeps a sample post pinned at the
top. Rows that scroll underneath it are still in the accessibility tree, at coordinates
that are now covered.

### Argent e2e — 21.3s, passed on the first replay

- Recorded live, one step at a time; each step returns what the selector resolved to.
  One wrong turn during recording (the toggle), none after: the finished file passed its
  first two replays and all five benchmark runs.
- Prompt: an ordinary `tap: { text: { equals: Don’t Allow } }`. The system alert is in
  the same tree as the app, and the tree marks everything behind it as `covered`.
- Toggle: `tap: { role: AXSwitch, within: { role: AXSwitch, text: { equals: Match System } } }`,
  and state is a selector field: `checked: false`.
- Pinned card: `scroll-to` treats a covered target as not yet visible, so it needed nothing.
- **This needs Argent 0.39.0.** On 0.38.0 the e2e runner read the UIKit view hierarchy,
  where SwiftUI text does not exist: the recorder could not find "Suggestions" at all and
  resolved the alert tap to an unrelated "Video" view. 0.39.0 moved iOS e2e onto the
  accessibility tree (`version: 3` files).

### e2e (e2e.com) — 25.5s, passed on the second run

- A Playwright-style TypeScript API on top of Callstack's agent-device. This run is fully
  deterministic: locators and `expect` only, no model and no API key.
- Prompt: `device.alert('dismiss')`.
- Toggle: `getByRole('switch', 'Match System').uncheck()` and `toBeChecked()` just worked.
  This was the cleanest toggle handling of the five.
- Pinned card: `screen.scrollUntilVisible(locator)` worked as is.
- The one fix: the tab bar item is role `tab`, not `button`. The failure trace printed the
  tree, so the fix took one look.

### Appium — 34.4s, passed after two fixes

- The most code by a wide margin (89 lines): a session, capabilities, and hand-written
  helpers for waiting, toggles and scrolling.
- Prompt: `driver.dismissAlert()`, after polling `getAlertText()` until the alert exists.
- Toggle: a class chain to the inner switch,
  ``**/XCUIElementTypeSwitch[`label == "Match System"`]/XCUIElementTypeSwitch``, and state
  read from the `value` attribute.
- Pinned card: there is no scroll-until-visible, so the test loops `mobile: swipe` until
  the row exists and sits above the tab bar.
- The two fixes were both ambiguity: `~Display Settings` and `~Theme Selector` each match
  two elements (a button or navigation bar plus a static text), which WebdriverIO's strict
  mode rejects.

### Maestro — 60.9s, the most iterations to get green

- Reads nicely, but took the most iterations and is nearly 3x slower than Argent.
- Prompt: Maestro's iOS driver answers permission prompts by itself. My explicit
  `tapOn: "Don’t Allow"` raced with that and failed with "element not found" one step
  after `assertVisible` on the same text had passed. The fix was to delete the steps and
  set `permissions: { notifications: deny }` on `launchApp`.
- Toggle: `tapOn` keeps only the deepest match, which is the label, so `tapOn: "Match System"`
  misses the switch. What works is tapping the inner switch by
  its value: `tapOn: { text: "[01]", rightOf: "Match System" }`.
- A false pass worth knowing about: `assertVisible: { text: "Match System", checked: false }`
  passes whether the toggle is on or off, because the label always reads unchecked. The
  test asserts "off" as `assertNotVisible … checked: true` instead.
- Pinned card: `rightOf` picked a switch hidden under the card, so the tap landed on the
  card and nothing changed. The selector had to be pinned with `below:` and `above:` the
  neighbouring rows.
- `scrollUntilVisible` needed a `waitForAnimationToEnd` after it.

### Detox — 41.1s, but only after patching Detox

- **Stock Detox crashes the app.** Detox injects its synchronization framework into the app.
  On iOS 26, `UIViewPropertyAnimator` calls `animationDidStop:finished:` with `NSNull` in
  place of the animation; DetoxSync calls a `CAAnimation` method on it and the app dies with
  `-[NSNull __detox_sync_untrackAnimation]: unrecognized selector`. In Ice Cubes the trigger
  is the AVKit video player on the timeline. Log: [results/detox-crash.log](results/detox-crash.log).
  Turning synchronization off does not help, because the hook is installed either way.
- **The fix is a class check in two places** in `CAAnimation+DTXSpy.m`:
  [detox/patches/detoxsync-nsnull-animation.patch](detox/patches/detoxsync-nsnull-animation.patch).
  [detox/patch-detox.sh](detox/patch-detox.sh) applies it and rebuilds `Detox.framework` from the
  sources that ship in the npm package. To build with Xcode 27 the script also raises the
  projects' deployment targets to iOS 15 and turns off warnings-as-errors. The stock framework
  is kept next to the patched one as `<hash>.orig`.
- With the crash gone, synchronization is left on (the default) and the test needed three
  more fixes, all in the test file:
  - Toggle: same quirk as everywhere else. The row carries label and value, so the test taps
    the row at the switch's position.
  - Theme cards: they use `.onTapGesture`, and Detox's in-app `element.tap()` never triggers
    it, at any point on the card. `device.tap()`, which goes through XCUITest, does. It costs
    about 8s, because Detox starts its XCUITest runner for it.
  - `device.tap()` silently taps the wrong place when given a fractional coordinate (301.5
    landed on the card to the left), so the coordinates are rounded.
- Detox cannot touch system alerts, so the prompt is pre-answered with
  `permissions: { notifications: 'NO' }`.
- Reliability: 10 passes in a row since the last fix (4 checks, 5 benchmark runs, 1 recorded).
  One run shortly before that timed out waiting for **Sign in**; I did not find out whether
  that was the network or Detox.
- Detox is built for React Native. On this SwiftUI app it works, but it took a framework
  patch and the most debugging of the five (about 20 failed runs:
  [results/detox-fix-attempts.csv](results/detox-fix-attempts.csv)).

## How it was measured

- [run.sh](run.sh) uninstalls and reinstalls the app, then times only the tool's own test
  command with a wall clock. [bench.sh](bench.sh) runs the tools interleaved so any drift
  on the machine hits all of them. The Detox runs were done separately, 40 minutes after
  the other four, once it was patched.
- Long-lived daemons are left running and not timed: Argent's tool-server, the Appium
  server, and agent-device's daemon. Per-run startup is timed: Maestro's JVM and XCTest
  driver, Appium's session and WebDriverAgent launch, Jest for Detox.
- Each tool handles the permission prompt its own idiomatic way (see above). Maestro and
  Detox never show it; the other three tap it.
- Step 2 depends on mastodon.social answering. It did in every benchmark run.
- One simulator, one machine, one flow, five runs each. Treat the ordering as solid and
  the exact ratios as indicative.

## Reproduce

```sh
# 1. build the app (unmodified upstream)
git clone https://github.com/Dimillian/IceCubesApp app && cd app
cp IceCubesApp.xcconfig.template IceCubesApp.xcconfig
xcodebuild -project IceCubesApp.xcodeproj -scheme IceCubesApp -configuration Debug \
  -sdk iphonesimulator -destination 'platform=iOS Simulator,id=<UDID>' \
  -derivedDataPath ../build/DerivedData -skipMacroValidation -skipPackagePluginValidation \
  CODE_SIGNING_ALLOWED=NO build
cd ..

# 2. set UDID in env.sh, boot that simulator, install each tool's deps
(cd appium && npm i && npx appium driver install xcuitest)
(cd detox && npm i && brew install wix/brew/applesimutils && ./patch-detox.sh)
(cd e2e-com && npm i)

# 3. start the Appium server, then run
(cd appium && npx appium --port 4723) &
./run.sh argent            # one timed run: argent | e2e | appium | maestro | detox
./bench.sh 5               # 5 interleaved rounds -> results/timings.csv
./run.sh argent --record   # also records recordings/raw/argent.mov
(cd recordings && python3 prepare-clips.py && python3 make-comparison-video.py)
```

`env.sh` points Argent at a private home directory (`.argent-home`), so this project runs
its own Argent 0.39.0 tool-server and does not touch one that other sessions share.
