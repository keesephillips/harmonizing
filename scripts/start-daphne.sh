#!/bin/bash

# Start Daphne server with SSL
cd /home/keesephillips/harmonizing

# Activate virtual environment
source venv/bin/activate

# Start Daphne with SSL using the virtual environment's daphne
exec /home/keesephillips/harmonizing/venv/bin/daphne -e ssl:8090:privateKey=selfsigned.key:certKey=selfsigned.crt:interface=192.168.50.124 harmonizing.asgi:application
