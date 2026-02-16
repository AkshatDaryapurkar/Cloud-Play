#!/bin/bash
# Cloud Gaming Platform - Linux VM Setup Script
# Works on Ubuntu 20.04/22.04+

set -e

echo "Updating system..."
sudo apt-get update && sudo apt-get upgrade -y

# 1. Install GPU Drivers (NVIDIA/AMD) - Optional but recommended for host
# sudo apt-get install -y ubuntu-drivers-common
# sudo ubuntu-drivers autoinstall

# 2. Install Sunshine (Streaming Server)
echo "Installing Sunshine..."
SUNSHINE_DEB="sunshine-ubuntu-22.04-amd64.deb"
wget https://github.com/LizardByte/Sunshine/releases/latest/download/$SUNSHINE_DEB -O /tmp/sunshine.deb
sudo dpkg -i /tmp/sunshine.deb || sudo apt-get install -f -y

# 3. Enable Sunshine Service
sudo systemctl enable sunshine
sudo systemctl start sunshine

# 4. Install Necessary Desktop Components (if not present)
echo "Installing display management..."
sudo apt-get install -y xorg x11-xserver-utils mesa-utils

# 5. Performance Tuning
echo "Tuning kernel for low latency..."
# Increase file descriptor limits
echo "* soft nofile 65535" | sudo tee -a /etc/security/limits.conf
echo "* hard nofile 65535" | sudo tee -a /etc/security/limits.conf

# 6. Firewall Configuration
echo "Configuring UFW..."
sudo ufw allow 47984,47989,48010/tcp
sudo ufw allow 47998:48000/udp
sudo ufw allow 48002/udp
sudo ufw allow 48010/udp

echo "Setup complete. Please reboot and pair your Moonlight client."
