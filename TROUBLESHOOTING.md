# Troubleshooting

This guide collects the common Pitircik setup problems in English. The README remains the main reference for wiring, firmware, the bridge, and the mobile app.

## The device does not appear in the app

1. Confirm that the device and phone are on the same Wi-Fi network.
2. Check that the device received power and completed its start-up sequence.
3. Restart the app and search again before changing network settings.
4. If the device was moved to another network, repeat the setup flow for the new network.

## The screen is blank or frozen

- Check the display wiring and power supply before reflashing firmware.
- Restart the device and note whether the first screen appears.
- If the screen freezes after a particular action, record that action and the firmware version.
- Confirm that the firmware build matches the hardware revision you are using.

## Sound or touch input does not work

- Test sound and touch separately so that you can tell whether one part or the whole device is affected.
- Check speaker and touch connections for loose cables.
- Restart the device after reconnecting any cable, with power removed while you work on the wiring.
- Note whether the problem happens in every screen or only in one activity.

## The bridge cannot connect

- Confirm that the bridge is running on a computer on the same local network.
- Check firewall rules that may block local network traffic.
- Restart the bridge, then restart the device, and note which one recovers first.
- Record the bridge version, operating system, and the exact error message.

## Reporting a problem

Open an issue with your hardware revision, firmware version, app version, network setup, the steps to reproduce the problem, and the expected and actual behaviour. Remove Wi-Fi passwords, home network details, and any private information about the child using the device.
