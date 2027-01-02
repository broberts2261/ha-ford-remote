# Ford Remote for Home Assistant

Remote start, locks, climate, location, fuel and EV data for Ford and Lincoln vehicles.

Unofficial and not affiliated with Ford. It uses the same private services as the FordPass app, so Ford could break it or lock the account you use. **Use a second FordPass account.**

Based on [marq24/ha-fordpass](https://github.com/marq24/ha-fordpass) 2026.12.6. See [NOTICE.md](NOTICE.md).

> **Status:** checked with simulated Ford replies only. Not yet tested in a running Home Assistant or with a real vehicle.

## What's different from the original

- Lock, unlock, remote start and stop show an error unless the vehicle confirms them, and give up after 90 seconds.
- Remote unlock is blocked until you allow it in the integration's options.
- One rejected token refresh no longer discards a working login.
- With more than one vehicle, actions take a `vin` field to choose which one.
- Diagnostics are kept per vehicle and hide more personal details.
- Removing the last vehicle on an account deletes its stored login.
- Raw log files are readable only by the account running Home Assistant.
- The login token is only sent to Ford and Lincoln hosts when fetching the vehicle image.

## Install

Needs Home Assistant 2026.9 or later. Back up first.

1. Copy `custom_components/ford_remote` into `/config/custom_components/`.
2. Restart Home Assistant.
3. Go to **Settings > Devices & services > Add integration** and choose **Ford Remote**.
4. Follow the original project's [login guide](https://github.com/marq24/ha-fordpass/blob/main/doc/OBTAINING_TOKEN.md). You need a computer for this step.

Don't run it alongside another FordPass integration on the same Ford account.

## Dashboard card

An optional tablet card with status, remote start and lock/unlock is in [dashboard](dashboard/README.md).

## Safety

- Never start the vehicle in a closed or attached garage. Exhaust contains carbon monoxide.
- A timeout doesn't cancel a command. The vehicle may still respond late, so check it before trying again.
- Anyone who can control your Home Assistant can start the vehicle.
- The login token is stored unencrypted in `/config/.storage/ford_remote/`. Encrypt your backups.
