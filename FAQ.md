# Pitircik FAQ

## What is Pitircik?

Pitircik is a Turkish speaking ESP32-S3 desk robot. It combines firmware, a Python voice bridge, and a React Native app, with a fuzzy logic mood system that aims to be explainable.

## Which part should I set up first?

Start with the README for your board and wiring, then set up the voice bridge, and finally the mobile app. Test each part on its own before debugging the whole system.

## Do I need an OpenAI API key?

The voice bridge uses OpenAI services, so follow the README for the required key and configuration. Keep the key in your local environment and never commit it.

## What should I check when the robot does not respond?

Check power, Wi-Fi, the bridge process, and the serial logs in that order. Note which step fails before changing settings.

## What should I include in a bug report?

Include your board, firmware version, app platform, relevant logs, and steps to reproduce the problem. Remove API keys, Wi-Fi passwords, and private recordings.
