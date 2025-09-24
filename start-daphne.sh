#!/bin/bash

# Start Daphne server with SSL
cd /home/keesephillips/instant_message

# Activate virtual environment
source venv/bin/activate

# Start Daphne with SSL
exec daphne -e ssl:8090:privateKey=selfsigned.key:certKey=selfsigned.crt:interface=192.168.50.124 instant_message.asgi:application
