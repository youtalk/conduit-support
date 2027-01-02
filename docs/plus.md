---
title: Conduit Plus
description: Conduit 3's weekly free time and Conduit Plus: what counts as use, what happens when the time runs out, the plans, Founder, and managing a subscription.
---

# Conduit Plus

Every feature of Conduit is free for **5 hours of use every week**, including features added
later. Conduit Plus removes the limit. No feature is for Conduit Plus only: the weekly time is the
only difference.

## What counts as use

Time counts while Conduit does at least one of these, and only once when it does several at the
same time:

- sends a topic that a connected subscriber receives (publishing with nobody subscribed does not
  count);
- records an MCAP file, with or without publishing;
- runs a Dashboard's controls on a connected robot, whether or not the robot moves;
- shows a live picture or live data from a ROS 2 host: on a Dashboard or in Picture in Picture;
- [plays a recording](playback.md) (Conduit 3.5). A paused one uses no time, also when you move
  through it.

Being online uses no time by itself, and neither does the Zenoh router of Conduit for Mac. The
pictures and graphs of the device's own sensors never count, wherever they are shown: on a
sensor's card, full screen, in a preview or on a Dashboard. Sending them to a subscriber or
recording them counts as usual.

Time is counted by the second. On iPhone and iPad, publishing and recording keep counting in the
background, a Dashboard's controls count only while Conduit is on screen, and live data counts
while Conduit is on screen or shows a panel in Picture in Picture. On a Mac, everything counts in
the background too.

The week starts on Monday at 00:00 in the device's time zone. Unused time does not carry over to
the next week. The time used is kept on the device.

**Settings** → **Conduit Plus** shows the time left this week ("3h 12m left this week") and when
it refills. While you are on the free plan, the ring in the **Online** tag in the corner of the
screen shows the time left too: it is orange from 30 minutes, and in the last 5 minutes the tag says
it in red ("4m left").

## When the time runs out

- With 30 minutes and with 5 minutes left, Conduit warns once: "30 minutes of free time left this
  week" and "5 minutes of free time left this week, then Conduit goes offline". While
  Conduit runs in the background, the warnings come as notifications, if you allow them.
- When the time is used up, Conduit cancels a robot's navigation goal, sends the controls' stop (Joy
  with the enable button released, or zero twists for an arm), closes the recording (the file stays
  complete and indexed), stops publishing, goes offline and shows Conduit Plus. A Dashboard stays
  open, and its panels and controls say "Offline". A recording that plays pauses.
- While you hold a robot's controls (the stick, a game controller's deadman button or HOLD), an
  arm is moving to a named pose, or a robot is driving to a navigation goal, Conduit waits until
  you let go or the move or the goal ends, for at most 5 more minutes ("Free time is up. The
  robot is finishing its goal (up to 5 min).").
- Until the next Monday Conduit stays offline, and **Publish**, **Record** and **Play** open Conduit Plus
  instead ("No free time left this week"). When the new week starts, it connects again by itself.

## Plans

| | Free | Monthly | Yearly | Lifetime | Founder |
| --- | --- | --- | --- | --- | --- |
| **Use** | 5 hours a week | No limit | No limit | No limit | No limit |
| **Features** | Every feature | Every feature | Every feature | Every feature | Every feature |
| **Payment** | None | Every month | Every year | Once | None |
| **Renewal** | — | Automatic until you cancel | Automatic until you cancel | — | — |
| **Settings shows** | Free | Conduit Plus | Conduit Plus | Conduit Plus · Lifetime | Conduit Plus · Founder |
| **How to get it** | Every new user | Upgrade | Upgrade | Upgrade | A one-time feature of an earlier version ([Founder](#founder)) |

Conduit shows the prices in your currency. To buy, open **Settings** → **Conduit Plus** and tap
**Upgrade**, or choose a plan wherever Conduit shows Conduit Plus. While a subscription is active,
cancel it before you buy Lifetime.

## Founder

If you bought any of the one-time features of Conduit 2 (Back Cameras, LiDAR, Game Controller,
Background Mode or Recording Export) before Conduit 3.0, you have Conduit Plus at no charge,
for good, including features added to Conduit Plus later:
**Settings** → **Conduit Plus** shows the plan as "Conduit Plus · Founder". Conduit finds the
purchase on the App Store by itself. On a new device, tap **Restore Purchases** if it does not.

## Manage your plan

- **Restore Purchases** (in **Settings** → **Conduit Plus**, and on the Conduit Plus screen)
  brings back the purchases of your Apple Account.
- **Manage Subscription** (in **Settings** → **Conduit Plus**, while a subscription is active)
  opens your Apple Account's subscriptions, where you change or cancel it (on a Mac, in the
  browser).
- A subscription keeps Conduit Plus during Apple's billing grace period. When Conduit cannot reach
  the App Store (offline in the field, for example), a subscription keeps working for up to 7
  days after its renewal date.
- A refunded purchase ends Conduit Plus. While Conduit runs, it finds out within 24 hours.

Apple handles payment, receipts, refunds and subscriptions. What Conduit keeps on the device for
Conduit Plus, and what it sends, is in the [Privacy policy](privacy.md).
