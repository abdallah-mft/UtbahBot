#!/bin/bash
# Start a dummy web server in the background on port 7860
python3 -m http.server 7860 &
# Start your bot
python3 -m bot.main
