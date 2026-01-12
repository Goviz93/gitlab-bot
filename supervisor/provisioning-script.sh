#!/usr/bin/env bash
set -e

# ============================================================
# N70 GitLab Bot - PROVISIONING SCRIPT
# Prepara una EC2 Ubuntu para ejecutar el GitLab Bot.
# NO arranca procesos, solo prepara el entorno.
# ============================================================

BOT_DIR="/opt/gitlab-bot"
VENV_DIR="/opt/gitlab-bot-venv"

echo "=================================================="
echo "   N70 GitLab Bot - PROVISIONING STARTED"
echo "=================================================="

# ------------------------------
# Update & basics
# ------------------------------
echo "[INFO] Updating system..."
apt update -y && apt upgrade -y

echo "[INFO] Installing base packages..."
apt install -y \
    python3 python3-pip python3-venv \
    git curl unzip nginx supervisor

# ------------------------------
# Create bot directory structure
# ------------------------------
echo "[INFO] Creating application folders..."
mkdir -p $BOT_DIR
mkdir -p $BOT_DIR/workspace/master
mkdir -p $BOT_DIR/workspace/forks

chown -R ubuntu:ubuntu $BOT_DIR

# ------------------------------
# Create Python virtualenv
# ------------------------------
echo "[INFO] Creating virtualenv..."
python3 -m venv $VENV_DIR
chown -R ubuntu:ubuntu $VENV_DIR

source $VENV_DIR/bin/activate

echo "[INFO] Upgrading pip/setuptools..."
pip install --upgrade pip setuptools wheel
pip cache purge || true

# ------------------------------
# Configure Git for bot user
# ------------------------------
echo "[INFO] Configuring Git identity..."

sudo -u ubuntu git config --global user.name "GitLab-Bot-N70"
sudo -u ubuntu git config --global user.email "gonzalo.vizcaino@gruposorah.com"

echo "--------------------------------------------------"
sudo -u ubuntu git config --global --list
echo "--------------------------------------------------"

# ------------------------------
# Final message
# ------------------------------
echo "=================================================="
echo " Provisioning finished!"
echo ""
echo " The EC2 environment is READY."
echo " CI/CD will deploy the code and supervisor configs."
echo ""
echo " Supervisor service status:"
echo "   systemctl status supervisor"
echo ""
echo "=================================================="
