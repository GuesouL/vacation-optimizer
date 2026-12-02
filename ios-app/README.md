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
| `capacitor.config.json` | App id `app.bridgeday` (permanent once uploaded to Apple), the address to open, the user-agent tag, background colour |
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

## Later (needs the paid Apple Developer Program, $99/year)

TestFlight, the App Store listing, and push notifications. Enrol as an individual at
developer.apple.com/programs; approval usually takes a day or two.
