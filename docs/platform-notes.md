# Platform notes

Conduit runs on iPhone and iPad (iOS and iPadOS 18 or later) and on a Mac with Apple silicon (macOS 15 or later, as a Mac Catalyst app). The sensors you can use depend on the device. For every topic, message type and rate, see [Sensors and topics](sensors.md).

## Sensors by platform

| Sensor | iPhone | iPad | Mac |
|---|---|---|---|
| IMU | ✅ | ✅ | ❌ |
| Magnetic Field | ✅ | ✅ | ❌ |
| Barometer | ✅ | ✅ | ❌ |
| Illuminance | ✅ | ✅ | ❌ |
| GPS | ✅ | ✅ | ❌ |
| Proximity | ✅ | ❌ | ❌ |
| Device Pose (Conduit 3) | ✅ | ✅ | ❌ |
| Camera | ✅ | ✅ and USB webcams | ✅ built-in camera and USB webcams |
| LiDAR | ✅ iPhone 12 Pro and later Pro models | ✅ iPad Pro (2020 and later) | ❌ |
| Microphone | ✅ | ✅ | ✅ |
| Battery | ✅ | ✅ | ✅ |
| Thermal | ✅ | ✅ | ✅ |
| Game Controller | ✅ | ✅ | ✅ |

The **Sensors** tab lists only the sensors the platform can have (Conduit 3.1): a Mac does not list the eight sensors marked ❌ in its column, and an iPad does not list Proximity. A sensor that only your device lacks keeps its row, dimmed, with the reason under its name, and cannot be turned on. For example, LiDAR on an iPhone or iPad without a LiDAR scanner says "Requires iPhone 12 Pro+ or iPad Pro (2020+)", GPS says "Location services are disabled" while Location Services are off, and the Game Controller says that no game controller is connected.

## iPhone

iPhone has all 13 sensors.

- **LiDAR** needs an iPhone 12 Pro or a later Pro model.
- **Cameras**: the front camera and the back cameras your model has (Wide, Ultra Wide, Telephoto). While LiDAR is on, only the Wide camera streams, because ARKit provides only that camera.
- **Illuminance** is estimated from the camera's exposure, so it cannot run together with a camera stream, LiDAR or Device Pose.
- **Device Pose** (Conduit 3) uses ARKit world tracking and publishes only while tracking is normal.

## iPad

iPad has every sensor except Proximity.

- **LiDAR** needs an iPad Pro (2020 or later).
- **GPS**: iPad models without cellular have no GPS receiver. Location then comes from Wi-Fi and is less accurate.
- **Cameras**: an iPad with Center Stage shows its front camera once, as the front camera.
- **USB webcams** (Conduit 3.1): a webcam plugged into the iPad gets a row with its own name and publishes under `/conduit/camera/external/`. See [Camera topics](sensors.md#camera-topics).

## Mac (Mac Catalyst)

On a Mac, Conduit can use:

- **Camera**: the built-in camera and, from Conduit 3.1, USB webcams. Each camera's row has the name macOS gives it (for example **FaceTime HD Camera**). The built-in camera publishes under `/conduit/camera/front/` and a webcam under `/conduit/camera/external/` (see [Camera topics](sensors.md#camera-topics)). **Mounting** does not turn a Mac's camera images. Continuity Camera (an iPhone used as the Mac's webcam) is not listed: run Conduit on that iPhone instead.
- **Microphone**
- **Battery**: on a Mac with a battery.
- **Thermal**
- **Game Controller**

Macs have no motion sensors, GPS, barometer, ambient light reading, proximity sensor or LiDAR, so the Sensors tab leaves those sensors out, and has no **Motion** heading.

On a Mac, a Dashboard with [Robot arm](robot-arm.md) controls shows the arm's status and does not move it; moving the arm needs an iPhone or iPad. [Mobile robot](mobile-robot.md) controls drive from a Mac with the keyboard, a game controller or the on-screen stick.

Conduit for Mac can also run a Zenoh router that phones and ROS 2 computers connect to: see [Zenoh router on a Mac](mac-router.md).

## Menus and keyboard shortcuts (Conduit 3.1)

On a Mac the commands are in the menu bar. On an iPad with a keyboard, hold ⌘ to see them.

| Command | Key | What it does |
|---|---|---|
| File → **New Dashboard** | ⌘N | Makes a new Dashboard, as **New Dashboard** on the Dashboards tab does |
| File → **Open File…** | ⌘O | Picks a Dashboard's file and shows what it holds before you add it (from Conduit 3.4) |
| View → **Sensors**, **Dashboards**, **Recordings**, **Settings** | ⌘1 to ⌘4 | Opens that tab |
| **Settings…** (in the app menu) | ⌘, | Opens the Settings tab |
| Dashboard → **Add to Dashboard** | ⌘T | Opens **Add to Dashboard** for the open Dashboard |
| Dashboard → **Show All Panels** | ⌘[ | Goes back to the grid from a panel that fills the screen |

No menu command starts or stops a session: use the Start button. With a keyboard, hold Space and use the arrow keys or WASD to drive a Dashboard with Mobile robot controls. Settings → Help → **Keyboard Shortcuts** lists the keys (see [Drive a mobile robot](mobile-robot.md#inputs)).

On a Mac, a right-click opens the menus that touch and hold opens on iPhone and iPad, the Start button's menu included. **Picture in Picture** of a Dashboard's panel comes by itself on iPhone and iPad when you leave the app with the Dashboard open. On a Mac, choose **Enter Picture in Picture** in the panel's menu (see [Corner windows and Picture in Picture](panels.md#corner-windows-and-picture-in-picture)).

## Background publishing

Settings → Publishing → **Background Publishing** keeps sensors publishing after you leave the app.

- On iPhone and iPad, Conduit keeps running in the background as long as the **GPS** or **Microphone** sensor is on. Without either, the other sensors publish only until iOS suspends the app.
- Camera, LiDAR, Device Pose and Illuminance stop in the background (iOS restriction) and start again when you return.
- On iPhone, a Live Activity on the Lock Screen and in the Dynamic Island shows the running session.

See [Known issues](known-issues.md).

## Network

- **Zenoh** works over any network that can reach the router over TCP, including a Tailscale tailnet.
- **DDS** needs the device and the ROS 2 host on the same LAN. On iPhone and iPad, select **en0 (WiFi)** as the network interface (Settings → Discovery).

See [Transports](transports.md).
