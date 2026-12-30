# BridgeDay for iPhone

A small iPhone app that opens **https://bridgeday.app** inside a native shell
(made with [Capacitor](https://capacitorjs.com) 8). The website *is* the app: when
we merge a change to the site, the app has it the next time it opens, with no App
Store update. A new App Store build is only needed when this folder changes
(icon, native features like notifications, app settings).

```
iPhone app (this folder)            Vercel                     Render + Neon
 native shell + offline page  ──►  bridgeday.app (Next.js)  ──►  API + database
 tags itself "BridgeDayApp/1.0"     hides Google sign-in
                                    when it sees that tag
```

## What's in here

| File | What it does |
| --- | --- |
| `capacitor.config.json` | App id `app.bridgeday` (permanent once uploaded to Apple), the address to open, which site may load inside the app (`allowNavigation`; anything else opens in Safari), the user-agent tag, background colour |
| `www/offline.html` | Shown when the site can't load. Lives inside the app, so it works with no signal |
| `www/index.html` | Never seen; Capacitor needs one to exist |
| `ios/App/` | The Xcode project (Swift Package Manager, no CocoaPods) |
| `ios/App/App/Assets.xcassets` | App icon (1024px, no transparency, as Apple requires) and launch screen |

## Your first build on your Mac (free Apple ID, your own iPhone)

You don't need the paid Apple Developer Program for this. A free Apple ID can put
the app on your own phone; it stops opening after 7 days and you just build again.

1. **Install Xcode** from the Mac App Store (about 10 GB, so start it first). Open it
   once and let it install its extra components. Then in Xcode: Settings > Accounts >
   **+** > Apple ID, and sign in.
2. **Install Node.js 20 or newer** if `node -v` in Terminal says it's missing:
   download the LTS installer from nodejs.org.
3. **Get the code and build the app's web side:**
   ```bash
   cd ~/path/to/vacation-optimizer   # wherever you cloned it
   git pull
   cd ios-app
   npm install
   npx cap sync ios
   npx cap open ios                   # opens Xcode
   ```
4. **Sign the app.** In Xcode's left column click **App** (blue icon) > target **App** >
   **Signing & Capabilities**. Tick *Automatically manage signing* and pick your
   name under **Team** (it says "Personal Team"). If Xcode says the bundle id is
   taken, change it to something like `app.bridgeday.gueso` for now; this only
   matters for your test build.
5. **Plug in your iPhone** with a cable and tap *Trust* on the phone. Pick the
   phone in the device menu at the top of Xcode.
6. **Turn on Developer Mode on the iPhone:** Settings > Privacy & Security >
   Developer Mode > On, then let it restart.
7. Press **Run** (the ▶ button). The first time, the phone will refuse to open an
   app from an unknown developer: Settings > General > VPN & Device Management >
   your Apple ID > **Trust**. Run again.

No iPhone handy? Pick an iPhone simulator in step 5 instead; no signing needed.

### What to check on the phone

- The launch screen shows the logo, then the plan page loads.
- Sign in shows **only** the email code (no Google button), plus a note for
  Google users. Sign in with the same Gmail you use on the website: same account.
- Top of the screen: nothing hides under the clock or the camera notch.
- Airplane mode on, close and reopen the app: you get "You're offline", and
  *Try again* works once you're back online.

## App Review demo login

Apple's reviewer can't read an inbox, so the server has one fixed login, off unless
both are set on **Render** (Environment tab):

- `REVIEW_LOGIN_EMAIL`: an address only for this, e.g. `review@bridgeday.app`
- `REVIEW_LOGIN_CODE`: at least 10 digits, random (shorter or non-digits = stays off)

That address gets no email; the fixed code signs it in, with at most 5 tries a
minute. Put both in App Store Connect under *App Review Information*. The demo
account is a normal account, so add some sample people and PTO to it before review.

## TestFlight and the App Store (needs the paid Apple Developer Program)

Everything below needs the Apple Developer Program ($99/year). Enrol as an
individual at developer.apple.com/programs with the same Apple ID you use in
Xcode; approval usually takes a day or two. Apple also requires uploads built
with **Xcode 26 or newer** (check Xcode > About Xcode).

Two settings are already made in this folder so you don't hit them later:

- **iPhone only** (`TARGETED_DEVICE_FAMILY = 1`). Apple never lets an app drop
  iPad support once it ships, and claiming iPad means iPad screenshots and iPad
  review. iPads still run the iPhone version. We can add iPad in a later version.
- **No export-compliance question** (`ITSAppUsesNonExemptEncryption = false`). The
  app only uses Apple's built-in HTTPS, which is exempt, so this skips the
  encryption form on every upload.

### 1. Register the app (once)

1. developer.apple.com > Certificates, Identifiers & Profiles > Identifiers > **+** >
   App IDs > App. Bundle ID **Explicit** `app.bridgeday`. No capabilities needed yet.
   (If you changed it to `app.bridgeday.gueso` for a test build, change it back
   in Xcode first. The id is permanent once uploaded.)
2. appstoreconnect.apple.com > Apps > **+** > New App: platform iOS, name
   **BridgeDay**, language English (U.S.), bundle id `app.bridgeday`, SKU
   `bridgeday-ios` (only you see it), full access.

### 2. Build and upload

```bash
cd ~/path/to/vacation-optimizer
git pull
cd ios-app
npm install
npx cap sync ios
npx cap open ios
```

1. In Xcode: **App** > target **App** > Signing & Capabilities > Team: pick your
   paid team (your name, *not* "Personal Team").
2. General tab: **Version** `1.0`, **Build** `1`. Every upload needs a higher
   Build number (2, 3, ...); Version only changes for a new App Store release.
3. At the top, pick **Any iOS Device (arm64)** as the run destination (Archive is
   greyed out while a simulator is picked).
4. Product > **Archive**. When it finishes the Organizer window opens.
5. **Distribute App** > **App Store Connect** > Upload, accept the defaults
   (automatic signing). Xcode makes the distribution certificate for you.
6. Wait 5 to 30 minutes for "processing". You get an email when it's done.

### If Archive fails on signing

- **"Your team has no devices"**: automatic signing wants a *development* profile,
  which needs a registered iPhone. Make an **App Store Connect** distribution
  profile for `app.bridgeday` on developer.apple.com, then in Signing &
  Capabilities pick **Release**, untick automatic signing and choose that
  profile. Leave Debug automatic. Archive always builds Release.
- **"has app ID ... which does not match"**: the app id on developer.apple.com
  must be exactly `app.bridgeday` (lowercase, "app" first).
- **"codesign wants to access key"**: type your Mac login password and click
  Always Allow.
- **"Redundant Binary Upload"**: that build number is already uploaded. Raise
  **Build** on the General tab.

### 3. TestFlight

App Store Connect > BridgeDay > TestFlight. Add yourself under **Internal Testing**
(no Apple review needed), install the TestFlight app on the iPhone, and open the
invite. This is also the way to test on a real phone without a cable.

### 4. App Store listing (App Store Connect > BridgeDay > the 1.0 version)

- **Screenshots**: 6.9-inch iPhone size (1320 x 2868). Take them in the iPhone 17
  Pro Max simulator with Cmd+S. 3 to 5 is plenty: plan, breaks, calendar, people.
- **Description, keywords, support URL** (`https://bridgeday.app`), **privacy policy
  URL** (`https://bridgeday.app/privacy`).
- **App Privacy**: we collect email address (account), name, and the
  people/PTO/school data the user types (app functionality). Linked to the user,
  not used for tracking. No ads, no analytics SDK.
- **Age rating** questionnaire: no objectionable content.
- **Category**: Productivity (or Travel). **Price**: Free.
- **App Review Information**: tick *Sign-in required* and enter the review email
  and code from Render. They live there and on Render only, never in this repo.
  In Notes, say: "Sign in with the email, tap Send code, then enter the code
  above. No email is sent to that address."
- Pick the build from step 2, then **Add for Review** > **Submit**.

Review usually takes one to two days. If Apple rejects, the message names a
guideline number; reply in Resolution Center or fix and upload a new build.
